import os
import json
import re
import math

class RAGRetriever:
    def __init__(self, rag_dir="decurandi_rag"):
        self.rag_dir = rag_dir
        self.manifest_path = os.path.join(rag_dir, "scraped_manifest.json")
        self.chunks = [] # list of dict: { "text": str, "disease": str, "source": str, "url": str, "tokens": set }
        self.doc_freqs = {} # term -> number of docs containing term
        self.avg_doc_len = 0
        self.k1 = 1.5
        self.b = 0.75
        self.stopwords = {
            'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours', 
            'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers', 'herself', 
            'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which', 
            'who', 'whom', 'this', 'that', 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 
            'been', 'being', 'have', 'has', 'had', 'having', 'do', 'does', 'did', 'doing', 'a', 'an', 
            'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 
            'for', 'with', 'about', 'against', 'between', 'into', 'through', 'during', 'before', 
            'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 
            'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 
            'how', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 
            'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 
            'will', 'just', 'don', 'should', 'now'
        }
        
    def _tokenize(self, text):
        # Lowercase and split by non-alphanumeric characters
        tokens = re.findall(r'[a-z0-9]+', text.lower())
        return [t for t in tokens if t not in self.stopwords and len(t) > 1]

    def build_index(self):
        print("RAG Retriever: Building BM25 Index...")
        if not os.path.exists(self.manifest_path):
            print(f"RAG Retriever WARNING: Manifest not found at {self.manifest_path}. RAG will be disabled.")
            return

        try:
            with open(self.manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        except Exception as e:
            print(f"RAG Retriever ERROR: Failed to load manifest: {e}")
            return

        total_words = 0
        doc_count = 0

        for item in manifest:
            if item.get("status") != "success":
                continue
            
            relative_path = item.get("local_path")
            full_path = os.path.join(self.rag_dir, relative_path)
            
            if not os.path.exists(full_path):
                # Fallback to direct check if relative_path was already relative to root
                full_path = os.path.join(os.path.dirname(self.rag_dir), relative_path)
                if not os.path.exists(full_path):
                    continue

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                print(f"Error reading file {full_path}: {e}")
                continue

            # Strip YAML front matter if present
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    content = parts[2]

            # Split document into chunks (by sections or paragraphs)
            # We split by '##' or double newlines to get reasonable chunks
            raw_chunks = re.split(r'\n(?:##+|\n)\s*', content)
            
            for chunk_text in raw_chunks:
                chunk_text = chunk_text.strip()
                if len(chunk_text) < 100: # skip tiny noisy chunks
                    continue
                
                tokens = self._tokenize(chunk_text)
                if not tokens:
                    continue
                
                chunk_data = {
                    "text": chunk_text,
                    "disease": item.get("disease"),
                    "source": item.get("source"),
                    "url": item.get("url"),
                    "tokens": tokens,
                    "token_len": len(tokens)
                }
                
                self.chunks.append(chunk_data)
                total_words += len(tokens)
                doc_count += 1
                
                # Count document frequencies
                unique_tokens = set(tokens)
                for token in unique_tokens:
                    self.doc_freqs[token] = self.doc_freqs.get(token, 0) + 1

        if doc_count > 0:
            self.avg_doc_len = total_words / doc_count
            print(f"RAG Retriever: Indexed {doc_count} chunks from clinical datasets.")
            print(f"Average chunk length: {self.avg_doc_len:.2f} tokens.")
        else:
            print("RAG Retriever WARNING: No chunks indexed. Please verify your scraped data.")

    def retrieve(self, query, top_k=3):
        if not self.chunks:
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        scores = []
        N = len(self.chunks)

        for idx, chunk in enumerate(self.chunks):
            score = 0.0
            doc_len = chunk["token_len"]
            chunk_tokens = chunk["tokens"]
            
            # Simple TF count
            tf_map = {}
            for t in chunk_tokens:
                tf_map[t] = tf_map.get(t, 0) + 1
            
            for token in query_tokens:
                if token not in self.doc_freqs:
                    continue
                
                df = self.doc_freqs[token]
                # Inverse Document Frequency (IDF) BM25 formula
                idf = math.log((N - df + 0.5) / (df + 0.5) + 1.0)
                
                tf = tf_map.get(token, 0)
                # Term frequency normalization
                tf_norm = (tf * (self.k1 + 1)) / (tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avg_doc_len)))
                
                score += idf * tf_norm
                
            if score > 0:
                scores.append((score, chunk))

        # Sort by score descending
        scores.sort(key=lambda x: x[0], reverse=True)
        
        # Format results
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
    res = retriever.retrieve("What are the treatment options and complications for stroke?", top_k=2)
    print("\n--- TEST RETRIEVAL RESULTS ---")
    for r in res:
        print(f"Score: {r['score']:.2f} | Disease: {r['disease']} | Source: {r['source']}")
        print(f"Text Snippet: {r['text'][:200]}...\n")
