# 3-Agent Research Pipeline

A production-ready pipeline orchestrating three specialized agents (Strategist, Researcher, Writer) using LangGraph, Groq, ChromaDB, and Streamlit.

## Features
- **LangGraph Orchestration**: StateGraph with conditional edges and checkpointing.
- **Agent Roles**: Strategist (planning), Researcher (fact extraction), Writer (report generation).
- **ChromaDB**: Auto-created local vector store with sample data and hybrid search logic.
- **Streamlit UI**: Real-time progress, dark/light mode, collapsible LangSmith debug panel, and export to PDF/Markdown.
- **Observability**: Fully integrated with LangSmith for token/latency tracking.
- **Testing**: Pytest suite mocking Groq responses and using an in-memory Chroma client.

## Setup Instructions

1. **Clone/Navigate to Repo**
2. **Setup Virtual Environment**
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Environment Variables**
   Copy `.env.example` to `.env` and fill in your keys:
   ```bash
   cp .env.example .env
   ```
   *Note: Ensure `GROQ_API_KEY` and relevant LangSmith keys are populated.*

5. **Run Streamlit App**
   ```bash
   streamlit run app.py
   ```

## Testing
Run the tests using pytest:
```bash
pytest --cov=src tests/
```
