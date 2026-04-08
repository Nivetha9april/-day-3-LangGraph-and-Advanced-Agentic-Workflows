"""
Models for the human-in-the-loop content moderation application.
"""

from typing import Literal
from pydantic import BaseModel, Field


class ContentSubmission(BaseModel):
    """Model for incoming content submissions from the user."""

    content: str = Field(..., description="The textual content to moderate.")


class ContentItem(BaseModel):
    """Model representing a piece of content tracked in the system."""

    item_id: str = Field(..., description="Unique identifier for the content.")
    content: str = Field(..., description="The submitted content string.")
    status: Literal[
        "clean", "flagged", "pending", "published", "rejected", "processing"
    ] = Field(
        ..., description="Current status of the content in the moderation workflow."
    )
    timestamp: str = Field(
        ..., description="ISO formatted timestamp of submission or update."
    )
