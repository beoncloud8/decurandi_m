import os
import json
import glob

def clean_rag_data():
    base_dir = "decurandi_rag/scraped_data"
    manifest_path = "decurandi_rag/scraped_manifest.json"
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Keywords that indicate a failed or blocked scrape
    bad_keywords = [
        "Checking your browser before accessing",
        "Click here if you are not automatically redirected",
        "Access Denied",
        "403 Forbidden",
        "404 Not Found",
        "Please enable cookies",
        "Are you a robot"
    ]

    deleted_count = 0
    updated_manifest = []
    
    # Fast path: build dictionary of manifest items by local_path
    manifest_map = {item.get("local_path", ""): item for item in manifest}

    md_files = glob.glob(f"{base_dir}/**/*.md", recursive=True)
    
    for filepath in md_files:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            print(f"Could not read {filepath}: {e}")
            continue
            
        is_bad = False
        reason = ""
        
        # Check for bad keywords
        for kw in bad_keywords:
            if kw.lower() in content.lower():
                is_bad = True
                reason = f"Contains anti-bot/error keyword: '{kw}'"
                break
                
        # Strip front matter and check length of actual content
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                body = parts[2].strip()
            else:
                body = content
        else:
            body = content

        # A valid clinical document should have a reasonable amount of text
        # If the body is less than 300 characters, it's likely just a stub or error.
        if len(body) < 300:
            is_bad = True
            reason = f"Content too short (length: {len(body)})"
            
        if is_bad:
            print(f"Deleting bad file: {filepath} | Reason: {reason}")
            os.remove(filepath)
            deleted_count += 1
            
            # Update manifest entry
            rel_path = os.path.relpath(filepath, "decurandi_rag")
            if rel_path in manifest_map:
                manifest_map[rel_path]["status"] = "failed"
                manifest_map[rel_path]["error"] = reason

    # Save manifest
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(list(manifest_map.values()), f, indent=2)
        
    print(f"\nCleanup Complete. Deleted {deleted_count} bad files.")

if __name__ == "__main__":
    clean_rag_data()
