"""Configuration settings for Cucumber Semantic Search POC."""

import os
from dotenv import load_dotenv

load_dotenv()

# Database configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5434")
DB_NAME = os.getenv("DB_NAME", "cucumber_db")
DB_USER = os.getenv("DB_USER", "cucumber_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "cucumber_pass")

# Embedding model configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_DIMENSION = 384

# Feature files directory
FEATURES_DIR = os.getenv("FEATURES_DIR", "features")

# Streamlit configuration
STREAMLIT_PORT = int(os.getenv("STREAMLIT_PORT", "8501"))

# Search configuration
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "5"))

def get_db_connection_string():
    """Get PostgreSQL connection string."""
    return f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

