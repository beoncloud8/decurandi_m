# Privacy Architecture: The Edge Scrubbing Layer

Privacy is the core pillar of Decurandi. Unlike traditional AI medical assistants that send raw patient data to the cloud, Decurandi implements a multi-stage security protocol.

## The PHI Problem

When a patient describes their symptoms, they often include **Protected Health Information (PHI)** such as:
- Names
- Phone numbers
- Specific dates
- Geographic locations

Sending this raw data to a cloud LLM can violate privacy standards (like HIPAA in the US) if not handled correctly.

## The Decurandi Solution: Edge Scrubbing

Decurandi uses a specialized model (simulated in the current version by `mockGemmaScrub`) intended to run on the user's "edge" device (browser or mobile app).

3.  **Hybrid Edge Detection**: Decurandi is designed to be hardware-agnostic. It uses a "Hybrid" logic to detect the environment:
    - **Local Mode**: It first attempts to connect to a local Ollama server (running Gemma 4). If successful, the data never leaves the device during scrubbing.
    - **Simulation Mode**: If no local model is detected (e.g., on older hardware), it automatically falls back to a **Simulated Edge Agent**. Users can choose between:
        - **Gemma 4 E2B**: Optimized for speed and low-compute environments.
        - **Gemma 4 E4B**: Optimized for high-quality clinical reasoning and multi-modal tasks.
4.  **Routing**: The scrubbed, anonymized payload is then sent to the cloud for deeper clinical reasoning by **MedGemma 1.5 27B**.


### Implementation Snippet

In `src/App.jsx`, the scrubbing process is managed by the `getEdgeScrub` orchestrator:

```javascript
// Step 1: Edge Scrubbing (Hybrid Orchestrator)
const edgeResponse = await getEdgeScrub(transcript, setLoadingMsg);
// This automatically chooses between Local Ollama and Simulated Gemini.
```



By the time the data reaches the cloud API, it is purely clinical and contains no identifiable patient information.

---
[Next: API Integration](./04-api-integration.md)
