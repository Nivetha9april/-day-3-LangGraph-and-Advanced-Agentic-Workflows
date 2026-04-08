"""
Test suite for the HITL content moderation application.
"""

from fastapi.testclient import TestClient
from src.api import app
from src.moderation import is_content_flagged

client = TestClient(app)


def test_clean_content_passes():
    """Test that clean content is correctly identified as safe."""
    assert is_content_flagged("This is a clean message.") is False


def test_flagged_content_detected():
    """Test that flagged content is correctly identified."""
    assert is_content_flagged("This is bad toxic text.") is True


def test_submit_endpoint_safe():
    """Test that safe submission hits human approval instead of auto-publishing."""
    response = client.post("/submit", json={"content": "This is entirely safe."})
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert "ai_decision" in data
    assert data["ai_decision"] == "safe"
    
    # Check that it triggers pending internally so a human MUST review it
    status_resp = client.get(f"/status/{data['id']}")
    assert status_resp.json()["status"] == "pending"


def test_submit_endpoint_bad():
    """Test that a bad submission accurately flags the AI decision."""
    response = client.post("/submit", json={"content": "This is toxic and spam."})
    assert response.status_code == 200
    data = response.json()
    assert data["ai_decision"] == "bad"
    

def test_finalize_approve():
    """Test finalizing an item with human APPROVE decision."""
    response = client.post("/submit", json={"content": "Clean hello"})
    item_id = response.json()["id"]

    finalize_resp = client.post(f"/finalize/{item_id}", json={"decision": "approve"})
    assert finalize_resp.status_code == 200
    data = finalize_resp.json()
    assert data["item_id"] == item_id
    assert data["status"] == "published"


def test_finalize_reject():
    """Test finalizing an item with human REJECT decision."""
    response = client.post("/submit", json={"content": "Toxic comment"})
    item_id = response.json()["id"]

    finalize_resp = client.post(f"/finalize/{item_id}", json={"decision": "reject"})
    assert finalize_resp.status_code == 200
    data = finalize_resp.json()
    assert data["item_id"] == item_id
    assert data["status"] == "rejected"


def test_history_endpoint():
    """Test that the history endpoint dynamically retrieves the state of the system."""
    # Submit a placeholder element
    client.post("/submit", json={"content": "History payload"})
    
    response = client.get("/history")
    assert response.status_code == 200
    data = response.json()
    assert "history" in data
    assert len(data["history"]) > 0
    
    first_item = data["history"][0]
    assert "id" in first_item
    assert "content" in first_item
    assert "ai_decision" in first_item
    assert "status" in first_item
