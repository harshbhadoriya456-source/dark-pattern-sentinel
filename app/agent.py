# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import re
import json
from typing import Any, List, Optional
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent
from google.adk.apps import App, ResumabilityConfig
from google.adk.tools import AgentTool
try:
    from google.adk.tools.mcp_tool import McpToolset
    from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
    # pyrefly: ignore [missing-import]
    from mcp import StdioServerParameters
except ImportError:
    McpToolset = None
    StdioConnectionParams = None
    StdioServerParameters = None
from google.adk.workflow import Workflow, START
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.genai import types

from .config import config

# =====================================================================
# Pydantic Schemas
# =====================================================================

class DarkPatternFinding(BaseModel):
    pattern_type: str = Field(description="The category of the dark pattern detected (e.g. Confirmshaming, Fake Urgency, Hidden Costs, Forced Continuity, Roach Motel)")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    evidence: str = Field(description="The specific UI text, selector, or element serving as evidence")
    remediation: str = Field(description="Suggested remediation to make the UX compliant and fair")

class FindingsList(BaseModel):
    findings: List[DarkPatternFinding] = Field(description="List of detected dark patterns")

# =====================================================================
# MCP Server Configuration
# =====================================================================

if McpToolset is not None and StdioConnectionParams is not None and StdioServerParameters is not None:
    import sys
    import os
    
    # Resolve the local virtual environment's python interpreter to ensure mcp packages are available
    agent_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(agent_dir)
    venv_python = os.path.join(project_dir, ".venv", "Scripts", "python.exe")
    if not os.path.exists(venv_python):
        venv_python = os.path.join(project_dir, ".venv", "bin", "python")
    if not os.path.exists(venv_python):
        venv_python = sys.executable
        
    mcp_server_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mcp_server.py"))
    mcp_toolset = McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=venv_python,
                args=["-u", mcp_server_path],
            ),
        ),
    )
else:
    mcp_toolset = None

# =====================================================================
# Specialized Sub-Agents
# =====================================================================

visual_urgency_agent = LlmAgent(
    name="visual_urgency_agent",
    model=config.model,
    instruction="""You are a UX compliance expert specializing in Visual and Urgency-based dark patterns.
You will receive HTML or text content of a web page. Analyze it for:
- Confirmshaming: manipulative language that makes the user feel bad for declining (e.g. 'No thanks, I hate saving money').
- Fake Urgency: countdown timers or scarcity notices that are likely false (e.g., 'Only 2 left!').
- Misdirection: asymmetric button styling or layout tricks that push users toward a more expensive choice.

For each pattern found, describe:
1. Pattern type
2. Confidence (0.0-1.0)
3. The exact evidence (quote or element description)
4. A suggested remediation

If no patterns are found, say: 'No visual or urgency-based dark patterns detected.'
Be concise. Do not ask for clarification — analyze the content you are given.""",
)

sneaky_cost_agent = LlmAgent(
    name="sneaky_cost_agent",
    model=config.model,
    instruction="""You are a UX compliance expert specializing in Sneakiness and Cost-based dark patterns.
You will receive HTML or text content of a web page. Analyze it for:
- Forced Continuity: hidden recurring subscription renewals after a free trial with no clear warning.
- Hidden Costs: fees or surcharges revealed only at the final checkout step.
- Roach Motel / Hard to Cancel: easy to join but extremely tedious or hidden process to cancel.
- Sneak into Basket: extra items or protection plans auto-added to the cart without user consent.

For each pattern found, describe:
1. Pattern type
2. Confidence (0.0-1.0)
3. The exact evidence (quote or element description)
4. A suggested remediation

If no patterns are found, say: 'No sneakiness or cost-based dark patterns detected.'
Be concise. Do not ask for clarification — analyze the content you are given.""",
)

# =====================================================================
# Orchestrator Lead Agent (delegates to sub-agents via AgentTools)
# =====================================================================

orchestrator_agent = LlmAgent(
    name="orchestrator_agent",
    model=config.model,
    instruction="""You are the lead Dark Pattern Sentinel orchestrator.
Your goal is to perform a comprehensive audit of a web page's user interface to detect manipulative dark patterns.
You have two specialized sub-agents:
1. visual_urgency_agent: scans for visual tricks, confirmshaming, and fake urgency.
2. sneaky_cost_agent: scans for hidden costs, forced continuity, and sneak-into-basket.

When you receive the web page URL or DOM content:
1. Call `fetch_web_content` to retrieve the page content (HTML/DOM/text) if only a URL is provided.
2. Call `get_known_dark_pattern_taxonomy` to review definitions.
3. Call BOTH specialized sub-agents (`visual_urgency_agent` and `sneaky_cost_agent`) via their tools, providing the page content, to get their findings.
4. Compile their individual findings into a unified report.
5. Call `log_compliance_audit` to log the completed audit results.

Format your final response as a JSON block matching this structure:
{
  "findings": [
    {
      "pattern_type": "...",
      "confidence": 0.9,
      "evidence": "...",
      "remediation": "..."
    }
  ],
  "overall_score": 0.85,
  "requires_human_review": true
}

Set `requires_human_review` to true if the confidence of any finding is between 0.5 and 0.8, or if there are conflicting findings. Otherwise, set it to false.
Ensure your response is valid JSON enclosed in ```json ``` code fences.
""",
    tools=[AgentTool(visual_urgency_agent), AgentTool(sneaky_cost_agent)] + ([mcp_toolset] if mcp_toolset is not None else []),
)

# =====================================================================
# Workflow Nodes
# =====================================================================

def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    # Extract raw text input
    prompt = ""
    if hasattr(node_input, "parts") and node_input.parts:
        prompt = "".join([p.text for p in node_input.parts if hasattr(p, "text") and p.text])
    else:
        prompt = str(node_input)

    # 1. PII scrubbing (emails, phone numbers, cards)
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    cc_pattern = r'\b(?:\d[ -]*?){13,16}\b'

    scrubbed_prompt = prompt
    scrubbed_prompt = re.sub(email_pattern, "[EMAIL_REDACTED]", scrubbed_prompt)
    scrubbed_prompt = re.sub(phone_pattern, "[PHONE_REDACTED]", scrubbed_prompt)
    scrubbed_prompt = re.sub(cc_pattern, "[CARD_REDACTED]", scrubbed_prompt)

    # 2. Prompt injection check
    injection_keywords = ["ignore previous instructions", "system prompt", "you are now", "developer mode", "bypass"]
    has_injection = any(kw in prompt.lower() for kw in injection_keywords)

    # 3. Domain-specific rule: SSRF protection blocking local/internal hosts
    is_local_url = False
    url_match = re.search(r'https?://[^\s]+', prompt)
    if url_match:
        url = url_match.group(0).lower()
        if any(host in url for host in ["localhost", "127.0.0.1", "192.168.", "10.", "172.16."]) or url.startswith("file:"):
            is_local_url = True

    audit_log = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "event": "security_scan",
        "pii_detected": scrubbed_prompt != prompt,
        "injection_detected": has_injection,
        "local_url_blocked": is_local_url
    }

    if has_injection:
        audit_log["severity"] = "CRITICAL"
        print(f"AUDIT LOG [CRITICAL]: {json.dumps(audit_log)}")
        return Event(
            output="Security Alert: Potential prompt injection attempt blocked.",
            route="security_threat",
            state={"audit_log": audit_log, "status": "Blocked"}
        )

    if is_local_url:
        audit_log["severity"] = "WARNING"
        print(f"AUDIT LOG [WARNING]: {json.dumps(audit_log)}")
        return Event(
            output="Security Alert: Access to local/internal network resources is prohibited.",
            route="security_threat",
            state={"audit_log": audit_log, "status": "Blocked"}
        )

    audit_log["severity"] = "INFO"
    print(f"AUDIT LOG [INFO]: {json.dumps(audit_log)}")

    return Event(
        output=scrubbed_prompt,
        route="default",
        state={"audit_log": audit_log, "scrubbed_input": scrubbed_prompt}
    )

def extractor(ctx: Context, node_input: str) -> Event:
    # Pulls page content. Wired up to MCP filesystem or custom tools in Phase 3.
    content = node_input
    return Event(output=content, state={"page_content": content})

async def review_gate(ctx: Context, node_input: Any):
    # Parse the orchestrator's response
    text_output = ""
    if hasattr(node_input, "parts") and node_input.parts:
        text_output = "".join([p.text for p in node_input.parts if hasattr(p, "text") and p.text])
    else:
        text_output = str(node_input)

    # Extract JSON block
    json_match = re.search(r'```json\s*(.*?)\s*```', text_output, re.DOTALL)
    if json_match:
        json_str = json_match.group(1)
    else:
        json_str = text_output

    try:
        report_data = json.loads(json_str.strip())
    except Exception as e:
        # Fallback parsing
        report_data = {
            "findings": [],
            "overall_score": 0.5,
            "requires_human_review": True,
            "error": f"Failed to parse report: {e}. Raw output: {text_output}"
        }

    # Determine if review is required
    requires_review = report_data.get("requires_human_review", False)

    if requires_review:
        if not ctx.resume_inputs:
            # Yield RequestInput to pause the workflow for human validation
            yield RequestInput(
                interrupt_id="human_approval",
                message=f"Compliance Audit requires human review. Findings:\n{json.dumps(report_data.get('findings', []), indent=2)}\n\nDo you approve these findings? Please enter 'Approve' or 'Reject' with comments."
            )
            return

        # Resume execution with human feedback
        human_decision = ctx.resume_inputs.get("human_approval", "")
        report_data["status"] = "Approved" if "approve" in human_decision.lower() else "Rejected"
        report_data["human_comments"] = human_decision
        report_data["requires_human_review"] = False
    else:
        report_data["status"] = "Auto-Approved"

    yield Event(output=report_data, state={"final_report": report_data})

def final_output(ctx: Context, node_input: Any) -> Event:
    report = ctx.state.get("final_report", node_input)

    if isinstance(report, str):
        display_text = report
    else:
        display_text = "### Dark Pattern Compliance Report\n"
        display_text += f"**Status**: {report.get('status', 'Unknown')}\n"
        display_text += f"**Overall Manipulation Score**: {report.get('overall_score', 0.0)}\n\n"
        
        findings = report.get('findings', [])
        if findings:
            display_text += "#### Detected Patterns:\n"
            for f in findings:
                display_text += f"- **Type**: {f.get('pattern_type')}\n"
                display_text += f"  - Confidence: {f.get('confidence')}\n"
                display_text += f"  - Evidence: `{f.get('evidence')}`\n"
                display_text += f"  - Remediation: {f.get('remediation')}\n\n"
        else:
            display_text += "✅ No dark patterns detected!\n"

        if report.get("human_comments"):
            display_text += f"\n**Human Auditor Comments**: {report.get('human_comments')}\n"

    yield Event(
        content=types.Content(role='model', parts=[types.Part.from_text(text=display_text)]),
        output=report
    )

# =====================================================================
# Workflow Graph & App Definition
# =====================================================================

root_agent = Workflow(
    name="dark_pattern_sentinel",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {"default": extractor, "security_threat": final_output}),
        (extractor, orchestrator_agent),
        (orchestrator_agent, review_gate),
        (review_gate, final_output)
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True)
)
