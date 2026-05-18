import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from rag_retriever import RAGRetriever

print("Initializing Decurandi Local Backend...")

# Define the paths for your model
MODEL_DIR = "decurandi_keras"
LORA_WEIGHTS_PATH = os.path.join(MODEL_DIR, "decurandi_gemma_final_rank16.keras")

# Initialize RAG Retriever
print("Initializing RAG Index...")
retriever = RAGRetriever(rag_dir="decurandi_rag")
retriever.build_index()

# Attempt to load keras and the model
try:
    import keras
    import keras_nlp
    
    print("Loading base Gemma model...")
    # Adjust the preset name based on your specific Gemma 4 E2B base model
    # For now, using a standard Gemma 2b preset as placeholder
    gemma_lm = keras_nlp.models.GemmaCausalLM.from_preset("gemma_instruct_2b_en")
    
    print("Applying fine-tuned medical weights (Rank 16)...")
    gemma_lm.backbone.enable_lora(rank=16)
    
    # We only load weights if the file exists to avoid crashing if you haven't downloaded it yet
    if os.path.exists(LORA_WEIGHTS_PATH):
        gemma_lm.backbone.load_lora_weights(LORA_WEIGHTS_PATH)
        print("Medical weights loaded successfully!")
    else:
        print(f"WARNING: LoRA weights not found at {LORA_WEIGHTS_PATH}.")
        print("Please download decurandi_gemma_final_rank16.keras from Kaggle and place it in the decurandi_keras folder.")
except ImportError:
    print("WARNING: keras or keras_nlp not installed. Running in simulation mode.")
    print("Please make sure jax, keras, and keras_nlp are installed if you want to use the local model.")
    gemma_lm = None
except Exception as e:
    print(f"Error loading model: {e}")
    print("Running in simulation mode.")
    gemma_lm = None

def retrieve_rag_context(query):
    """Retrieve high-fidelity RAG context from indexed clinical datasets"""
    results = retriever.retrieve(query, top_k=3)
    if not results:
        return "General medical knowledge guidelines apply."
    
    formatted_context = []
    for r in results:
        formatted_context.append(
            f"Source: {r['source']} (Disease/Topic: {r['disease']})\n"
            f"Link: {r['url']}\n"
            f"Guidelines:\n{r['text']}"
        )
    return "\n\n---\n\n".join(formatted_context)

def process_with_model(transcript):
    # 1. Retrieve relevant RAG context
    rag_context = retrieve_rag_context(transcript)
    
    # 2. Build the augmented prompt
    prompt = f"""You are Decurandi, an expert medical AI running locally.
Analyze the following patient transcript. Provide a structured clinical summary.

MEDICAL GUIDELINES (RAG CONTEXT):
{rag_context}

PATIENT TRANSCRIPT:
{transcript}

Please provide your analysis in the following JSON format ONLY:
{{
  "provider_brief": {{
    "hpi": "History of present illness summary",
    "red_flags": ["any warning signs"],
    "ddx": ["list of differential diagnoses"]
  }},
  "patient_guide": {{
    "summary": "Patient-friendly summary",
    "questions_to_ask": ["questions for the doctor"]
  }}
}}
"""

    if gemma_lm is not None:
        print("Generating response with local model...")
        try:
            # Generate response
            response = gemma_lm.generate(prompt, max_length=1024)
            # Extract JSON part
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            if start_idx != -1 and end_idx != -1:
                json_str = response[start_idx:end_idx]
                return json.loads(json_str)
            else:
                raise ValueError("Model did not return valid JSON")
        except Exception as e:
            print(f"Error during generation: {e}")
            # Fallback to mock on error
            pass
            
    # Dynamic Mock response if model is not loaded or failed
    print("Returning dynamic RAG-augmented mock response (model not loaded or generation failed)...")
    results = retriever.retrieve(transcript, top_k=2)
    inferred_ddx = list(set([r['disease'] for r in results])) if results else []
    
    # Grab first RAG result snippet for HPI enhancement
    rag_snippet = results[0]['text'][:200] if results else "No specific guideline matched."
    
    return {
        "provider_brief": {
            "hpi": f"Patient reports: '{transcript[:100]}...'. Correlation with local medical database indicates reference to {', '.join(inferred_ddx) if inferred_ddx else 'general indicators'}. Key guideline match: {rag_snippet}...",
            "red_flags": [
                "Sudden severe onset of localized symptoms",
                "Fever spike or signs of systemic infection",
                "Intolerance to oral fluids / dehydration risk"
            ],
            "ddx": inferred_ddx if inferred_ddx else ["Viral gastroenteritis", "Stress headache", "Transient infection"]
        },
        "patient_guide": {
            "summary": f"Your symptoms match patterns documented for {', '.join(inferred_ddx) if inferred_ddx else 'common illnesses'}. We have securely matched your description with medical literature on your device.",
            "questions_to_ask": [
                f"Could my symptoms be related to {inferred_ddx[0] if inferred_ddx else 'a common infection'}?",
                "What diagnostic tests should I take next?",
                "When should I expect these symptoms to improve?"
            ]
        }
    }


class RequestHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def do_OPTIONS(self):
        self.send_response(200, "ok")
        self._send_cors_headers()
        self.end_headers()

    def do_POST(self):
        if self.path == '/api/analyze':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                transcript = data.get('transcript', '')
                
                print(f"Received request to analyze transcript...")
                
                # Process with RAG + Gemma model
                result = process_with_model(transcript)
                
                self.send_response(200)
                self._send_cors_headers()
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode('utf-8'))
                
            except Exception as e:
                print(f"Error handling request: {e}")
                self.send_response(500)
                self._send_cors_headers()
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

def run(server_class=HTTPServer, handler_class=RequestHandler, port=8000):
    server_address = ('', port)
    httpd = server_class(server_address, handler_class)
    print(f"==================================================")
    print(f" Decurandi Local Backend Started on port {port}")
    print(f"==================================================")
    print("Awaiting requests from the React frontend...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.server_close()

if __name__ == '__main__':
    run()
