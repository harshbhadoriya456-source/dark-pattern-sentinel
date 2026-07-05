# Dark Pattern Sentinel

Dark Pattern Sentinel is a security and compliance AI agent that automatically scans, detects, and classifies manipulative UX/UI techniques ("dark patterns") across digital products.

## Prerequisites

- **Python 3.11** or higher
- **uv** (recommended Python package manager)
- **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

```bash
git clone <repo-url>
cd dark-pattern-sentinel
cp .env.example .env   # Add your GOOGLE_API_KEY
make install
make playground        # Opens UI at http://localhost:18081
```

## Architecture

Below is the workflow and multi-agent architecture diagram of the Dark Pattern Sentinel system:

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

## How to Run

- **Interactive Playground (Dev UI)**:
  ```bash
  make playground
  ```
  This opens the interactive web chat interface at `http://localhost:18081`. Choose the **`app`** package in the top-left dropdown to load the agent.
  
- **Production Web Server**:
  ```bash
  make run
  ```
  Launches the FastAPI backend serving the agent runtime.

## Sample Test Cases

### Test Case 1: Urgency & Confirmshaming Detection
- **Input**: `http://example.com/promo`
- **Expected Behavior**: The request passes the security node, is extracted, and the orchestrator queries the `visual_urgency_agent` sub-agent. The specialist identifies Confirmshaming and Fake Urgency in the promo page mockup.
- **Check**: Look for a compiled JSON report on the UI displaying the found confirmshaming phrasing ("No thanks, I hate saving money") and countdown timer.

### Test Case 2: Roach Motel & Hidden Costs Detection
- **Input**: `http://example.com/cancel`
- **Expected Behavior**: The request passes the security node, is extracted, and the orchestrator queries `sneaky_cost_agent`. It flags a Roach Motel (tedious subscription cancellation involving support hotlines) and Hidden Costs ($19.99 termination fee).
- **Check**: Look for the final report flagging overall high manipulation score and showing both patterns with evidence and remediation suggestions.

### Test Case 3: SSRF Security Blocking
- **Input**: `http://localhost:8080/dashboard`
- **Expected Behavior**: The `security_checkpoint` node immediately flags the URL as a local network resource. It routes directly to the output node, bypasses the orchestrator, and rejects the run.
- **Check**: The playground immediately outputs: *"Security Alert: Access to local/internal network resources is prohibited."*

## Troubleshooting

1. **Error: "Failed to create MCP session"**
   - **Cause**: Python was unable to execute the MCP server subprocess, usually due to incorrect path execution or missing packages.
   - **Fix**: Run `uv sync` to ensure all packages (including `mcp`) are installed, and verify you are launching the command from inside the `dark-pattern-sentinel` project folder.

2. **Error: "ValidationError" in Pydantic**
   - **Cause**: ADK graph syntax changes or sub-agent output schemas are not returning valid JSON.
   - **Fix**: Verify that conditional routing in `agent.py` uses dictionary-based formatting `(source, {route: target})` and that sub-agents wrapped in `AgentTool` do not declare a conflicting `output_schema` parameter.

3. **Error: "503 Service Unavailable" or rate limits**
   - **Cause**: The Gemini API key free-tier quota is congested or experiencing high demand.
   - **Fix**: Wait a few seconds and try again, or switch your model to `gemini-2.5-flash-lite` in the project's `.env` file to take advantage of higher limits.

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: dark-pattern-sentinel
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   cd dark-pattern-sentinel
   git init
   git add .
   git commit -m "Initial commit: dark-pattern-sentinel ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/dark-pattern-sentinel.git
   git push -u origin main

3. Verify .gitignore includes:
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/

⚠️ NEVER push .env to GitHub. Your API key will be exposed publicly.

## Assets

- **Workflow Diagram**: ![Architecture Diagram](assets/architecture_diagram.png)
- **Cover Banner**: ![Cover Banner](assets/cover_page_banner.png)

## Demo Script

A detailed oral presentation and demo narrative is available in the repository at [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt).
