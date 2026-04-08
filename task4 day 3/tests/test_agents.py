import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.state import AgentState
from src.agents import strategist_node, researcher_node, writer_node, has_error_condition
from src.db import VectorStore

@pytest.fixture
def test_db():
    # Force ephemeral mode for tests
    return VectorStore(is_test=True)

@pytest.fixture
def mock_llm_response():
    def _mock_res(content):
        mock_msg = MagicMock()
        mock_msg.content = content
        return mock_msg
    return _mock_res

@pytest.mark.asyncio
@patch("src.agents.get_llm")
async def test_strategist_node_success(mock_get_llm, mock_llm_response):
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_llm_response('{"main_question": "Test?", "sub_questions": ["Q1"], "search_terms": ["T1"], "priority": "high", "estimated_tokens": 100}')
    mock_get_llm.return_value = mock_llm
    
    state = AgentState(user_query="Test query")
    result = await strategist_node(state)
    
    assert "main_question" in result
    assert result["main_question"] == "Test?"
    assert result["search_terms"] == ["T1"]
    assert "error" not in result

@pytest.mark.asyncio
@patch("src.agents.get_llm")
async def test_strategist_node_json_error(mock_get_llm, mock_llm_response):
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_llm_response('Invalid JSON output')
    mock_get_llm.return_value = mock_llm
    
    state = AgentState(user_query="Test query")
    result = await strategist_node(state)
    
    assert "error" in result

@pytest.mark.asyncio
@patch("src.agents.get_llm")
@patch("src.agents.db")
async def test_researcher_node_success(mock_db, mock_get_llm, mock_llm_response):
    # Mock DB search
    mock_db.search.return_value = [{"id": "1", "text": "fact text", "metadata": {}}]
    
    # Mock LLM
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_llm_response('{"findings": [{"fact": "Test Fact", "confidence": 0.9, "source": "src"}], "summary": "Sum", "gaps": []}')
    mock_get_llm.return_value = mock_llm
    
    state = AgentState(
        user_query="Test",
        search_terms=["T1"],
        retrieved_context=[],
        findings=[],
        sub_questions=[],
        gaps=[],
        main_question=None,
        priority=None,
        estimated_tokens=None,
        max_words=800,
        domain_rejected=False,
        research_summary=None,
        final_report=None,
        error=None
    )
    result = await researcher_node(state)
    
    assert "findings" in result
    assert len(result["findings"]) == 1
    assert result["findings"][0]["fact"] == "Test Fact"

@pytest.mark.asyncio
@patch("src.agents.get_llm")
async def test_writer_node_success(mock_get_llm, mock_llm_response):
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_llm_response("# Final Report")
    mock_get_llm.return_value = mock_llm
    
    state = AgentState(
        user_query="Test",
        findings=[{"fact": "F1"}],
        research_summary="S1",
        search_terms=[],
        retrieved_context=[],
        sub_questions=[],
        gaps=[],
        main_question=None,
        priority=None,
        estimated_tokens=None,
        max_words=800,
        domain_rejected=False,
        final_report=None,
        error=None
    )
    result = await writer_node(state)
    
    assert "final_report" in result
    assert result["final_report"] == "# Final Report"

def test_conditional_edges():
    assert has_error_condition(AgentState(error="some error", user_query="", main_question=None, sub_questions=[], search_terms=[], priority=None, estimated_tokens=None, max_words=800, domain_rejected=False, retrieved_context=[], findings=[], research_summary=None, gaps=[], final_report=None)) == "writer"
    assert has_error_condition(AgentState(error=None, user_query="", main_question=None, sub_questions=[], search_terms=[], priority=None, estimated_tokens=None, max_words=800, domain_rejected=True, retrieved_context=[], findings=[], research_summary=None, gaps=[], final_report=None)) == "writer"
    assert has_error_condition(AgentState(user_query="", main_question=None, sub_questions=[], search_terms=[], priority=None, estimated_tokens=None, max_words=800, domain_rejected=False, retrieved_context=[], findings=[], research_summary=None, gaps=[], final_report=None, error=None)) == "researcher"

def test_db_init(test_db):
    assert test_db.collection_name == "test_collection"
