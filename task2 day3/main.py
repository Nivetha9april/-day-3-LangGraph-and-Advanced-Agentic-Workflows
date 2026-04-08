import logging
from typing import TypedDict
from langgraph.graph import StateGraph, END
from transformers import pipeline

# --- 0. Observability Setup ---
# Configure standard Python logging to output to both console and a log file
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app_events.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("WorkflowBackend")

# --- 1. Define State ---
class WorkflowState(TypedDict):
    input_text: str
    sentiment: str
    response: str

# --- 2. Sentiment Model Setup ---
logger.info("Initializing Hugging Face sentiment-analysis pipeline...")
try:
    sentiment_analyzer = pipeline("sentiment-analysis")
    logger.info("Sentiment pipeline initialized securely.")
except Exception as e:
    logger.error(f"FATAL ERROR: Failed to load sentiment pipeline. Details: {e}")
    raise e

# --- 3. Workflow Steps ---
def analyze_sentiment(state: WorkflowState):
    """Take input_text from state, run sentiment model, and store the label."""
    text = state["input_text"]
    logger.info(f"Executing [analyze_sentiment] node. Input text length: {len(text)} chars.")
    
    try:
        result = sentiment_analyzer(text)[0]
        sentiment_label = result["label"].upper()
        # Logging out the confidence score as an extra metric point is great practice!
        logger.info(f"Model prediction successful: {sentiment_label} (Confidence Score: {result.get('score', 0.0):.4f})")
    except Exception as e:
        logger.error(f"[analyze_sentiment] failed! Error: {str(e)}")
        sentiment_label = "UNKNOWN"
        
    return {"sentiment": sentiment_label}

def route_by_sentiment(state: WorkflowState):
    """Conditional edges to route based on sentiment."""
    sentiment = state.get("sentiment", "")
    logger.info(f"Executing [route_by_sentiment] edge. State evaluation: '{sentiment}'")
    
    if sentiment == "POSITIVE":
        logger.info("Routing -> positive_node")
        return "positive_node"
    elif sentiment == "NEGATIVE":
        logger.info("Routing -> negative_node")
        return "negative_node"
    else:
        logger.info("Routing -> neutral_node")
        return "neutral_node"

# --- 4. Response Nodes ---
def positive_node(state: WorkflowState):
    logger.info("Executing [positive_node].")
    return {"response": "Glad you are happy! 😊"}

def negative_node(state: WorkflowState):
    logger.info("Executing [negative_node].")
    return {"response": "Sorry to hear that. How can I help? 😔"}

def neutral_node(state: WorkflowState):
    logger.info("Executing [neutral_node].")
    return {"response": "Thanks for your input! 🙂"}

# --- 5. Build Graph ---
logger.info("Building LangGraph StateGraph Architecture...")
workflow = StateGraph(WorkflowState)

workflow.add_node("analyze_sentiment", analyze_sentiment)
workflow.add_node("positive_node", positive_node)
workflow.add_node("negative_node", negative_node)
workflow.add_node("neutral_node", neutral_node)

workflow.set_entry_point("analyze_sentiment")

# Map the outputs of the routing function to nodes in the graph
workflow.add_conditional_edges(
    "analyze_sentiment",
    route_by_sentiment,
    {
        "positive_node": "positive_node",
        "negative_node": "negative_node",
        "neutral_node": "neutral_node",
    }
)

workflow.add_edge("positive_node", END)
workflow.add_edge("negative_node", END)
workflow.add_edge("neutral_node", END)

# Compile the graph
app = workflow.compile()
logger.info("Workflow compiled successfully and ready for invocation.")

# --- 6. Execution Function ---
def run_workflow(input_text: str):
    """Execute the workflow with given input text."""
    initial_state = {"input_text": input_text}
    
    logger.info("Invoking LangGraph execution pipeline...")
    final_state = app.invoke(initial_state)
    logger.info("LangGraph execution finished.")
    
    return final_state
