# Observability & Tracing Report

## 1. Overview
The orchestrator pipeline is deeply integrated with LangSmith natively via LangChain decorators to monitor, troubleshoot, and evaluate the execution latency and LLM token usage of all sub-agents. 

> **Do I need a LangSmith API Key?**
> **No.** You do *not* strictly require a LangSmith API Key to run this app locally. The pipeline will operate normally without it. To disable background tracing attempts entirely, ensure `LANGCHAIN_TRACING_V2=false` in your `.env` (or completely remove the LangChain variables). If you do not provide it, LangSmith tracing is simply bypassed.

## 2. Metrics Tracked

When LangSmith tracing is enabled (by providing `LANGCHAIN_API_KEY` and setting `LANGCHAIN_TRACING_V2=true`), the system automatically monitors:
- **Agent Execution Time**: Time taken for Strategist, Researcher, and Writer nodes.
- **Token Metrics**: Input tokens vs. Output Tokens and Groq's generated estimation metrics.
- **Failures/Errors**: Visibility into unstructured JSON outputs or Groq API 502/429 errors directly in the LangSmith trace trees.
- **User Insights**: Real-time evaluation of inputs and workflow traversal speeds.

## 3. Implementation Details
We implemented the `@traceable(name="Node Name", run_type="chain")` decorator on all major LangGraph nodes (`strategist_node`, `researcher_node`, `writer_node`). This maps each individual stage of the multi-agent graph as a distinct child-span back to the master chain execution.

## 4. UI Dashboard Capabilities
In the Streamlit (`app.py`) app, we've enabled:
- **Local History**: Tracking the last 5 executed requests directly on the sidebar.
- **State Visuals**: Avatars displaying real-time node completion `(🧠 Strategist -> 🔍 Researcher -> ✍️ Writer)`.
- **Debug References**: Helper pointers guiding users to their LangSmith account to analyze the trace links of their generated report.
