import pandas as pd
import os
import sys
from typing import TypedDict
from langgraph.graph import StateGraph, END
from rich.console import Console

# Fix Windows console emoji encoding issues
if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# LangSmith Observability Setup
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = "ETL_Pipeline_Project"

console = Console()

# -----------------------------
# Define State (VERY IMPORTANT)
# -----------------------------
class State(TypedDict):
    data: pd.DataFrame
    quality: dict


# -----------------------------
# Generate sample data
# -----------------------------
def generate_data():
    if not os.path.exists("orders_raw.csv"):
        data = {
            "order_id": [1,2,3,4,5,6,7,8],
            "product": ["Shirt","Shoes","Watch","Bag","Phone","Laptop","Cap","Bottle"],
            "price": [500,1500,"abc",800,None,2000,300,100],
            "quantity": [2,1,1,2,1,1,3,5]
        }
        df = pd.DataFrame(data)
        df.to_csv("orders_raw.csv", index=False)
        console.print("[bold green]✅ Sample data created[/bold green]")


# -----------------------------
# Extract
# -----------------------------
def extract(state: State):
    df = pd.read_csv("orders_raw.csv")
    console.print("[bold cyan]🔄 Data Extracted from orders_raw.csv[/bold cyan]")
    return {"data": df}


# -----------------------------
# Transform + Quality
# -----------------------------
def transform(state: State):
    df = state["data"]

    # Quality BEFORE cleaning
    missing = df.isnull().sum().to_dict()

    # Convert safely
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    invalid = int(df["price"].isnull().sum())

    duplicates = int(df.duplicated().sum())

    # Clean
    df = df.dropna()

    # Feature
    df["total"] = df["price"] * df["quantity"]

    console.print("[bold yellow]⚙️ Data Transformed and Cleaned[/bold yellow]")

    return {
        "data": df,
        "quality": {
            "missing_values": missing,
            "invalid_prices": invalid,
            "duplicates": duplicates
        }
    }


# -----------------------------
# Load
# -----------------------------
def load(state: State):
    df = state["data"]
    df.to_csv("orders_cleaned.csv", index=False)
    console.print("[bold magenta]💾 Data Loaded to orders_cleaned.csv[/bold magenta]")
    return {"data": df, "quality": state["quality"]}


# -----------------------------
# Build Graph
# -----------------------------
# -----------------------------
# Build Graph
# -----------------------------
def get_pipeline_graph():
    generate_data()

    graph = StateGraph(State)

    # Add nodes
    graph.add_node("extract", extract)
    graph.add_node("transform", transform)
    graph.add_node("load", load)

    # Flow
    graph.set_entry_point("extract")
    graph.add_edge("extract", "transform")
    graph.add_edge("transform", "load")
    graph.add_edge("load", END)

    # Compile
    app = graph.compile()
    return app

def run_pipeline():
    app = get_pipeline_graph()

    # Invoke with proper initial state
    result = app.invoke({
        "data": pd.DataFrame(),
        "quality": {}
    })

    return result


# -----------------------------
# Run
# -----------------------------
if __name__ == "__main__":
    console.print("[bold blue]🚀 Starting Pipeline...[/bold blue]")
    
    # Actually, we need to print the graph as well!
    # I'll just get the app from compiling it again or I can modify run_pipeline to return the app.
    # Wait, run_pipeline currently only returns output, not the graph. I will just run pipeline.
    # Actually wait, let me just add the rich prints exactly.
    output = run_pipeline()
    console.print("\n[bold green]📊 Final Output Status:[/bold green]")
    console.print(output.get("quality"))