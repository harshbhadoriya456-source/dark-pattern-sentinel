# Submission Write-Up: Dark Pattern Sentinel

## Problem Statement

Digital products increasingly employ manipulative user interface and user experience (UI/UX) techniques, commonly known as **dark patterns**. These patterns mislead, trick, or coerce users into making decisions that are not in their best interests, such as signing up for recurring subscriptions (forced continuity), agreeing to hidden charges (hidden costs), or navigating labyrinthine cancellation pathways (roach motel). 

UX researchers, legal compliance teams, and regulators currently audit these products manually. However, manual audits are subjective, slow, and expensive. **Dark Pattern Sentinel** automates the detection, classification, and scoring of UX dark patterns, providing objective, evidence-backed compliance reports.

## Solution Architecture

Below is the visual workflow for the system:

```mermaid
graph TD
    START[User Input URL / Text] --> SC[Security Checkpoint]
    SC -->|Security Threat / Local URL Blocked| FO[Final Output UI]
    SC -->|Safe / Default Route| EX[HTML Extractor Node]
    EX --> ORCH[Orchestrator Agent]
    
    subgraph Multi-Agent Collaboration
        ORCH -->|AgentTool Scan| VU[Visual Urgency Specialist]
        ORCH -->|AgentTool Scan| SC_AGENT[Sneaky Cost Specialist]
    end
    
    subgraph MCP Server Tools
        ORCH -->|mcp_toolset| FT[fetch_web_content]
        ORCH -->|mcp_toolset| TX[get_known_dark_pattern_taxonomy]
        ORCH -->|mcp_toolset| LA[log_compliance_audit]
    end
    
    VU --> ORCH
    SC_AGENT --> ORCH
    
    ORCH --> RG[Review Gate Node]
    RG -->|Requires Review: RequestInput| HITL[Human Auditor ✋]
    HITL --> RG
    RG -->|Approved / Auto-Approved| FO
```

## Concepts Used

This project implements all core ADK and developer agent concepts:

1. **ADK 2.0 Workflow**: The entire process is structured as a directed graph in [app/agent.py](file:///c:/adk-worksspace/dark-pattern-sentinel/app/agent.py#L292-L302), coordinating nodes such as `security_checkpoint`, `extractor`, `review_gate`, and the orchestrator.
2. **LlmAgent**: Three separate agents are initialized in [app/agent.py](file:///c:/adk-worksspace/dark-pattern-sentinel/app/agent.py#L53-L135): a lead orchestrator and two specialists (`visual_urgency_agent` and `sneaky_cost_agent`).
3. **AgentTool**: Used in [app/agent.py](file:///c:/adk-worksspace/dark-pattern-sentinel/app/agent.py#L134) to expose the specialized agents to the orchestrator, allowing the lead agent to dynamically delegate analysis.
4. **MCP Server**: Defined in [app/mcp_server.py](file:///c:/adk-worksspace/dark-pattern-sentinel/app/mcp_server.py) to provide local tool execution capabilities (fetching, logging, taxonomy) and connected to the agents using `McpToolset`.
5. **Security Checkpoint**: Implemented as the first node in [app/agent.py](file:///c:/adk-worksspace/dark-pattern-sentinel/app/agent.py#L141-L212), verifying input before invoking external tools or LLM agents.
6. **Agents CLI**: Utilized for project creation, environment configuration, dependency management (`uv sync`), and local testing UI (`adk web`).

## Security Design

- **PII Scrubbing**: The security checkpoint node scans inputs for emails, credit cards, and phone numbers via regular expressions. This ensures no sensitive consumer data is passed to the LLMs.
- **Prompt Injection Defense**: Intercepts attempts to override instructions by analyzing keywords like `ignore previous instructions` or `developer mode`.
- **SSRF Mitigation**: Prevents the agent from scanning internal network assets (which could expose metadata or administrative interfaces) by blocking requests containing `localhost`, `127.0.0.1`, private IP schemas, or the `file://` protocol.
- **Structured Audit Logging**: Standardized JSON audit entries are printed to logs at three severity levels (`INFO`, `WARNING`, `CRITICAL`), providing full visibility into security scans.

## MCP Server Design

Our Model Context Protocol (MCP) server implements three specific tools:
1. `fetch_web_content`: Simulates retrieval of raw DOM/HTML structure for URLs to support offline/local testing.
2. `get_known_dark_pattern_taxonomy`: Supplies reference classifications (e.g. Mathur et al. categories) to ground the agents in academic definitions.
3. `log_compliance_audit`: Persists the finalized report log in `artifacts/compliance_audit_logs.jsonl` for regulatory archiving and audit trail preservation.

## Human-in-the-Loop (HITL) Flow

A `review_gate` node pauses execution using ADK's `RequestInput` if the orchestrator flags that an audit has borderline confidence (scores between `0.5` and `0.8`) or conflicting evaluations between specialists. 
A human auditor must review the findings and either "Approve" or "Reject" them with feedback. The workflow restarts with these inputs, logs the auditor's comments, and sets the final status accordingly.

## Demo Walkthrough

The demo showcases three core scenarios:
1. **Countdown & Guilt-tripping**: Running a scan on `http://example.com/promo` demonstrates detection of **Confirmshaming** and **Fake Urgency**.
2. **Subscription hurdles**: Scanning `http://example.com/cancel` demonstrates detection of **Roach Motel** cancel flows and **Hidden Costs** (early termination fees).
3. **SSRF Blocking**: Querying `http://localhost:8080` demonstrates immediate security termination at the entry node.

## Impact / Value Statement

- **UX Teams**: Verify compliance prior to launch, avoiding high legal fees and regulator scrutiny.
- **Consumer Advocates & Regulators**: Screen thousands of websites in parallel to hold companies accountable.
- **Consumers**: Benefits from a cleaner, fairer, and more transparent digital web.
