import os
import json
import sqlite3
import math
from dotenv import load_dotenv
from google import genai

class RAGRetriever:
    def __init__(self, rag_dir="decurandi_rag"):
        self.db_path = os.path.join(rag_dir, "clinical_vectors.db")
        load_dotenv(".env.local")
        self.api_key = os.getenv("VITE_GEMINI_API_KEY")
        
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None
            print("WARNING: VITE_GEMINI_API_KEY not found. RAG retriever disabled.")
            
        self.embed_model = "gemini-embedding-2"
        self.index_loaded = False
        self.chunks = []

    def build_index(self):
        """Pre-loads the embeddings into memory for fast cosine similarity search."""
        if not os.path.exists(self.db_path):
            print(f"RAG Retriever WARNING: Vector database not found at {self.db_path}.")
            return

        print("RAG Retriever: Loading Vector Embeddings from SQLite into memory...")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT disease, source, url, text_content, embedding_json FROM document_chunks")
            rows = cursor.fetchall()
            
            for row in rows:
                self.chunks.append({
                    "disease": row[0],
                    "source": row[1],
                    "url": row[2],
                    "text": row[3],
                    "embedding": json.loads(row[4])
                })
                
            self.index_loaded = True
            print(f"RAG Retriever: Successfully loaded {len(self.chunks)} semantic chunks into memory.")
        except Exception as e:
            print(f"RAG Retriever ERROR: Failed to load vectors: {e}")
        finally:
            conn.close()

    def _cosine_similarity(self, a, b):
        dot_product = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(y * y for y in b))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot_product / (mag_a * mag_b)

    def retrieve(self, query, top_k=3):
        if not self.index_loaded or not self.client:
            return []

        # 1. Embed the user query
        try:
            response = self.client.models.embed_content(
                model=self.embed_model,
                contents=query
            )
            query_embedding = response.embeddings[0].values
        except Exception as e:
            print(f"RAG Query Embedding Error: {e}")
            return []

        # 2. Compute Cosine Similarity against all chunks
        scores = []
        for chunk in self.chunks:
            sim = self._cosine_similarity(query_embedding, chunk["embedding"])
            scores.append((sim, chunk))

        # 3. Sort by similarity descending
        scores.sort(key=lambda x: x[0], reverse=True)
        
        # 4. Format results
        results = []
        for score, chunk in scores[:top_k]:
            results.append({
                "score": score,
                "text": chunk["text"],
                "disease": chunk["disease"],
                "source": chunk["source"],
                "url": chunk["url"]
            })
            
        return results

# Self test execution
if __name__ == "__main__":
    retriever = RAGRetriever(rag_dir="decurandi_rag")
    retriever.build_index()
    res = retriever.retrieve("What are the best treatments for sudden hearing loss?", top_k=2)
    print("\n--- TEST RETRIEVAL RESULTS ---")
    for r in res:
        print(f"Score: {r['score']:.4f} | Disease: {r['disease']} | Source: {r['source']}")
        print(f"Text Snippet: {r['text'][:200]}...\n")
