# Decurandi RAG Web Scraping Implementation Plan

To prevent clinical hallucinations and ensure the MedGemma expert model bases its differential diagnoses (DDx) on authoritative, medically sanctioned literature, we need to gather clean, high-quality, structured text from the web links you have curated.

This plan details a robust, resilient, and polite web scraping system tailored for the **four curated source files**:
1. `hearing_and_deafness_diseases.txt`
2. `mental_health_illness_and_disorder.txt`
3. `rare_and_genetic_diseases.txt`
4. `top_diseases_medquad.txt`

---

## 1. Architectural Overview & Workflow

The scraping pipeline will be implemented as a modular Python script (`RAG/scrape_literature.py`) utilizing the existing virtual environment (`venv`). It operates in five sequential phases:

```mermaid
graph TD
    A[1. Parse Curated Files] -->|Extract Disease Name, Source, URL| B(2. Manifest Check)
    B -->|Already Scraped & Valid| C[Skip / Load from Cache]
    B -->|New or Failed URL| D[3. Fetch with Rate Limits]
    D -->|HTTP Request / Retry Loop| E{Success?}
    E -->|No| F[Log Failure to Manifest]
    E -->|Yes| G[4. Domain-Specific Content Extraction]
    G -->|Clean DOM, Strip Boilerplate| H[5. Convert to Markdown & Save]
    H -->|Update Manifest & Cache| I[RAG / Vertex AI Ready]
```

---

## 2. Phase 1: Source File Parsing
We will parse each of the four curated files using regular expressions. The parser will extract:
- **Category**: Derived from the header or the file name (e.g., `top_diseases_medquad`).
- **Disease Name**: Extracted from the numbered list headings (e.g., `Alzheimer's Disease`).
- **Source Label**: The domain identifier (e.g., `Merck Manual Professional`, `PubMed Central (PMC)`, `GARD`).
- **Target URL**: The absolute web address.

### Example Regex Extractor Pattern
```python
# Match disease list items (e.g., "1. Breast Cancer")
disease_pattern = re.compile(r"^\d+\.\s+(.+)$")
# Match bullet points with sources and URLs (e.g., "   - Merck Manual Professional: https://...")
url_pattern = re.compile(r"^\s+-\s+([^:]+)?:\s*(https?://\S+)")
# Match bullets with just URLs
direct_url_pattern = re.compile(r"^\s+-\s*(https?://\S+)")
```

---

## 3. Phase 2: Resilience, Caching & Polite Crawling

Authoritative medical sites (especially government platforms like PubMed Central and NIH GARD) implement strict security controls and rate limiters. To ensure the script is not blocked and can handle failures gracefully, we will implement:

### Caching and Resumability
- **Manifest Tracking**: A master JSON file (`RAG/scraped_manifest.json`) will keep track of every URL, its state (`success`, `failed`, or `pending`), target file path, and timestamps.
- **Local Page Cache**: Raw HTML downloads will be stored in a `.cache/` directory. If we need to refine our parsing or cleaning algorithms later, we can re-run the text extractor on the local cache without hitting the external web servers again.
- **Resumability**: If the script is interrupted (due to network failure, system sleep, or user cancellation), running it again will automatically skip successfully scraped URLs and resume exactly where it left off.

### Polite Harvesting Controls
- **Rate Limiting**: Introduce a random delay (`1.5` to `3.0` seconds) between requests to the same domain.
- **Headers & Identity**: Standardize user-agent strings representing a realistic browser to avoid automated scraping filters.
- **Retry Mechanism with Exponential Backoff**: Implement a retry decorator for HTTP requests. If a `503 Service Unavailable`, `429 Too Many Requests`, or connection timeout occurs, the script will wait and retry (e.g., after 2s, 4s, 8s) before logging a failure.

---

## 4. Phase 3: Domain-Specific Content Extraction

Authoritative medical web pages are surrounded by massive amounts of "boilerplate" content (navigation links, cookie banners, sidebars, related posts, footers, search bars). To keep the RAG database pure, we will filter and extract only the relevant clinical content container for each major domain:

| Medical Domain | Main Target Containers / Elements | Exclusions (Stripped Elements) |
| :--- | :--- | :--- |
| **Merck Manual Professional** | `.topic__content`, `.topic__header`, `section.section` | `.topic__sidebar`, `.header`, `.footer`, `.topic__related-resources`, advertisements, cookie bars |
| **PubMed Central (PMC)** | `#mc_article`, `article`, `.jig-ncbi-g-body-wrapper` | Navigation bars, journal headers, citation tools, sidebar widgets, references list (optional, to reduce noise) |
| **GARD (NIH Rare Diseases)** | `.detailed-page`, `#maincontent`, `article` | Site header, search forms, footer, GARD organization links |
| **MedlinePlus** | `#maincontent`, `article`, `.page-section` | Sidebar links, standard MedlinePlus search widgets, NIH footer |
| **Generic (CDC, NIDCD)** | Main `article` or the wrapper div holding paragraphs | Headers, footers, social share widgets |

---

## 5. Phase 4: Output Organization & Formatting

For RAG to perform optimally, the scraped data must be cleanly formatted and well-organized:

1. **HTML-to-Markdown Conversion**:
   Using `BeautifulSoup` and `markdownify`, we will convert the cleaned HTML body into a readable Markdown (`.md`) format. Markdown preserves crucial semantic structures (headings, lists, bold text, tables) which are vital for vector embeddings and document chunking.
2. **Directory Structure**:
   Scraped documents will be saved inside the `RAG/scraped_data/` directory, sub-divided by category folders:
   ```bash
   RAG/scraped_data/
   ├── top_diseases_medquad/
   │   ├── breast_cancer_merck_manual_professional.md
   │   └── prostate_cancer_pubmed_central_pmc.md
   ├── mental_health_illness_and_disorder/
   │   └── anxiety_disorders_merck_manuals_professional.md
   ├── rare_and_genetic_diseases/
   │   └── brugada_syndrome_gard.md
   └── hearing_and_deafness_diseases/
       └── lamm_syndrome_gard.md
   ```
3. **Clinical Metadata Header**:
   Every generated `.md` file will begin with a standardized YAML front-matter metadata block. This guarantees that during RAG retrieval, the model can extract and attribute the exact source, disease, and reference URL:
   ```markdown
   ---
   disease: "Breast Cancer"
   category: "Top Diseases from MedQuAD"
   source: "Merck Manual Professional"
   original_url: "https://www.merckmanuals.com/professional/gynecology-and-obstetrics/breast-disorders/breast-cancer"
   scraped_at: "2026-05-18T12:30:00Z"
   ---
   
   # Breast Cancer
   
   ## Symptoms and Signs
   ...
   ```

---

## 6. Execution & Safety Controls

1. **Dry-Run Mode**: 
   We will first implement a `--dry-run` or validation flag that parses the four text files and counts all unique URLs without making any HTTP requests. This lets us verify that our URL parsers are 100% accurate before starting the scraper.
2. **Diagnostic Summary**: 
   At the end of execution, the script will output a clean console report showing:
   - Total URLs parsed.
   - Successful downloads.
   - Cached hits (skipped).
   - Failed URLs (categorized by error type, e.g., 404, Timeout).

---

## 7. Next Steps & Implementation Action Plan
Once you approve and provide the green light, we will:
1. Create the `RAG/scrape_literature.py` scraper script.
2. Run a **Dry Run** to parse the files and confirm we've captured all URLs correctly.
3. Validate necessary Python packages inside your virtual environment (`venv`).
4. Execute the scraper in batches to fetch, clean, and store the clinical literature.
5. Generate the finalized RAG dataset and metadata manifest.
