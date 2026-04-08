"""
FastAPI application for the content moderation system.
"""

import uuid
from datetime import datetime, timezone
from typing import Dict, List, Any
import dotenv

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from langgraph.types import Command

from src.models import ContentSubmission, ContentItem
from src.graph import graph

dotenv.load_dotenv()

app = FastAPI(title="HITL Content Moderation System")

# In-memory store for visualization on the dashboard
items_store: Dict[str, ContentItem] = {}


class FinalizeRequest(BaseModel):
    """Payload for finalizing an approval/rejection decision."""

    decision: str


def get_graph_state(item_id: str) -> Dict[str, Any]:
    """Retrieve the current state from the LangGraph checkpointer."""
    config = {"configurable": {"thread_id": item_id}}
    state = graph.get_state(config)
    if state and state.values:
        return state.values
    return {}


def update_store_from_graph(item_id: str) -> None:
    """Sync the items_store with the latest state from the graph."""
    state_vals = get_graph_state(item_id)
    if state_vals:
        items_store[item_id] = ContentItem(
            item_id=item_id,
            content=state_vals.get("content", ""),
            status=state_vals.get("status", "processing"),
            timestamp=state_vals.get(
                "timestamp", datetime.now(timezone.utc).isoformat()
            ),
        )


@app.post("/submit")
async def submit_content(submission: ContentSubmission) -> JSONResponse:
    """Submit new content for moderation."""
    item_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": item_id}}

    initial_state = {
        "item_id": item_id,
        "content": submission.content,
        "status": "processing",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "content_preview": "",
        "moderation_result": None,
        "human_decision": None,
    }

    # Run the graph until it finishes or is interrupted
    graph.invoke(initial_state, config=config)

    update_store_from_graph(item_id)

    state_vals = get_graph_state(item_id)
    ai_decision = state_vals.get("moderation_result", "safe")

    return JSONResponse(
        content={
            "id": item_id,
            "content": submission.content,
            "ai_decision": ai_decision
        }
    )


@app.post("/finalize/{item_id}")
async def finalize_item(item_id: str, payload: FinalizeRequest) -> JSONResponse:
    """Finalize a pending item with user explicit input."""
    config = {"configurable": {"thread_id": item_id}}
    graph.invoke(Command(resume=payload.decision), config=config)

    update_store_from_graph(item_id)
    item_status = (
        items_store.get(item_id).status if item_id in items_store else "unknown"
    )
    return JSONResponse(content={"item_id": item_id, "status": item_status})


@app.get("/pending")
async def get_pending() -> List[Dict[str, Any]]:
    """Get all items waiting for human approval."""
    pending = [
        item.model_dump() for item in items_store.values() if item.status == "pending"
    ]
    return pending


@app.get("/status/{item_id}")
async def get_status(item_id: str) -> JSONResponse:
    """Get current status of a submission."""
    update_store_from_graph(item_id)
    if item_id in items_store:
        return JSONResponse(
            content={"item_id": item_id, "status": items_store[item_id].status}
        )
    return JSONResponse(content={"error": "Not found"}, status_code=404)


@app.get("/history")
async def get_history() -> JSONResponse:
    """Fetch history items dynamically for table update"""
    for item_id in items_store:
        update_store_from_graph(item_id)

    all_items = sorted(items_store.values(), key=lambda x: x.timestamp, reverse=True)
    history_data = []

    for item in all_items:
        state_vals = get_graph_state(item.item_id)
        ai_dec = state_vals.get("moderation_result", "N/A")
        history_data.append({
            "id": item.item_id,
            "content": item.content,
            "ai_decision": "N/A" if not ai_dec else ai_dec,
            "status": item.status
        })
    return JSONResponse(content={"history": history_data})


@app.get("/", response_class=HTMLResponse)
async def dashboard(_request: Request) -> str:
    """Serve the HTML dashboard."""
    html = """<!DOCTYPE html>
<html>
<head>
    <title>Content Moderation Dashboard</title>
    <style>
        body {{ 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            margin: 0; 
            padding: 40px 20px; 
            background: linear-gradient(to right, #667eea, #764ba2);
            color: #333;
            min-height: 100vh;
        }}
        h1, h2 {{ color: #444; }}
        h1 {{ text-align: center; color: white; text-shadow: 0 2px 4px rgba(0,0,0,0.2); margin-bottom: 30px; }}
        .main-container {{
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.15);
            max-width: 900px;
            margin: 0 auto;
        }}
        .form-group {{ margin-bottom: 15px; }}
        textarea {{ width: 100%; height: 100px; padding: 15px; border-radius: 8px; border: 1px solid #ccc; font-family: inherit; font-size: 16px; box-sizing: border-box; resize: vertical; margin-bottom: 15px;}}
        textarea:focus {{ outline: none; border-color: #667eea; box-shadow: 0 0 0 3px rgba(102,126,234,0.2); }}
        .btn-submit {{ padding: 14px 24px; background: linear-gradient(to right, #667eea, #764ba2); color: white; border: none; cursor: pointer; border-radius: 8px; font-weight: bold; font-size: 16px; transition: opacity 0.2s; width: 100%; display: block; }}
        .btn-submit:hover {{ opacity: 0.9; }}
        
        /* Table Styles */
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ padding: 15px; text-align: center; border-bottom: 1px solid #eee; }}
        th {{ background-color: #f8f9fa; font-weight: 600; color: #555; text-transform: uppercase; font-size: 0.85em; letter-spacing: 0.5px; border-top: 1px solid #eee; }}
        tr:nth-child(even) {{ background-color: #fafafa; }}
        tr:hover {{ background-color: #f1f1f1; }}
        
        /* Action Buttons */
        .btn-action {{
            color: white; padding: 15px 25px; border-radius: 30px; border: 2px solid white; 
            font-size: 1.1em; font-weight: bold; cursor: pointer; 
            box-shadow: 0 4px 6px rgba(0,0,0,0.2); transition: transform 0.1s, opacity 0.2s;
        }}
        .btn-action:hover {{ opacity: 0.9; }}
        .btn-action:active {{ transform: scale(0.95); }}
        
        .result-card-container {{
            margin-top: 30px; 
            display: none;
        }}
        
        @keyframes popIn {{
            0% {{ transform: scale(0.8); opacity: 0; }}
            100% {{ transform: scale(1); opacity: 1; }}
        }}
    </style>
    <script>
        // Load table on page load
        document.addEventListener("DOMContentLoaded", fetchTable);

        async function fetchTable() {{
            const response = await fetch('/history');
            if (response.ok) {{
                const data = await response.json();
                const tbody = document.getElementById("history-body");
                tbody.innerHTML = "";
                
                data.history.forEach(item => {{
                    // Determine status badge
                    let statusColor = "#6c757d"; // default gray
                    if (item.status === "published") statusColor = "#28a745";
                    else if (item.status === "rejected") statusColor = "#dc3545";
                    else if (item.status === "pending") statusColor = "#ffc107";
                    
                    const statusBadge = `<span style="background:${{statusColor}}; color:white; padding:4px 8px; border-radius:4px; font-size:0.85em; font-weight:bold;">${{item.status.toUpperCase()}}</span>`;
                    
                    const aiColor = item.ai_decision === 'safe' ? '#28a745' : (item.ai_decision === 'bad' ? '#dc3545' : '#333');
                    const aiStr = item.ai_decision.toUpperCase();
                    
                    const textContent = item.content.length > 50 ? item.content.substring(0, 50) + "..." : item.content;

                    tbody.innerHTML += `
                    <tr>
                        <td style="font-family:monospace; font-size:0.9em; color:#555;">${{item.id.substring(0,8)}}...</td>
                        <td>${{textContent}}</td>
                        <td style="font-weight:bold; color:${{aiColor}};">${{aiStr}}</td>
                        <td>${{statusBadge}}</td>
                    </tr>
                    `;
                }});
            }}
        }}

        async function submitForm(event) {{
            event.preventDefault();
            const btn = document.getElementById("submit-btn");
            const originalText = btn.innerText;
            btn.innerText = "Analyzing...";
            btn.disabled = true;
            
            // Hide previous results if any
            const resultContainer = document.getElementById("result");
            resultContainer.style.display = "none";
            
            const content = document.getElementById("content-text").value;
            const response = await fetch('/submit', {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{content: content}})
            }});
            
            if(response.ok) {{
                const data = await response.json();
                
                let cardColor = data.ai_decision === 'safe' ? '#28a745' : '#dc3545';
                let headingText = data.ai_decision === 'safe' ? '✅ AI says this content is SAFE' : '⚠️ AI says this content is BAD';

                resultContainer.innerHTML = `
                <div style="text-align:center; padding:30px; border-radius:12px; background-color:${{cardColor}}; color:white; max-width: 450px; margin: 0 auto; box-shadow: 0 10px 30px rgba(0,0,0,0.3); animation: popIn 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);">
                    <h2>${{headingText}}</h2>
                    <p style="font-size: 1.2em; margin-bottom: 25px;">Do you agree?</p>
                    <div style="display: flex; justify-content: center; gap: 15px;">
                        <button class="btn-action" style="background:linear-gradient(to bottom, #28a745, #218838);" onclick="submitDecision('${{data.id}}', 'approve')"><span style="font-size:1.2em">👍</span> YES</button>
                        <button class="btn-action" style="background:linear-gradient(to bottom, #dc3545, #c82333);" onclick="submitDecision('${{data.id}}', 'reject')"><span style="font-size:1.2em">👎</span> NO</button>
                    </div>
                </div>
                `;
                
                resultContainer.style.display = "block";
                
                // Also fetch table to show it as pending
                fetchTable();
            }} else {{
                alert('Error submitting content');
            }}
            
            btn.innerText = originalText;
            btn.disabled = false;
        }}

        async function submitDecision(itemId, decision) {{
            const resultContainer = document.getElementById("result");

            const response = await fetch(`/finalize/${{itemId}}`, {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{decision: decision}})
            }});
            
            if(response.ok) {{
                // Update same exact card instantly
                const finalStatus = decision === 'approve' ? '✅ Final Decision: APPROVED' : '❌ Final Decision: REJECTED';
                const finalColor = decision === 'approve' ? '#28a745' : '#dc3545';
                
                resultContainer.innerHTML = `
                <div style="text-align:center; padding:30px; border-radius:12px; background-color:${{finalColor}}; color:white; max-width: 450px; margin: 0 auto; box-shadow: 0 10px 30px rgba(0,0,0,0.3); animation: popIn 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);">
                    <h2 style="margin: 0;">${{finalStatus}}</h2>
                </div>
                `;
                
                // Auto refresh table to show Published/Rejected status smoothly
                fetchTable();

                // Clear input optionally
                document.getElementById("content-text").value = "";
                
            }} else {{
                alert('Error finalizing decision');
            }}
        }}
    </script>
</head>
<body>
    
    <h1>Content Moderation Dashboard</h1>
    
    <div class="main-container">
        <h2 style="text-align:center; margin-top:0;">Submit Content</h2>
        <form onsubmit="submitForm(event)">
            <textarea id="content-text" placeholder="Type your content here... (e.g., 'This is perfectly fine' or 'This is terrible')" required></textarea>
            <button type="submit" id="submit-btn" class="btn-submit">Submit to AI</button>
        </form>

        <div id="result" class="result-card-container"></div>

        <hr style="border:0; height:1px; background:#ddd; margin: 40px 0 30px;">

        <h2 style="text-align:center;">Processed History</h2>
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Content</th>
                    <th>AI Decision</th>
                    <th>Final Status</th>
                </tr>
            </thead>
            <tbody id="history-body">
                <!-- Javascript will populate this -->
            </tbody>
        </table>
    </div>
</body>
</html>"""
    return html
