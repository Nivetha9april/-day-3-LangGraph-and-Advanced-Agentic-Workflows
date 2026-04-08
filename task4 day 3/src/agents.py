import os
import json
import logging
from typing import Dict, Any, AsyncGenerator

from langchain_groq import ChatGroq
from langsmith import traceable
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.state import AgentState
from src.prompts import EDITOR_PROMPT, RESEARCHER_PROMPT, WRITER_PROMPT
from src.config import config, logger
from src.db import db, VectorStore
from langchain_community.utilities.duckduckgo_search import DuckDuckGoSearchAPIWrapper
from langchain_community.retrievers import ArxivRetriever

def get_llm(model_name: str, temperature: float = 0.0, require_json: bool = False):
    """Initializes the Groq LLM instance dynamically to allow overriding API keys."""
    # Read fresh environment key if not provided via config
    api_key = config.gorq_api_key or os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is not defined. Please set it in .env or via the UI.")
    
    kwargs = {
        "model_name": model_name,
        "temperature": temperature,
        "groq_api_key": api_key
    }
    if require_json:
        kwargs["model_kwargs"] = {"response_format": {"type": "json_object"}}
        
    return ChatGroq(**kwargs)

# AGENT NODES

@traceable(name="Strategist Node", run_type="chain")
async def strategist_node(state: AgentState) -> Dict[str, Any]:
    """Analyzes the user's query and generates search strategy in JSON."""
    logger.info("Executing Strategist Node.")
    try:
        llm = get_llm(config.model_instant, require_json=True)
        messages = [
            {"role": "system", "content": EDITOR_PROMPT},
            {"role": "user", "content": f"Analyze this query and create a research plan: {state.get('user_query', '')}"}
        ]
        response = await llm.ainvoke(messages)
        
        try:
            parsed = json.loads(response.content)
            return {
                "main_question": parsed.get("main_question", state.get("user_query")),
                "sub_questions": parsed.get("sub_questions", []),
                "search_terms": parsed.get("search_terms", []),
                "priority": parsed.get("priority", "medium"),
                "estimated_tokens": parsed.get("estimated_tokens", 500)
            }
        except json.JSONDecodeError as decode_err:
            logger.error(f"Failed to parse JSON from Strategist: {decode_err}")
            return {"error": "Failed to generate valid research plan JSON."}

    except Exception as e:
        logger.error(f"Error in strategist_node: {e}")
        return {"error": str(e)}

@traceable(name="Researcher Node", run_type="chain")
async def researcher_node(state: AgentState) -> Dict[str, Any]:
    """Executes searches and extracts facts from context."""
    logger.info("Executing Researcher Node.")
    try:
        search_terms = state.get("search_terms", [])
        if not search_terms:
            search_terms = [state.get("user_query", "")]
        
        # Search the knowledge base (simulating hybrid search)
        retrieved_docs = db.search(queries=search_terms, n_results=3)
        
        # Formulate context string
        context_str = "\\n".join([f"Source: {d['metadata'].get('source')} | Fact: {d['text']}" for d in retrieved_docs])
        
        # Web Search
        try:
            ddg = DuckDuckGoSearchAPIWrapper(max_results=2)
            for st in search_terms[:2]:
                web_res = ddg.run(st)
                context_str += f"\\nSource URL: DuckDuckGo Search ({st}) | Fact: {web_res}"
        except Exception as e:
            logger.warning(f"DDG Search failed: {e}")
            
        # Arxiv Search
        try:
            arxiv = ArxivRetriever(load_max_docs=1)
            for st in search_terms[:1]:
                paper_res = arxiv.invoke(st)
                if paper_res:
                    entry_id = paper_res[0].metadata.get('Entry ID', 'Arxiv')
                    context_str += f"\\nSource URL: {entry_id} | Fact: {paper_res[0].page_content[:1500]}"
        except Exception as e:
            logger.warning(f"Arxiv Search failed: {e}")
            
        if not context_str.strip():
            logger.warning("No relevant documents found anywhere.")
            return {
                "retrieved_context": [],
                "findings": [],
                "research_summary": "No documents found to support the research.",
                "gaps": ["Lacking sufficient context."]
            }
        
        llm = get_llm(config.model_versatile, require_json=True)
        messages = [
            {"role": "system", "content": RESEARCHER_PROMPT},
            {"role": "user", "content": f"Context:\\n{context_str}\\n\\nQuery: {state.get('user_query')}"}
        ]
        
        response = await llm.ainvoke(messages)
        
        try:
            parsed = json.loads(response.content)
            return {
                "retrieved_context": retrieved_docs,
                "findings": parsed.get("findings", []),
                "research_summary": parsed.get("summary", ""),
                "gaps": parsed.get("gaps", [])
            }
        except json.JSONDecodeError:
            return {"error": "Failed to parse JSON from Researcher."}

    except Exception as e:
        logger.error(f"Error in researcher_node: {e}")
        return {"error": str(e)}

@traceable(name="Writer Node", run_type="chain")
async def writer_node(state: AgentState) -> Dict[str, Any]:
    """Compiles the final markdown report."""
    logger.info("Executing Writer Node.")
    try:
        findings = state.get("findings", [])
        summary = state.get("research_summary", "")
        
        if not findings or state.get("error"):
            # Fallback if findings aren't available
            content = f"# Research Report: {state.get('user_query')}\\n\\n## Error / Missing Data\\n"
            content += "Unfortunately, we could not retrieve enough verified facts to compile a full report."
            return {"final_report": content}
            
        facts_str = json.dumps(findings, indent=2)
        
        llm = get_llm(config.model_versatile, require_json=False)
        max_words = state.get("max_words") or 800
        messages = [
            {"role": "system", "content": WRITER_PROMPT.format(max_words=max_words)},
            {"role": "user", "content": f"Draft the report based on these verified facts:\\n{facts_str}\\n\\nSummary Context:\\n{summary}"}
        ]
        
        response = await llm.ainvoke(messages)
        return {"final_report": response.content}
        
    except Exception as e:
        logger.error(f"Error in writer_node: {e}")
        return {"error": str(e)}

def has_error_condition(state: AgentState) -> str:
    """Conditional edge logic."""
    if state.get("error"):
        return "writer"  # Route errors straight to writer for gracefully degraded output
    return "researcher"

def build_graph() -> StateGraph:
    """Builds and compiles the LangGraph workflow."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("strategist", strategist_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("writer", writer_node)
    
    workflow.set_entry_point("strategist")
    
    workflow.add_conditional_edges("strategist", has_error_condition, {
        "researcher": "researcher",
        "writer": "writer"
    })
    
    workflow.add_edge("researcher", "writer")
    workflow.add_edge("writer", END)
    
    memory = MemorySaver()
    compiled_graph = workflow.compile(checkpointer=memory)
    return compiled_graph

# Expose compiled app
research_app = build_graph()
