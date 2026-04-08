import os
import logging
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Sets up and returns a customized logger."""
    logger = logging.getLogger("ResearchPipeline")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger

@dataclass
class Config:
    """Configuration dataclass for the application."""
    gorq_api_key: Optional[str] = field(default=os.getenv("GROQ_API_KEY"))
    model_versatile: str = field(default="llama-3.3-70b-versatile")
    model_instant: str = field(default="llama-3.1-8b-instant")
    db_collection_name: str = field(default="research_knowledge")
    db_path: str = field(default="./chroma_data")
    log_level: int = field(default=logging.INFO)

    def __post_init__(self):
        """Validate configuration after parsing."""
        if not self.gorq_api_key:
            logging.getLogger("ResearchPipeline").warning(
                "GROQ_API_KEY is not set. API calls will fail unless provided at runtime."
            )

# Instantiate a global configuration object
config = Config()
logger = setup_logging(config.log_level)
