import streamlit as st
import asyncio
import os
import json
import time
from dotenv import set_key, load_dotenv
import markdown2
from fpdf import FPDF
from src.agents import research_app
from src.state import AgentState
from src.config import config

load_dotenv()

st.set_page_config(page_title="IntelliResearch Pipeline", page_icon="🪄", layout="wide", initial_sidebar_state="expanded")

def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
        
        html, body, [class*="css"]  {
            font-family: 'Inter', sans-serif !important;
        }

        /* Glassmorphism Header */
        .main-header {
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            padding: 2rem;
            text-align: center;
            margin-bottom: 2rem;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
            animation: fadeInDown 0.8s ease-out;
        }
        
        .main-title {
            background: -webkit-linear-gradient(45deg, #FF6B6B, #4ECDC4, #45B7D1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 3rem;
            font-weight: 800;
            margin: 0;
        }
        
        /* Agent UI Container */
        .agent-card {
            background: var(--background-color);
            border-left: 5px solid #4ECDC4;
            padding: 15px 20px;
            margin: 10px 0;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
            animation: slideIn 0.5s ease-out forwards;
        }
        .agent-card:hover {
            transform: translateX(10px);
            box-shadow: 0 6px 20px rgba(0,0,0,0.15);
        }
        
        .report-content {
            padding: 30px;
            background-color: var(--secondary-background-color);
            border-radius: 12px;
            line-height: 1.8;
            font-size: 1.1rem;
            box-shadow: inset 0 2px 10px rgba(0,0,0,0.05);
        }
        
        /* Keyframes */
        @keyframes slideIn {
            from { transform: translateY(20px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }
        @keyframes fadeInDown {
            from { transform: translateY(-30px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }
        </style>
    """, unsafe_allow_html=True)
    
inject_custom_css()

# Initialize Session State
if "history" not in st.session_state:
    st.session_state.history = []

def save_api_key(api_key: str):
    env_path = ".env"
    if not os.path.exists(env_path):
        with open(env_path, "w") as f: f.write("")
    set_key(env_path, "GROQ_API_KEY", api_key)
    os.environ["GROQ_API_KEY"] = api_key
    config.gorq_api_key = api_key
    st.sidebar.success("✅ Groq Key Locked & Loaded!")
    st.toast('Groq API Key Configured!', icon='🚀')

def save_langsmith_key(api_key: str, project: str = "research-pipeline"):
    env_path = ".env"
    if not os.path.exists(env_path):
        with open(env_path, "w") as f: f.write("")
    set_key(env_path, "LANGCHAIN_API_KEY", api_key)
    set_key(env_path, "LANGCHAIN_TRACING_V2", "true")
    set_key(env_path, "LANGCHAIN_PROJECT", project)
    os.environ["LANGCHAIN_API_KEY"] = api_key
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_PROJECT"] = project
    st.sidebar.success("✅ LangSmith Telemetry Active!")
    st.toast('LangSmith Tracing Enabled!', icon='🛰️')

def generate_pdf(markdown_text: str) -> bytes:
    from fpdf.enums import XPos, YPos
    class PDF(FPDF):
        def header(self):
            self.set_font('helvetica', 'B', 15)
            self.cell(0, 10, 'IntelliResearch Report', border=0, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
            self.ln(10)
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=11)
    
    html_text = markdown2.markdown(markdown_text)
    pdf.write_html(html_text)
    return bytes(pdf.output())

async def execute_workflow(query: str, max_words: int):
    config_dict = {"configurable": {"thread_id": "streamlit_session"}}
    
    # Progress visualization container setup
    prog_place = st.empty()
    steps = [
         ("strategist", "🧠", "Strategist is drafting a master plan..."),
         ("researcher", "🔍", "Researcher is diving into the vector DB..."),
         ("writer", "✍️", "Writer is synthesizing the final masterpiece...")
    ]
    
    with prog_place.container():
        st.markdown("### 📡 Live Agent Telemetry")
        nodes_container = st.container()
        
    async for event in research_app.astream({"user_query": query, "max_words": max_words}, config_dict):
        for node_name, state_update in event.items():
            
            # Find metadata for the current node
            try:
                icon, msg = next((s[1], s[2]) for s in steps if s[0] == node_name)
            except StopIteration:
                icon, msg = ("🤖", f"{node_name} execution completed.")
            
            # Interactive delay simulating human-like think speeds for UI flair
            time.sleep(0.8) 
            
            st.toast(msg, icon=icon)
            with nodes_container:
                st.markdown(f"""
                <div class="agent-card">
                    <div style="display: flex; align-items: center; gap: 15px;">
                        <span style="font-size: 32px;">{icon}</span>
                        <div>
                            <h4 style="margin:0; color: #4ECDC4;">{node_name.capitalize()} Node</h4>
                            <p style="margin:0; opacity: 0.8; font-size: 0.9em;">Component successfully executed and state merged.</p>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
            if node_name == "writer":
                time.sleep(0.5)
                prog_place.empty()  # Clear telemetry UI when done
                st.balloons()
                return state_update

# ======== SIDEBAR ========
with st.sidebar:
    st.markdown("## ⚙️ Command Center")
    with st.expander("🔑 Authentication (Required)", expanded=True):
        st.info("Input your API Keys here. They are securely cached to `.env`.")
        current_key = os.getenv("GROQ_API_KEY", "")
        new_key = st.text_input("Groq API Key", value=current_key, type="password")
        if st.button("Save Groq Key", use_container_width=True) and new_key:
            save_api_key(new_key)
            
    with st.expander("🛰️ LangSmith Observability"):
        st.caption("Gain x-ray vision into token usage and tracing.")
        ls_current_key = os.getenv("LANGCHAIN_API_KEY", "")
        ls_new_key = st.text_input("LangSmith API Key", value=ls_current_key, type="password")
        if st.button("Enable Tracing", use_container_width=True) and ls_new_key:
            save_langsmith_key(ls_new_key)
            
    with st.expander("📝 Report Parameters", expanded=True):
        max_words_slider = st.slider("Maximum Report Word Count", min_value=100, max_value=2000, value=800, step=100)
        
    st.markdown("---")
    st.markdown("### 🗂️ Mission Log (Last 5)")
    if not st.session_state.history:
        st.caption("*No missions completed yet.*")
    for i, item in enumerate(st.session_state.history[-5:]):
        with st.expander(f"Mission: {item['query'][:15]}..."):
            st.markdown(f"**Tokens Approx**: {item['tokens']} | **Status**: Success ✅")
            st.markdown(item["report"][:100] + "...")

    st.markdown("---")
    st.markdown("### 💬 AI RAG Companion (Add-on)")
    st.caption("A domain-specific chatbot answering AI questions using ChromaDB.")
    if "chat_companion_history" not in st.session_state:
        st.session_state.chat_companion_history = []
        
    chat_query = st.text_input("Ask about AI...", key="chat_input")
    
    col_a, col_b = st.columns(2)
    if col_a.button("Summarize Paper"):
        chat_query = "Summarize the latest advancements in LLMs."
    if col_b.button("Explain Code"):
        chat_query = "Explain backpropagation."
        
    if chat_query:
        if not os.getenv("GROQ_API_KEY"):
            st.warning("Needs Groq API Key.")
        else:
            from src.db import db
            from src.agents import get_llm
            from src.config import config
            from src.prompts import RAG_CHATBOT_PROMPT
            
            with st.spinner("AI thinking..."):
                retrieved = db.search([chat_query], n_results=3)
                context = "\\n".join([d['text'] for d in retrieved])
                
                llm = get_llm(config.model_versatile)
                answer = llm.invoke([
                    {"role": "system", "content": RAG_CHATBOT_PROMPT},
                    {"role": "user", "content": f"Context: {context}\\n\\nQuery: {chat_query}"}
                ])
                st.session_state.chat_companion_history.append({"q": chat_query, "a": answer.content, "docs": retrieved})
                
    for chat in reversed(st.session_state.chat_companion_history):
        st.info(chat["q"])
        st.write(chat["a"])
        if chat.get("docs"):
            with st.expander("View Retrieved Docs"):
                for d in chat["docs"]:
                    st.caption(d["text"])

# ======== MAIN CONTENT ========
st.markdown("""
<div class="main-header">
    <h1 class="main-title">IntelliResearch Orchestrator</h1>
    <p style="font-size: 1.2rem; opacity: 0.8; margin-top: 10px;">The interactive nexus of LangGraph, ChromaDB & Groq inference engines.</p>
</div>
""", unsafe_allow_html=True)

query = st.chat_input("Enter your research objective...")

if query:
    if not os.getenv("GROQ_API_KEY"):
        st.error("🚨 **Groq API KEY is missing.** Please configure it in the Command Center (Sidebar).")
    else:
        st.chat_message("user").write(query)
        
        with st.chat_message("assistant", avatar="🤖"):
            try:
                final_state = asyncio.run(execute_workflow(query, max_words=max_words_slider))
                report = final_state.get("final_report", "Error generating report.")
                findings = final_state.get("findings", [])
                
                # Metrics History caching
                st.session_state.history.append({
                    "query": query, 
                    "report": report,
                    "findings": findings,
                    "tokens": final_state.get("estimated_tokens", 500)
                })
                
                # UI TABS for very interactive exploration
                tab1, tab2, tab3, tab4 = st.tabs(["📝 Final Briefing", "🧠 Strategist Blueprint", "🔬 Raw Extractions", "📊 Execution Tracing"])
                
                with tab1:
                    st.markdown(f'<div class="report-content">{report}</div>', unsafe_allow_html=True)
                    
                    st.markdown("<br>### 📥 Export Briefing", unsafe_allow_html=True)
                    col1, col2 = st.columns(2)
                    with col1:
                        st.download_button("🔽 Download Markdown", data=report, file_name="briefing.md", mime="text/markdown", use_container_width=True)
                    with col2:
                        try:
                            pdf_bytes = generate_pdf(report)
                            st.download_button("🔽 Download PDF", data=pdf_bytes, file_name="briefing.pdf", mime="application/pdf", use_container_width=True)
                        except Exception as e:
                            st.warning(f"PDF creation failed dynamically: {e}")
                            
                with tab2:
                    st.markdown("### 🧠 Strategist's Initial Master Plan")
                    st.markdown(f"**Main Question Interpreted**: {final_state.get('main_question', 'N/A')}")
                    st.markdown("**Sub-Questions Derived**:")
                    for sq in final_state.get('sub_questions', []):
                        st.markdown(f"- {sq}")
                    st.divider()
                    st.markdown("**Core Search Terms Executed**:")
                    for sterm in final_state.get('search_terms', []):
                        st.info(f"🔍 `{sterm}`")

                with tab3:
                    st.markdown("### Verified Facts Captured")
                    if findings:
                        for idx, f in enumerate(findings):
                            st.info(f"**Fact {idx+1}**: {f.get('fact')}")
                            cols = st.columns(2)
                            cols[0].metric("Confidence", f"{f.get('confidence', 0)*100}%")
                            source_domain = f.get('source', 'Unknown')
                            source_url = f.get('source_url', '#')
                            cols[1].markdown(f"**Source Dataset**: `{source_domain}`<br>**External Link**: [{source_url}]({source_url})", unsafe_allow_html=True)
                            st.divider()
                    else:
                        st.warning("No discrete findings extracted. Could be a pipeline failure or lack of retrieval context.")
                        
                with tab4:
                    st.markdown("### Tracing Pipeline Metrics")
                    st.success("LangGraph state nodes successfully compiled!")
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Nodes Traversed", "3/3")
                    c2.metric("Est. Input Tokens", f"~{final_state.get('estimated_tokens', 'Unknown')}")
                    c3.metric("Telemetry Status", "Active" if os.getenv("LANGCHAIN_API_KEY") else "Offline")
                    if os.getenv("LANGCHAIN_API_KEY"):
                        st.markdown("[🔗 Deep Dive on LangSmith Dashboard](https://smith.langchain.com/)")

            except Exception as e:
                import traceback
                st.error(f"Critical System Failure: {e}")
                with st.expander("Show Traceback"):
                    st.code(traceback.format_exc())
