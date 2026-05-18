import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from rag_retriever import RAGRetriever

print("Initializing Decurandi Local Backend...")

# Define the paths for your model
MODEL_DIR = "decurandi_keras"
LORA_WEIGHTS_PATH = os.path.join(MODEL_DIR, "decurandi_gemma_final_rank16.weights.h5")

# Initialize Vector RAG Retriever
print("Initializing Local Vector RAG Index...")
retriever = RAGRetriever(rag_dir="decurandi_rag")
retriever.build_index()

# Attempt to load keras and the model
try:
    os.environ["KERAS_BACKEND"] = "jax"
    import keras
    keras.config.set_dtype_policy("bfloat16")
    import keras_nlp
    
    print("Loading base Gemma model...")
    gemma_lm = keras_nlp.models.Gemma4CausalLM.from_preset("gemma4_instruct_2b")
    
    print("Applying fine-tuned medical weights (Rank 16)...")
    gemma_lm.backbone.enable_lora(16)
    
    if os.path.exists(LORA_WEIGHTS_PATH):
        try:
            gemma_lm.backbone.load_lora_weights(LORA_WEIGHTS_PATH)
        except KeyError:
            # Fallback if the weights were saved via save_weights() instead of save_lora_weights()
            gemma_lm.load_weights(LORA_WEIGHTS_PATH)
        print("Medical weights loaded successfully!")
    else:
        print(f"WARNING: Model file not found at {LORA_WEIGHTS_PATH}.")
        gemma_lm = None
except ImportError:
    print("WARNING: keras or keras_nlp not installed. Running in simulation mode.")
    gemma_lm = None
except Exception as e:
    import traceback
    traceback.print_exc()
    print(f"Error loading model: {e}")
    print("Running in simulation mode.")
    gemma_lm = None

def execute_search_tool(query):
    """Executes the vector similarity search over clinical documents"""
    print(f"\n[AGENT] Executing tool: search('{query}')")
    results = retriever.retrieve(query, top_k=2)
    if not results:
        return "No specific guidelines found in local database."
    
    formatted = []
    for r in results:
        formatted.append(f"SOURCE: {r['source']} | DISEASE: {r['disease']}\nGUIDELINE: {r['text'][:500]}")
    return "\n---\n".join(formatted)

def process_with_model(transcript):
    if gemma_lm is None:
        return run_simulation_mock(transcript)

    print("\nStarting Agentic Tool-Calling Loop...")
    system_prompt = """You are Decurandi, an expert medical AI. You analyze patient transcripts.
You have access to a local clinical vector database.

If you need to look up guidelines, use the search tool by outputting exactly:
<tool>search("your query here")</tool>

Once you have enough information, output your final clinical summary in ONLY the following JSON format:
{
  "provider_brief": {
    "hpi": "History of present illness summary",
    "red_flags": ["warning signs"],
    "ddx": ["differentials"]
  },
  "patient_guide": {
    "summary": "Patient-friendly summary",
    "questions_to_ask": ["questions to ask"]
  }
}
"""
    
    conversation = f"{system_prompt}\n\nPATIENT TRANSCRIPT:\n{transcript}\n\nAI:"
    max_turns = 3
    
    for turn in range(max_turns):
        print(f"[AGENT] Turn {turn+1} Thinking...")
        try:
            # Generate the next segment
            response = gemma_lm.generate(conversation, max_length=1500)
            
            # The model returns the full prompt + generation. Isolate the new output.
            new_output = response[len(conversation):]
            
            # Check for tool call
            tool_match = re.search(r'<tool>search\("([^"]+)"\)</tool>', new_output)
            
            if tool_match:
                query = tool_match.group(1)
                observation = execute_search_tool(query)
                
                # We extract everything up to the tool call and append the observation
                tool_call_idx = new_output.find('</tool>') + len('</tool>')
                conversation += new_output[:tool_call_idx] + f"\nOBSERVATION:\n{observation}\nAI:"
                continue # Loop again to let the model continue reasoning
                
            # If no tool call, look for JSON final answer
            start_idx = new_output.find('{')
            end_idx = new_output.rfind('}') + 1
            if start_idx != -1 and end_idx != -1:
                json_str = new_output[start_idx:end_idx]
                return json.loads(json_str)
            else:
                raise ValueError("Model did not return a tool call or valid JSON")
                
        except Exception as e:
            print(f"Error during agent turn: {e}")
            break
            
    # Fallback to simulation if loop fails or maxes out
    return run_simulation_mock(transcript)

def run_simulation_mock(transcript):
    print("Returning dynamic RAG-augmented mock response (model not loaded or generation failed)...")
    results = retriever.retrieve(transcript, top_k=2)
    inferred_ddx = list(set([r['disease'] for r in results])) if results else []
    
    rag_snippet = results[0]['text'][:200] if results else "No specific guideline matched."
    
    return {
        "provider_brief": {
            "hpi": f"Patient reports: '{transcript[:100]}...'. Correlation with local medical database indicates reference to {', '.join(inferred_ddx) if inferred_ddx else 'general indicators'}. Key guideline match: {rag_snippet}...",
            "red_flags": ["Requires clinical evaluation", "Fever spike or signs of systemic infection"],
            "ddx": inferred_ddx if inferred_ddx else ["Viral gastroenteritis", "Stress headache", "Transient infection"]
        },
        "patient_guide": {
            "summary": f"Your symptoms match patterns documented for {', '.join(inferred_ddx) if inferred_ddx else 'common illnesses'}. We securely matched your description with medical literature on your device.",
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
