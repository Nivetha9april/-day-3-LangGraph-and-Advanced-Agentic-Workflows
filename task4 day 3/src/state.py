"""
State definitions for the LangGraph workflow.
"""

from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    """
    TypeDict for tracking the research pipeline state throughout the LangGraph steps.
    """
    user_query: str
    main_question: Optional[str]
    sub_questions: List[str]
    search_terms: List[str]
    priority: Optional[str]
    estimated_tokens: Optional[int]
    max_words: Optional[int]
    
    # Retrieved documents
    retrieved_context: List[Dict[str, Any]]
    
    # Extracted findings
    findings: List[Dict[str, Any]]
    research_summary: Optional[str]
    gaps: List[str]
    
    # Final output
    final_report: Optional[str]
    
    # Control flags
    error: Optional[str]
