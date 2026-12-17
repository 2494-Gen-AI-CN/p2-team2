from pathlib import Path
import os

# AWS Configuration
AWS_PROFILE = os.environ.get("AWS_PROFILE", "rag-course")
REGION = "us-east-1"

# Bedrock Models
CHAT_MODEL_ID = "amazon.nova-lite-v1:0"
EMBED_MODEL_ID = "amazon.titan-embed-text-v2:0"

# ChromaDB Configuration
BASE_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = BASE_DIR / "chroma"
COLLECTION_NAME = "business_policies"

# Document Configuration
DOCS_DIR = BASE_DIR / "data" / "docs"