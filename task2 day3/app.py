import streamlit as st
import time
import logging
from main import run_workflow

# Setup Frontend Logger pointing to the same instance
logger = logging.getLogger("FrontendUI")

# --- Page Configuration ---
st.set_page_config(
    page_title="Sentiment AI Router", 
    page_icon="🤖", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom Styling ---
st.markdown("""
<style>
    .stButton>button {
        border-radius: 8px;
        transition: all 0.3s ease;
        font-weight: bold;
    }
    .stButton>button:hover {
        transform: scale(1.02);
        box-shadow: 0 4px 10px rgba(0,0,0,0.1);
    }
    .main-title {
        font-size: 3rem;
        font-weight: 800;
        background: -webkit-linear-gradient(45deg, #FF4B2B, #FF416C);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0px;
        padding-top: 1rem;
    }
    .sub-title {
        text-align: center;
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 30px;
    }
    .block-container {
        padding-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# --- Header ---
st.markdown('<p class="main-title">Sentiment AI Router 🚦</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Powered by LangGraph & Hugging Face</p>', unsafe_allow_html=True)

# --- Session State ---
if 'user_input' not in st.session_state:
    st.session_state['user_input'] = ""

def set_example(text):
    """Callback function to set input text from sidebar buttons."""
    logger.info(f"User clicked auto-fill example button. Truncated Text: {text[:20]}...")
    st.session_state['user_input'] = text

# --- Sidebar ---
with st.sidebar:
    st.title("About the App")
    st.info(
        "🧠 **How it works:**\n"
        "1. Enter a sentence.\n"
        "2. The Transformer model analyzes its sentiment.\n"
        "3. LangGraph routes the logic based on the tag to a specific response node."
    )
    st.divider()
    
    st.markdown("### ✨ Try an Example:")
    st.button(
        "😊 Positive Example", 
        on_click=set_example, 
        args=("This application is absolutely amazing! I love how fast and beautiful it is.",),
        use_container_width=True
    )
    st.button(
        "😔 Negative Example", 
        on_click=set_example, 
        args=("I am so disappointed with this service... It's terrible and slow.",),
        use_container_width=True
    )
    st.button(
        "😐 Neutral Example", 
        on_click=set_example, 
        args=("The package arrived yesterday at noon.",),
        use_container_width=True
    )

# --- Main Content ---
with st.container():
    # Use columns to roughly center the form
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("analysis_form"):
            user_text = st.text_area(
                "💬 What's on your mind?", 
                value=st.session_state['user_input'],
                height=150,
                placeholder="Type your feedback, review, or thoughts here..."
            )
            
            submit = st.form_submit_button("🚀 Analyze Sentiment", use_container_width=True)

# --- Handle Submission ---
if submit:
    if not user_text.strip():
        logger.warning("User submitted an empty string! Displaying toast warning.")
        st.toast("Please enter some text to analyze!", icon="⚠️")
    else:
        with st.spinner("🤖 AI is analyzing sentiment and mapping dynamic routes..."):
            logger.info("Starting workflow UI processing sequence...")
            # Using perf_counter to measure exact execution latency of our backend
            start_time = time.perf_counter()
            
            try:
                # Interacting with main.py workflow
                result = run_workflow(user_text)
                
                # Check backend duration metric
                latency = time.perf_counter() - start_time
                logger.info(f"Frontend received payload! Backend execution took: {latency:.4f} seconds.")
                
                sentiment = result.get("sentiment", "UNKNOWN")
                response = result.get("response", "")
                
                # Dynamic node name parsing for info
                node_name = f"{sentiment.lower()}_node" if sentiment in ["POSITIVE", "NEGATIVE"] else "neutral_node"
                
                st.divider()
                st.markdown("### 📊 Analysis Results")
                
                # Result columns
                res_col1, res_col2 = st.columns(2)
                
                # Dynamic Effects
                if sentiment == "POSITIVE":
                    st.balloons()
                
                # Left Column: Information
                with res_col1:
                    if sentiment == "POSITIVE":
                        st.success(f"**Detected Sentiment:** {sentiment}")
                    elif sentiment == "NEGATIVE":
                        st.error(f"**Detected Sentiment:** {sentiment}")
                    else:
                        st.info(f"**Detected Sentiment:** {sentiment}")
                        
                    st.markdown(f"#### 🤖 Agent Response:\n> *{response}*")
                
                # Right Column: Visual route and Latency metric via st.metric
                with res_col2:
                    st.markdown("#### 🔀 LangGraph Routing")
                    if sentiment == "POSITIVE":
                        st.success("**Input** ➔ Sentiment Analysis Node ➔ **Positive Node** ➔ END")
                    elif sentiment == "NEGATIVE":
                        st.error("**Input** ➔ Sentiment Analysis Node ➔ **Negative Node** ➔ END")
                    else:
                        st.info("**Input** ➔ Sentiment Analysis Node ➔ **Neutral Node** ➔ END")
                        
                    st.caption(f"*(Internal variable route assigned: `{node_name}`)*")
                    
                    st.metric(label="Workflow Processing Time", value=f"{latency:.2f}s")
                    
            except Exception as e:
                logger.error(f"Frontend caught fatal error during processing: {str(e)}")
                st.error(f"**An error occurred:** {str(e)}")
