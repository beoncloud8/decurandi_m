from google import genai
from google.genai import types
from pydantic import BaseModel
import json
import time
import os
from dotenv import load_dotenv

load_dotenv() # Loads variables from .env into environment

# 1. Initialize the new Client
api_key = os.getenv("GEMINI_API_KEY") or os.getenv("VITE_GEMINI_API_KEY")
if not api_key:
    raise ValueError("No API key found. Please set GEMINI_API_KEY or VITE_GEMINI_API_KEY in your .env file.")

client = genai.Client(api_key=api_key)

# 2. Define the exact JSON schema using Pydantic (much cleaner!)
class TrainingPair(BaseModel):
    instruction: str
    response: str

system_prompt = """You are an expert clinical data generator. I will provide you with a medical condition or scenario. You must generate a highly realistic synthetic training pair consisting of a 'User Input' (representing messy OCR lab data or patient symptoms) and an 'Agent Output'.

The 'Agent Output' MUST contain two sections separated by exact text delimiters:
1. **Patient Primer:** Empathetic, lay-language explanation at an 8th-grade reading level, wrapped in [BEGIN_PATIENT_PRIMER] and [END_PATIENT_PRIMER].
2. **Physician's Brief:** A high-density, highly technical clinical summary, wrapped in [BEGIN_PHYSICIAN_BRIEF] and [END_PHYSICIAN_BRIEF]."""

# 3. Load the conditions from your JSON file
base_dir = os.path.dirname(os.path.abspath(__file__))
conditions_file_path = os.path.join(base_dir, 'medquad_conditions.json')
with open(conditions_file_path, 'r', encoding='utf-8') as f:
    medquad_conditions = json.load(f)

# 4. Set up the output file and tracking
output_filename = os.path.join(base_dir, "decurandi_synthetic_data.jsonl")
completed_conditions = 0

if os.path.exists(output_filename):
    with open(output_filename, 'r', encoding='utf-8') as f:
        # Count only non-empty lines to be safe
        completed_conditions = sum(1 for line in f if line.strip())
    print(f"Found existing file. Resuming from condition #{completed_conditions}...")
else:
    print(f"Starting fresh generation for {len(medquad_conditions)} conditions...")

# 5. The Execution Loop using the New SDK
with open(output_filename, "a", encoding="utf-8") as f:
    for index, condition in enumerate(medquad_conditions[completed_conditions:]):
        
        current_count = completed_conditions + index + 1
        success = False
        retries = 0
        max_retries = 10
        
        while not success and retries < max_retries:
            try:
                user_prompt = f"Generate a training pair for: {condition}, with messy OCR lab text or clinical notes."
                
                # New SDK syntax for generation
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        response_schema=TrainingPair,
                        temperature=0.4, 
                    ),
                )
                
                f.write(json.dumps(response.parsed.model_dump()) + "\n")
                print(f"[{current_count}/{len(medquad_conditions)}] ✅ Success: {condition}")
                success = True
                time.sleep(1) # API Rate Limit protection
                
            except Exception as e:
                err_msg = str(e).lower()
                if any(code in err_msg for code in ["503", "429", "unavailable", "high demand", "deadline"]):
                    retries += 1
                    backoff_time = 2 ** retries # Exponential backoff
                    print(f"[{current_count}/{len(medquad_conditions)}] ⚠️ Server Busy (503/429). Retry {retries}/{max_retries} in {backoff_time}s...")
                    time.sleep(backoff_time)
                else:
                    print(f"[{current_count}/{len(medquad_conditions)}] ❌ Non-Retryable Error on {condition}: {e}")
                    break 

        if not success:
            print(f"[{current_count}/{len(medquad_conditions)}] ❌ PERMANENT FAILURE: Could not generate data for {condition} after {max_retries} attempts.")

print(f"\nGeneration complete! Dataset saved to {output_filename}")
