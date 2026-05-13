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

### How it works:

1.  **Local Capture**: The raw transcript is captured locally.
2.  **Edge Analysis**: The local model (Gemma) analyzes the text to:
    - Identify and remove PHI.
    - Extract structured clinical data (symptoms, onset, vitals).
3.  **Routing**: The scrubbed, anonymized payload is then sent to the cloud for deeper clinical reasoning.

### Implementation Snippet

In `src/App.jsx`, the scrubbing process is the first step of the `handleProcess` function:

```javascript
// Step 1: Local Scrubbing (Privacy Guard)
setLoadingMsg("Gemma 4 Edge: Scrubbing PHI & extracting clinical data...");
const anonymizedPayload = await mockGemmaScrub(transcript);
```

By the time the data reaches the cloud API, it is purely clinical and contains no identifiable patient information.

---
[Next: API Integration](./04-api-integration.md)
