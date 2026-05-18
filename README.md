# Decurandi

**Decurandi** is a privacy-first, AI-driven medical information system designed to bridge the information gap between patients and medical providers.

## 📚 Project Tutorials

We have created a comprehensive set of tutorials to help you understand and develop Decurandi:

1.  [**Project Overview**](./tutorials/01-overview.md): Vision, features, and tech stack.
2.  [**Getting Started**](./tutorials/02-getting-started.md): Installation and environment setup.
3.  [**Privacy Architecture**](./tutorials/03-privacy-architecture.md): How our Edge Scrubbing layer protects patient data.
4.  [**API Integration**](./tutorials/04-api-integration.md): Deep dive into MedGemma and Gemini API.
5.  [**UI/UX Design**](./tutorials/05-ui-ux-design.md): Understanding the glassmorphism design system.
6.  [**Local Gemma Setup (Ollama + Hybrid Fallback)**](./tutorials/06-gemma-local-tutorial.md)
7.  [**Literature Grounding & RAG (Vertex AI Search)**](./tutorials/07-vertex-ai-rag-tutorial.md)
8.  [**Production Deployment (Vertex AI Endpoints)**](./tutorials/08-vertex-ai-deployment.md)



## 🏆 Hackathon Submission Strategy

Decurandi is designed to impress judges by solving the "AI Cost vs. Privacy" paradox:
- **Local-First (Privacy)**: Emphasize that the Edge Scrubbing layer can run on **Ollama** (Gemma 4 E2B), meaning PHI never has to leave the device.
- **Hybrid Intelligence (Cost)**: We use the **Gemini API** as a high-fidelity simulator for **MedGemma 1.5 27B**, allowing for advanced reasoning without the high cost of dedicated GPU hosting during the PoC phase.
- **Scalability**: Point to the **Vertex AI Roadmap** in the tutorials to show a clear path to enterprise-grade, HIPAA-compliant deployment.

## 🚀 Quick Start

1.  `npm install`
2.  `cp .env.local.example .env.local` (Add your Gemini API Key)
3.  `npm run dev`

---
*Built with React, Vite, and Gemini.*

