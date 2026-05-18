import json
import os

def split_user_agent_text(text):
    """
    Splits a single clinical raw text block that contains both user/patient inputs 
    and agent outputs (e.g. patient primer and physician brief).
    """
    if not isinstance(text, str):
        return None
    
    # Meta markers that should be removed
    meta_user_markers = [
        "User Input:", 
        "**User Input:**", 
        "[BEGIN_USER_INPUT]", 
        "User:", 
        "Patient:", 
        "Patiet:", 
        "Patient Presentation:", 
        "PATIENT RECORD:", 
        "PATIENT RECORd:"
    ]
    # Clinical markers that should be preserved as part of the symptoms
    keep_user_markers = ["Pt c/o", "Patient c/o"]
    
    agent_markers = [
        "Agent Output:", 
        "**Agent Output:**", 
        "[BEGIN_AGENT_OUTPUT]", 
        "[BEGIN_PATIENT_PRIMER]",
        "Agent:",
        "Response:"
    ]
    
    # Find the earliest user marker
    user_idx = -1
    user_marker_len = 0
    should_keep_marker = False
    
    for marker in meta_user_markers:
        idx = text.find(marker)
        if idx != -1:
            if user_idx == -1 or idx < user_idx:
                user_idx = idx
                user_marker_len = len(marker)
                should_keep_marker = False
                
    for marker in keep_user_markers:
        idx = text.find(marker)
        if idx != -1:
            if user_idx == -1 or idx < user_idx:
                user_idx = idx
                user_marker_len = len(marker)
                should_keep_marker = True

    # Find the earliest agent marker that occurs after the user marker
    agent_idx = -1
    agent_marker_len = 0
    for marker in agent_markers:
        idx = text.find(marker)
        if idx != -1:
            if user_idx != -1 and idx > user_idx:
                if agent_idx == -1 or idx < agent_idx:
                    agent_idx = idx
                    agent_marker_len = len(marker)
            elif user_idx == -1:
                if agent_idx == -1 or idx < agent_idx:
                    agent_idx = idx
                    agent_marker_len = len(marker)

    if agent_idx != -1:
        if user_idx != -1:
            if should_keep_marker:
                inst_part = text[user_idx : agent_idx].strip()
            else:
                inst_part = text[user_idx + user_marker_len : agent_idx].strip()
        else:
            inst_part = text[:agent_idx].strip()
            
        # Clean up trailing formatting residues
        for suffix in ["**", "[", "```", "]:", "]", "---END OF Note---"]:
            if inst_part.endswith(suffix):
                inst_part = inst_part[:-len(suffix)].strip()
            if inst_part.startswith(suffix):
                inst_part = inst_part[len(suffix):].strip()
                
        # Extract the response part, keeping the [BEGIN_PATIENT_PRIMER] tag intact
        primer_idx = text.find("[BEGIN_PATIENT_PRIMER]")
        if primer_idx != -1 and primer_idx >= agent_idx:
            resp_part = text[primer_idx:].strip()
        else:
            resp_part = text[agent_idx + agent_marker_len:].strip()
            
        for suffix in ["```", "]", "**", "[/END_AGENT_OUTPUT]", "[END_AGENT_OUTPUT]"]:
            if resp_part.endswith(suffix):
                resp_part = resp_part[:-len(suffix)].strip()
            if resp_part.startswith(suffix):
                resp_part = resp_part[len(suffix):].strip()
                
        if inst_part and resp_part:
            return inst_part.strip(), resp_part.strip()
            
    return None

def extract_real_pair(item):
    """
    Recursively unpacks nested JSON string representations, dicts, 
    and hybrid strings to isolate the true instruction and response pair.
    """
    if isinstance(item, str):
        item_stripped = item.strip()
        
        # 1. Check if it is a JSON string
        if (item_stripped.startswith('{') and item_stripped.endswith('}')) or (item_stripped.startswith('[') and item_stripped.endswith(']')):
            try:
                parsed = json.loads(item)
                return extract_real_pair(parsed)
            except Exception:
                pass
                
        # 2. Check if the string contains a User/Agent split
        split_res = split_user_agent_text(item)
        if split_res:
            return split_res
            
        return None

    if isinstance(item, dict):
        # 3. Direct key matching
        inst = item.get('instruction') or item.get('User Input') or item.get('User') or item.get('user_input')
        resp = item.get('response') or item.get('Agent Output') or item.get('Agent') or item.get('agent_output')
        
        # Resolve values recursively
        resolved_inst = extract_real_pair(inst) if isinstance(inst, str) else None
        resolved_resp = extract_real_pair(resp) if isinstance(resp, str) else None
        
        if resolved_resp:
            return resolved_resp
            
        if resolved_inst:
            return resolved_inst
            
        if inst and resp:
            final_inst = resolved_inst[0] if resolved_inst else inst
            final_resp = resolved_resp[1] if resolved_resp else resp
            
            if isinstance(final_inst, str) and isinstance(final_resp, str):
                # Strip out metadata prompts from instructions
                clean_prefix = 'Generate a training pair for:'
                if final_inst.startswith(clean_prefix):
                    final_inst = final_inst[len(clean_prefix):].strip()
                    suffix = ', with messy OCR lab text or clinical notes.'
                    if final_inst.endswith(suffix):
                        final_inst = final_inst[:-len(suffix)].strip()
                        
                if '[BEGIN_PATIENT_PRIMER]' in final_resp:
                    return final_inst, final_resp
                    
                split_resp = split_user_agent_text(final_resp)
                if split_resp:
                    return split_resp
                    
        # 4. Fallback search through all dictionary values
        for k, v in item.items():
            unpacked = extract_real_pair(v)
            if unpacked:
                return unpacked

    return None

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(base_dir, "decurandi_synthetic_data.jsonl")
    output_file = os.path.join(base_dir, "decurandi_synthetic_data_clean.jsonl")

    if not os.path.exists(input_file):
        print(f"Error: Input file {input_file} not found.")
        return

    print("Reading and cleaning dataset with Clinical Parsing Engine...")
    with open(input_file, "r", encoding="utf-8") as f:
        raw_lines = [json.loads(line) for line in f if line.strip()]

    cleaned_pairs = []
    failed_count = 0

    for idx, line in enumerate(raw_lines):
        pair = extract_real_pair(line)
        if pair:
            cleaned_pairs.append(pair)
        else:
            failed_count += 1

    print(f"Extraction completed. Total raw records: {len(raw_lines)}")
    print(f"Successfully cleaned: {len(cleaned_pairs)}")
    print(f"Failed to clean: {failed_count}")

    # Deduplicate based on the instruction (clinical prompt)
    seen_instructions = set()
    deduplicated_pairs = []
    
    for inst, resp in cleaned_pairs:
        # Standardize whitespace for comparison
        inst_key = " ".join(inst.split()).lower()
        if inst_key not in seen_instructions:
            seen_instructions.add(inst_key)
            deduplicated_pairs.append({"instruction": inst, "response": resp})

    print(f"Deduplication completed. Removed {len(cleaned_pairs) - len(deduplicated_pairs)} duplicate rows.")
    print(f"Final high-quality dataset size: {len(deduplicated_pairs)}")

    # Write out the clean JSONL
    print(f"Saving cleaned dataset to {output_file}...")
    with open(output_file, "w", encoding="utf-8") as f:
        for pair in deduplicated_pairs:
            f.write(json.dumps(pair) + "\n")

    print("\nDataset successfully cleaned and ready for fine-tuning! 🎉")

if __name__ == "__main__":
    main()
