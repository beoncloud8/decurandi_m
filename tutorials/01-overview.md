# Decurandi: Project Overview

Decurandi is a privacy-first, AI-driven medical information system designed to bridge the critical information gap between patients and medical providers. By leveraging local edge processing and advanced cloud-based clinical reasoning, Decurandi ensures that medical consultations are more effective, efficient, and secure.

## The Vision

The name **Decurandi** comes from the Latin "de curando," relating to the act of healing or caring. Our goal is to transform the first few minutes of a medical encounter—the intake and history gathering—into a high-fidelity, structured clinical brief that allows doctors to focus on diagnosis and treatment rather than data entry.

## Key Features

- **Multi-Modal Intake**: Support for voice-to-text and manual symptom entry.
- **Privacy Guard (Edge Scrubbing)**: A specialized "Edge" layer (simulated via Gemma) that scrubs Protected Health Information (PHI) before any data leaves the local device.
- **MedGemma Clinical Intelligence**: Integration with specialized medical LLMs (via Gemini API) to generate structured clinical summaries.
- **Configurable Edge Intelligence**: Choose between **Gemma 4 E2B** (fast/efficient) and **Gemma 4 E4B** (high-reasoning) based on device capabilities.
- **Dual-View Results**:
    - **Doctor's Note**: A professional HPI (History of Present Illness), Red Flags, and Differential Diagnosis (DDx) for the clinician.
    - **Patient Guide**: A simplified, low-literacy summary with actionable questions for the patient to ask during their visit.

## Technology Stack

- **Frontend**: React 19 + Vite
- **Styling**: Vanilla CSS with Glassmorphism and modern UI tokens.
- **AI Models**:
    - **Gemma (Edge)**: PHI Scrubbing and Clinical Extraction (Local).
    - **Gemini 1.5 Pro (Cloud)**: MedGemma Clinical Evaluation.

---
[Next: Getting Started](./02-getting-started.md)
