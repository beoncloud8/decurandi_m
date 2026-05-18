#!/usr/bin/env python3
import os
import re
import sys
import json
import time
import random
import argparse
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md

# Authoritative user agent to simulate a standard browser
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15"
]

RAG_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(RAG_DIR, ".cache")
OUTPUT_DIR = os.path.join(RAG_DIR, "scraped_data")
MANIFEST_PATH = os.path.join(RAG_DIR, "scraped_manifest.json")

# Ensure necessary directories exist
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def slugify(text):
    """Converts a string to a clean filename/directory slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s-]+", "_", text)
    return text.strip("_")

def infer_source_from_url(url):
    """Infers the site source name from the URL if not provided."""
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    if "merckmanuals.com" in domain:
        return "Merck Manual Professional"
    elif "ncbi.nlm.nih.gov" in domain or "pmc.ncbi" in domain:
        return "PubMed Central (PMC)"
    elif "rarediseases.info.nih.gov" in domain or "rarediseases.info" in domain:
        return "GARD"
    elif "medlineplus.gov" in domain:
        if "genetics" in url:
            return "MedlinePlus Genetics"
        return "MedlinePlus"
    elif "cdc.gov" in domain:
        return "CDC"
    elif "nidcd.nih.gov" in domain:
        return "NIDCD"
    else:
        return domain.replace("www.", "")

def parse_source_file(file_path):
    """Parses a curated txt file containing diseases and corresponding URLs."""
    category = os.path.splitext(os.path.basename(file_path))[0]
    diseases = []
    current_disease = None
    
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue
        
        # Check if it starts with "Category:"
        if line_str.startswith("Category:"):
            category_val = line_str.replace("Category:", "").strip()
            if category_val:
                category = category_val
            continue
        
        # Skip separator lines (like ==== or ----)
        if all(c == '=' for c in line_str) or all(c == '-' for c in line_str):
            continue
            
        # Match disease list items (e.g., "1. Breast Cancer")
        disease_match = re.match(r"^(\d+)\.\s+(.+)$", line_str)
        if disease_match:
            current_disease = disease_match.group(2).strip()
            continue
            
        # Match bullet points: e.g., "   - Merck Manual Professional: https://..." or "   - https://..."
        if line_str.startswith("-") or line_str.startswith("*"):
            if line_str.startswith("*Note:") or line_str.startswith("- Note:"):
                continue
                
            bullet_content = line_str[1:].strip()
            
            # Find the URL in the bullet content
            url_match = re.search(r"(https?://\S+)", bullet_content)
            if url_match:
                url = url_match.group(1).strip()
                # Clean trailing punctuation from URL (common in notes/copy-paste)
                url = url.rstrip(").,;")
                
                # Extract source name
                source_part = bullet_content.replace(url_match.group(1), "").strip()
                source_part = source_part.rstrip(":").strip()
                
                # If source is empty, try to infer from domain
                if not source_part:
                    source_part = infer_source_from_url(url)
                
                if current_disease:
                    diseases.append({
                        "category": category,
                        "disease": current_disease,
                        "source": source_part,
                        "url": url
                    })
    return diseases

def parse_all_source_files():
    """Parses all 4 predefined curated text files in RAG directory."""
    files = [
        "hearing_and_deafness_diseases.txt",
        "mental_health_illness_and_disorder.txt",
        "rare_and_genetic_diseases.txt",
        "top_diseases_medquad.txt"
    ]
    all_links = []
    for file_name in files:
        file_path = os.path.join(RAG_DIR, file_name)
        if os.path.exists(file_path):
            all_links.extend(parse_source_file(file_path))
        else:
            print(f"Warning: Curated file not found: {file_path}", file=sys.stderr)
    return all_links

def load_or_init_manifest(all_links):
    """Loads manifest JSON or initializes it with newly parsed URLs."""
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                manifest = json.load(f)
            # Re-map manifest to dictionary by URL for easy lookup
            manifest_dict = {item["url"]: item for item in manifest}
        except Exception as e:
            print(f"Error reading manifest: {e}. Reinitializing...", file=sys.stderr)
            manifest_dict = {}
    else:
        manifest_dict = {}
        
    updated_manifest = []
    for link in all_links:
        url = link["url"]
        # Determine slug paths
        cat_slug = slugify(link["category"])
        disease_slug = slugify(link["disease"])
        source_slug = slugify(link["source"])
        filename = f"{disease_slug}_{source_slug}.md"
        local_path = os.path.join(OUTPUT_DIR, cat_slug, filename)
        
        if url in manifest_dict:
            # Preserve existing success/failed status
            item = manifest_dict[url]
            # Update local path in case category names/slugification changed
            item["local_path"] = os.path.relpath(local_path, RAG_DIR)
            updated_manifest.append(item)
        else:
            # Add new item as pending
            updated_manifest.append({
                "category": link["category"],
                "disease": link["disease"],
                "source": link["source"],
                "url": url,
                "status": "pending",
                "local_path": os.path.relpath(local_path, RAG_DIR),
                "error": None,
                "scraped_at": None
            })
            
    # Save the synchronized manifest
    save_manifest(updated_manifest)
    return updated_manifest

def save_manifest(manifest):
    """Saves manifest list back to disk."""
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

def clean_and_extract_content(html_content, url, source):
    """Parses clean text content depending on target medical site structure."""
    soup = BeautifulSoup(html_content, "html.parser")
    domain = urlparse(url).netloc.lower()
    
    main_body = None
    
    # Domain-specific selectors
    if "merckmanuals.com" in domain:
        # Merck Professional uses section.section or .topic__content
        main_body = soup.select_one(".topic__content") or soup.select_one("section.section")
        if main_body:
            # Remove related topics widgets and share widgets
            for waste in main_body.select(".topic__related-resources, .topic__sidebar, .topic__header-actions"):
                waste.decompose()
                
    elif "ncbi.nlm.nih.gov" in domain or "pmc.ncbi" in domain:
        # PubMed Central uses article body selectors, MedGen uses #maincontent
        main_body = (
            soup.select_one("#mc_article") or 
            soup.select_one("article") or 
            soup.select_one(".jig-ncbi-g-body-wrapper") or 
            soup.select_one("#maincontent") or
            soup.select_one(".rprt")
        )
        if main_body:
            # Exclude references lists or huge side navigation panels if present
            for waste in main_body.select(".ref-list, .reflist, #right-column, .fm-author, .contrib-group"):
                waste.decompose()
                
    elif "rarediseases.info.nih.gov" in domain or "rarediseases.info" in domain:
        # NIH GARD uses maincontent or detailed-page divs
        main_body = soup.select_one(".detailed-page") or soup.select_one("#maincontent") or soup.select_one("article")
        
    elif "medlineplus.gov" in domain:
        # MedlinePlus uses article or maincontent
        main_body = soup.select_one("article") or soup.select_one("#maincontent") or soup.select_one(".page-section")
        if main_body:
            # Strip standard MedlinePlus sharing, headers and menus
            for waste in main_body.select("#nav-main, .sharing, .top-links, #main-header"):
                waste.decompose()
                
    elif "cdc.gov" in domain:
        main_body = soup.select_one("article") or soup.select_one("#maincontent") or soup.select_one(".body-content")
        
    elif "nidcd.nih.gov" in domain:
        main_body = soup.select_one("article") or soup.select_one("#maincontent")
        
    # Fallback to general semantic tags
    if not main_body:
        main_body = soup.select_one("main") or soup.select_one("article") or soup.select_one("#content") or soup.select_one("#main") or soup.body
        
    if not main_body:
        return ""
        
    # Decompose unwanted elements only within main_body to prevent catastrophic layout deletion
    for el in main_body(["script", "style", "svg", "iframe", "input", "button", "noscript"]):
        el.decompose()
        
    # Convert BeautifulSoup chunk to clean Markdown
    html_str = str(main_body)
    markdown_text = md(html_str, heading_style="ATX", strip=["a"]) # strip <a> tags to prevent noise from citation links
    
    # Strip excessive duplicate white spaces/newlines
    markdown_text = re.sub(r"\n{3,}", "\n\n", markdown_text)
    return markdown_text.strip()

def fetch_page_html(url, cache_path):
    """Fetches HTML with retry-loop + local cache layer."""
    # Check if raw HTML cache already exists
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            return f.read()
            
    # If not cached, proceed with HTTP fetch
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    retries = 3
    backoff = 2.0
    
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, timeout=15)
            # Log any bad HTTP status
            response.raise_for_status()
            
            # Save raw HTML to cache
            with open(cache_path, "w", encoding="utf-8") as f:
                f.write(response.text)
                
            return response.text
        except requests.exceptions.RequestException as e:
            if attempt == retries - 1:
                raise e
            time.sleep(backoff)
            backoff *= 2.0

def execute_scraping(manifest, limit=None):
    """Scrapes pending pages and updates manifest progress."""
    success_count = 0
    fail_count = 0
    skipped_count = 0
    
    pending_items = [item for item in manifest if item["status"] not in ("success", "skipped")]
    total_pending = len(pending_items)
    
    if total_pending == 0:
        print("All URLs in manifest are already successfully scraped!")
        return
        
    print(f"Starting execution loop: {total_pending} URLs currently pending.")
    
    scraped_this_run = 0
    
    for idx, item in enumerate(pending_items):
        if limit and scraped_this_run >= limit:
            print(f"Reached execution batch limit of {limit} pages. Stopping.")
            break
            
        url = item["url"]
        disease = item["disease"]
        source = item["source"]
        local_path = os.path.join(RAG_DIR, item["local_path"])
        
        print(f"[{idx+1}/{total_pending}] Processing: {disease} from {source} ...")
        
        # Create cache key slug
        url_hash = slugify(url.replace("https://", "").replace("http://", ""))[:120]
        cache_path = os.path.join(CACHE_DIR, f"{url_hash}.html")
        
        try:
            # Polite random crawl sleep (only if fetching from web, not loading from cache)
            if not os.path.exists(cache_path):
                sleep_time = random.uniform(1.5, 3.0)
                time.sleep(sleep_time)
                
            html = fetch_page_html(url, cache_path)
            
            # Parse and clean HTML to markdown
            markdown_content = clean_and_extract_content(html, url, source)
            
            if not markdown_content:
                raise ValueError("Extracted document content is empty.")
                
            # Create category subdirectories
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # Write markdown file with YAML Front Matter metadata
            with open(local_path, "w", encoding="utf-8") as f:
                f.write("---\n")
                f.write(f'disease: "{disease}"\n')
                f.write(f'category: "{item["category"]}"\n')
                f.write(f'source: "{source}"\n')
                f.write(f'original_url: "{url}"\n')
                f.write(f'scraped_at: "{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}"\n')
                f.write("---\n\n")
                f.write(f"# {disease} - Clinical Summary\n\n")
                f.write(markdown_content)
                
            item["status"] = "success"
            item["error"] = None
            item["scraped_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            success_count += 1
            scraped_this_run += 1
            
        except Exception as e:
            error_msg = str(e)
            print(f"Error scraping {url}: {error_msg}", file=sys.stderr)
            item["status"] = "failed"
            item["error"] = error_msg
            fail_count += 1
            
        # Write progress to manifest file after each URL
        save_manifest(manifest)
        
    print(f"\nBatch processing finished.")
    print(f"Downloaded & Cleaned: {success_count}")
    print(f"Failed: {fail_count}")

def print_dry_run_validation(manifest):
    """Outputs a beautifully structured Markdown dry run report for validation."""
    print("# Decurandi RAG Dry-Run Validation Report")
    print("=========================================\n")
    print(f"Total Unique Clinical URLs Detected: **{len(manifest)}**\n")
    
    # Group by category
    categories = {}
    for item in manifest:
        cat = item["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)
        
    print("### Category Summary Table")
    print("| Category Name | Curated Diseases | Target URLs to Fetch |")
    print("| :--- | :--- | :--- |")
    for cat, items in categories.items():
        unique_diseases = len(set(i["disease"] for i in items))
        print(f"| {cat} | {unique_diseases} | {len(items)} |")
    print("\n---\n")
    
    print("### Detailed URL Extraction List")
    print("| # | Disease | Source | Target URL | Expected Local Markdown Path |")
    print("| :--- | :--- | :--- | :--- | :--- |")
    for idx, item in enumerate(manifest, 1):
        print(f"| {idx} | {item['disease']} | {item['source']} | <{item['url']}> | `{item['local_path']}` |")

def main():
    parser = argparse.ArgumentParser(description="Decurandi RAG Web Scraping Engine")
    parser.add_argument("--dry-run", action="store_true", help="Parse curated files and generate validation manifest without making requests")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of pages scraped in this run (e.g. for developer verification)")
    args = parser.parse_args()
    
    print("Parsing curated text files...")
    all_links = parse_all_source_files()
    
    if not all_links:
        print("No clinical URLs found in text files. Please check file contents.", file=sys.stderr)
        sys.exit(1)
        
    print("Synchronizing with manifest database...")
    manifest = load_or_init_manifest(all_links)
    
    if args.dry_run:
        print_dry_run_validation(manifest)
    else:
        execute_scraping(manifest, limit=args.limit)

if __name__ == "__main__":
    main()
