# Literature Grounding & RAG Tutorial (Vertex AI Search)

To prevent AI hallucination and ensure the MedGemma expert model bases its differential diagnosis (DDx) on actual medical facts, Decurandi uses a Retrieval-Augmented Generation (RAG) architecture powered by Vertex AI Search.

This tutorial explains where to get the data and how to build the Vertex AI Search datastore.

## Step 1: Acquiring the Medical Documents
You need to index authoritative, medically sanctioned literature. Do not use random internet scrapes.

**Recommended Sources for the Hackathon:**
1. **Merck Manuals (Professional Version):** The most straightforward way to get a solid medical baseline. While you can't download their entire DB easily, you can save specific clinical topic pages (e.g., "Appendicitis", "Pneumonia") as PDF files for the prototype.
2. **PubMed Central (PMC) Open Access Subset:** You can download thousands of peer-reviewed medical papers for free.
   - *Link:* [https://www.ncbi.nlm.nih.gov/pmc/tools/openftlist/](https://www.ncbi.nlm.nih.gov/pmc/tools/openftlist/)
3. **StatPearls / Clinical Guidelines:** Many clinical guidelines are available as public PDFs via the NIH or specific health organizations (e.g., AHA for heart guidelines).

*For the hackathon prototype, download 10-20 high-quality PDFs covering a few specific clinical scenarios (e.g., Abdominal Pain, Respiratory Distress) rather than trying to index the entire medical canon.*

## Step 2: Uploading to Google Cloud Storage (GCS)
Before Vertex AI can index the files, they must live in a Cloud Storage bucket.

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Navigate to **Cloud Storage > Buckets**.
3. Create a new bucket (e.g., `decurandi-medical-literature`).
4. Upload all your PDF documents into this bucket.

## Step 3: Creating the Vertex AI Search Datastore
1. In the Google Cloud Console, navigate to **Vertex AI Search and Conversation** (sometimes listed under "Agent Builder").
2. Click **New App** and select **Search**.
3. Choose the features you want (Generic search is fine).
4. For the **Data Store**, select **Create New Data Store**.
5. Choose **Cloud Storage** as your data source.
6. Provide the path to your GCS bucket (e.g., `gs://decurandi-medical-literature/*`).
7. Select **Unstructured documents** (since you are uploading PDFs).
8. Click **Create**.

> [!NOTE]
> It may take anywhere from 15 minutes to an hour for Vertex AI to parse, chunk, and index the PDFs depending on the volume of text.

## Step 4: Connecting the Orchestrator
Once indexed, you can query this datastore using the Gemini API (which now supports Vertex Search grounding out-of-the-box).

When you make a call to the MedGemma (or Gemini 1.5 Pro) model in the cloud, you pass the `tools` parameter linking to your datastore:

```json
{
  "tools": [
    {
      "retrieval": {
        "vertexAiSearch": {
          "datastore": "projects/YOUR_PROJECT_ID/locations/global/collections/default_collection/dataStores/YOUR_DATASTORE_ID"
        }
      }
    }
  ]
}
```

The model will now automatically search your PDFs, extract the relevant clinical guidelines, and use them to formulate the Provider Brief, ensuring 100% grounded outputs.

---
[Next: Production Deployment](./08-vertex-ai-deployment.md)
