"""Database configuration and connections"""

import os
from pathlib import Path
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import chromadb
from chromadb.config import Settings

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
mongo_client = AsyncIOMotorClient(mongo_url)
db = mongo_client[os.environ['DB_NAME']]

# ChromaDB for RAG (in-memory, needs to be reloaded on startup)
chroma_client = chromadb.Client(Settings(anonymized_telemetry=False))
try:
    knowledge_collection = chroma_client.get_or_create_collection(
        name="knowledge_base",
        metadata={"description": "Base de conocimiento para SABIA"}
    )
except:
    knowledge_collection = chroma_client.create_collection(name="knowledge_base")

# Flag to track if knowledge base has been loaded
knowledge_base_loaded = False

# Directories
DATA_INPUT_DIR = ROOT_DIR / 'datainput'
DATA_OUTPUT_DIR = ROOT_DIR / 'dataoutput'
KNOWLEDGE_DIR = ROOT_DIR / 'knowledge'

for d in [DATA_INPUT_DIR, DATA_OUTPUT_DIR, KNOWLEDGE_DIR]:
    d.mkdir(exist_ok=True)
