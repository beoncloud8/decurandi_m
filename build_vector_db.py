import os
import json
import re
import sqlite3
import math
import concurrent.futures
from dotenv import load_dotenv
from google import genai

# Load Gemini API Key
load_dotenv(".env.local")
API_KEY = os.getenv("VITE_GEMINI_API_KEY")

if not API_KEY:
    print("CRITICAL: VITE_GEMINI_API_KEY is not set in .env.local")
    exit(1)

# Initialize Gemini Client
client = genai.Client(api_key=API_KEY)
EMBED_MODEL = "gemini-embedding-2"

DB_PATH = "decurandi_rag/clinical_vectors.db"
MANIFEST_PATH = "decurandi_rag/scraped_manifest.json"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS document_chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        disease TEXT,
        source TEXT,
        url TEXT,
        text_content TEXT,
        embedding_json TEXT
    )
    ''')
    conn.commit()
    return conn

def get_embedding(text):
    try:
        response = client.models.embed_content(
            model=EMBED_MODEL,
            contents=text
        )
        return response.embeddings[0].values
    except Exception as e:
        print(f"Embedding API error: {e}")
        return None

def process_chunk(chunk_data):
    """Worker function to embed a single chunk"""
    embedding = get_embedding(chunk_data["text"])
    if embedding:
        chunk_data["embedding"] = embedding
        return chunk_data
    return None

def build_vector_database():
    print("Connecting to local SQLite Vector Database...")
    conn = init_db()
    cursor = conn.cursor()
    
    # Check if DB is already populated
    cursor.execute("SELECT COUNT(*) FROM document_chunks")
    if cursor.fetchone()[0] > 0:
        print("Database already contains data. Use DELETE FROM document_chunks to rebuild.")
        return

    print("Loading valid clinical documents from manifest...")
    try:
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception as e:
        print(f"Error loading manifest: {e}")
        return

    raw_chunks = []

    # Read and chunk documents
    for item in manifest:
        if item.get("status") != "success":
            continue
            
        full_path = os.path.join("decurandi_rag", item.get("local_path", ""))
        if not os.path.exists(full_path):
            full_path = item.get("local_path", "")
            if not os.path.exists(full_path):
                continue
                
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                content = parts[2]

        # Chunk by double newlines or headers
        chunks = re.split(r'\n(?:##+|\n)\s*', content)
        
        for chunk_text in chunks:
            chunk_text = chunk_text.strip()
            # Only embed meaningful chunks (e.g. > 150 chars)
            if len(chunk_text) > 150:
                raw_chunks.append({
                    "disease": item.get("disease"),
                    "source": item.get("source"),
                    "url": item.get("url"),
                    "text": chunk_text
                })

    # For testing and speed in hackathon, we can limit chunks to the most relevant or process all if small
    # To avoid API rate limit bottlenecks during this build, we process in parallel
    total_chunks = len(raw_chunks)
    print(f"Extracted {total_chunks} high-quality chunks. Generating embeddings via Gemini API...")

    embedded_chunks = []
    
    # Use ThreadPoolExecutor to parallelize embedding requests
    # Gemini API has generous rate limits, but 10 workers is safe and fast
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(process_chunk, c): c for c in raw_chunks}
        
        for i, future in enumerate(concurrent.futures.as_completed(futures)):
            result = future.result()
            if result:
                embedded_chunks.append(result)
            
            if (i + 1) % 50 == 0 or (i + 1) == total_chunks:
                print(f"Processed {i + 1}/{total_chunks} chunks...")

    print(f"Successfully embedded {len(embedded_chunks)} chunks. Inserting into database...")
    
    for chunk in embedded_chunks:
        cursor.execute('''
            INSERT INTO document_chunks (disease, source, url, text_content, embedding_json)
            VALUES (?, ?, ?, ?, ?)
        ''', (chunk["disease"], chunk["source"], chunk["url"], chunk["text"], json.dumps(chunk["embedding"])))

    conn.commit()
    conn.close()
    print("Vector database built successfully!")

if __name__ == "__main__":
    build_vector_database()
