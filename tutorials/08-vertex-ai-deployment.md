# Vertex AI Production Deployment: Gemma 4 & MedGemma

> [!NOTE]
> **Hackathon Prototype Status**: This project is designed as a **Cost-Optimized Hybrid PoC**. For the Kaggle Hackathon, we utilize the **Gemini API** and **Local Ollama** to simulate high-end clinical models. This allows for zero-cost testing while proving the architectural validity of the multi-agent system.

The following guide serves as the **Production Roadmap** for organizations ready to scale Decurandi into a private, HIPAA-compliant Google Cloud environment.

## Step 1: Model Garden Access

1.  Go to the [Google Cloud Console](https://console.cloud.google.com/).
2.  Navigate to **Vertex AI > Model Garden**.
3.  Search for **"Gemma 4"** or **"MedGemma"**.
4.  Click **"View Details"** on the model card.

## Step 2: Deployment Configuration

Vertex AI provides pre-built containers (using engines like vLLM) for serving Gemma models.

### For Edge Simulation (Gemma 4 E2B/E4B)
- **Model**: `gemma-4-e2b-it` or `gemma-4-e4b-it`
- **Machine Type**: `g2-standard-8` (1x NVIDIA L4 GPU) is usually sufficient for these compact models.
- **Accelerator**: NVIDIA L4 or T4.

### For Clinical Reasoning (MedGemma 1.5 27B)
- **Model**: `medgemma-1.5-27b-it`
- **Machine Type**: `a2-highgpu-1g` (1x NVIDIA A100 40GB) or `g2-standard-48` (4x NVIDIA L4) to handle the 27B parameter weight and medical reasoning complexity.
- **Accelerator**: NVIDIA A100 or H100.

## Step 3: Deployment Workflow

1.  On the model card in Model Garden, click **Deploy**.
2.  **Endpoint Name**: Give your endpoint a name (e.g., `decurandi-medgemma-prod`).
3.  **Region**: Choose a region close to your users (e.g., `us-central1`).
4.  **Scaling**: Enable "Autoscaling" to manage costs during low-demand periods.
5.  Click **Deploy**. This process usually takes 15-20 minutes.

## Step 4: Connecting the Frontend

In production, you will replace the simple `fetch` calls to the Gemini API with the **Google Cloud Vertex AI SDK**.

### Authentication (IAM)
You must switch from an `API_KEY` to **Service Account Authentication**.
1.  Create a Service Account in IAM with the `Vertex AI User` role.
2.  Download the JSON key (for local dev) or use Workload Identity (for Cloud Run/GKE).

### Production Code Snippet (Node.js)
```javascript
import { PredictionServiceClient } from '@google-cloud/aiplatform';

const client = new PredictionServiceClient();

async function callMedGemmaProduction(payload) {
  const endpoint = `projects/${PROJECT_ID}/locations/${LOCATION}/endpoints/${ENDPOINT_ID}`;
  const instance = { prompt: generateMedGemmaPrompt(payload) };
  
  const [response] = await client.predict({
    endpoint,
    instances: [instance],
  });
  
  return response.predictions[0];
}
```

## Step 5: Security & Compliance
By deploying on Vertex AI, you ensure:
- **Data Residency**: Data stays within your VPC.
- **Encryption**: Data is encrypted at rest and in transit.
- **Access Control**: Strict IAM policies govern who can call the clinical models.

---
[Next: Literature Grounding & RAG](./07-vertex-ai-rag-tutorial.md)
