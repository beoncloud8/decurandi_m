# Decurandi 🩺

**Decurandi** is a privacy-first, edge-first AI clinical assistant developed for the **Kaggle Gemma Hackathon**. It bridges the gap between patient transcripts and structured clinical intelligence by combining a local, fine-tuned **Gemma 2B** model with a robust Retrieval-Augmented Generation (RAG) system.

By performing patient data scrubbing, medical literature grounding, and clinical summarization locally, Decurandi guarantees complete patient privacy (zero PHI leakage) while operating efficiently on consumer-grade hardware.

---

## 🏗️ System Architecture

Decurandi is split into two primary layers to achieve both visual excellence and clinical reliability:

1. **Frontend Interface (React + Vite)**: A premium, highly responsive user interface designed with a modern glassmorphism aesthetic. It allows medical practitioners to input patient transcripts, interact with the clinical AI agent, and view structured summaries.
2. **AI & Grounding Backend (Python + FastAPI/Flask)**:
   - **Gemma 4 Instruct (2B)**: Fine-tuned with specialized rank-16 medical weights (`load_lora_weights`) to extract clinical symptoms, diagnose candidates, and outline next-step recommendations.
   - **Clinical RAG (ChromaDB)**: Embeds and queries locally-scraped medical literature to ground the model's summaries, preventing hallucinations.
   - **Edge Scrubbing**: Automatically detects and redacts Protected Health Information (PHI) before any external diagnostic simulation occurs.

---

## ⚡ Key Features

- **Local Inference**: Runs a fine-tuned Gemma 2B model completely offline to process highly sensitive medical interactions.
- **Dynamic Retrieval-Augmented Generation (RAG)**: Integrates with a local vector database to enrich Gemma's generation with verified clinical literature.
- **Privacy Guardrails**: Built-in edge filters to scrub patient identifiers (names, dates, contacts).
- **Hybrid AI Fallback**: Support for Gemini API simulation to test larger models (like MedGemma 1.5 27B) during proof-of-concept development.

---

## 🚀 Quick Start

Follow these steps to set up and run the Decurandi application locally.

### 1. Prerequisites
- Python 3.10+
- Node.js 18+
- A Gemini API Key (optional, for simulation/fallback)

### 2. Environment Configuration
Create a `.env` file in the root directory (based on `.env.example`):
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Running the Backend
1. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
2. Install the backend dependencies:
   ```bash
   pip install keras-nlp keras tensorflow chromadb fastapi uvicorn
   ```
3. Run the backend server:
   ```bash
   python server.py
   ```

### 4. Running the Frontend
1. Install node dependencies:
   ```bash
   npm install
   ```
2. Start the Vite development server:
   ```bash
   npm run dev
   ```
3. Open your browser and navigate to `http://localhost:5173`.

---

## 🏆 Kaggle Gemma Hackathon
Decurandi is submitted as a showcase of the power and feasibility of **Gemma** for highly private clinical AI solutions. By running a fine-tuned Gemma 2B locally, we show that state-of-the-art medical summarization and data protection can happen directly on the clinician's machine, keeping patient data where it belongs.

*Built with React, Vite, Gemma, and KerasNLP.*

