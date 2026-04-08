import streamlit as st
import pandas as pd
import os
from main import run_pipeline, get_pipeline_graph

st.set_page_config(page_title="Data Pipeline", page_icon="🛒", layout="wide")

st.title("🛒 E-commerce Data Pipeline Dashboard")
st.markdown("---")

app_graph = get_pipeline_graph()

# Layout
st.subheader("Pipeline Flow Diagram")
try:
    img_data = app_graph.get_graph().draw_mermaid_png()
    st.image(img_data, caption="LangGraph State Flow")
except Exception as e:
    st.warning(f"Could not render the graph visually. Ensure required backends are installed. Error: {e}")

st.markdown("---")

# Run pipeline button
if st.button("🚀 Run Pipeline", type="primary"):
    with st.spinner("Executing pipeline layers..."):
        result = run_pipeline()
    st.success("Pipeline executed successfully! ✅")

    col1, col2 = st.columns(2)
    with col1:
        if os.path.exists("orders_raw.csv"):
            raw_df = pd.read_csv("orders_raw.csv")
            st.subheader("Raw Data")
            st.dataframe(raw_df, use_container_width=True)

    with col2:
        if os.path.exists("orders_cleaned.csv"):
            clean_df = pd.read_csv("orders_cleaned.csv")
            st.subheader("Cleaned Data 🟢")
            st.dataframe(clean_df, use_container_width=True)

    st.markdown("---")
    st.subheader("📊 Data Quality Report")

    quality = result.get("quality", {})

    m1, m2, m3 = st.columns(3)
    missing_data = quality.get("missing_values", {})
    total_missing = sum(missing_data.values()) if isinstance(missing_data, dict) else missing_data

    m1.metric("Missing Values", total_missing)
    m2.metric("Invalid Price Rows", quality.get("invalid_prices", 0))
    m3.metric("Duplicate Rows", quality.get("duplicates", 0))