# Local Gemma Setup Tutorial

For Decurandi, the edge agent needs to run locally. Since you are prototyping on a Mac, the most efficient way to run Gemma models locally is by using **Ollama**. Ollama wraps the model weights and provides a simple local API endpoint (similar to the OpenAI API) that your frontend can call.

## Step 1: Install Ollama
Download and install Ollama for macOS from their official website:
[https://ollama.com/download/mac](https://ollama.com/download/mac)

Alternatively, if you use Homebrew, you can run:
```bash
brew install --cask ollama
```

## Step 2: Download the Gemma Model
Once Ollama is installed and running (you will see the Ollama icon in your Mac menu bar), open your terminal and pull the Gemma model.

*Note: As of writing, Gemma 2 (e.g., 2B and 9B) is available. "Gemma 4" is a hackathon-specific naming or future iteration, so we use `gemma2:2b` as the perfect edge equivalent for your prototype.*

Run this command to download the 2-billion parameter model (ideal for edge devices):
```bash
ollama run gemma2:2b
```

Wait for the download to finish. Once it finishes, it will drop you into an interactive chat prompt. You can type `/bye` to exit. The model is now saved locally!

## Step 3: Run the Local Server
Ollama automatically runs a background server on your machine at `http://localhost:11434`.

## Step 4: Connecting the Web App to Local Gemma
In our web prototype, we will make HTTP POST requests to the local Ollama API instead of reaching out to the cloud.

Here is an example of how Decurandi will talk to the local model:

```javascript
async function askLocalGemma(prompt) {
  const response = await fetch('http://localhost:11434/api/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      model: 'gemma2:2b',
      prompt: prompt,
      system: "You are an empathetic medical intake assistant. Keep answers brief.",
      stream: false
    })
  });
  
  const data = await response.json();
  return data.response;
}
```

> [!TIP]
> **CORS Issues:** Since your web app will run on `localhost:5173` (Vite) and Ollama on `localhost:11434`, you may encounter CORS errors. To fix this, you need to set an environment variable before starting Ollama:
> `OLLAMA_ORIGINS="http://localhost:5173" ollama serve`

## Hybrid Orchestration & Automatic Fallback

Decurandi is built with a **Hybrid Orchestrator** in `src/App.jsx`. You do not need to manually toggle between local and simulated modes.

### How it works:
1.  The app sends a "heartbeat" request to `http://localhost:11434`.
2.  **If Ollama is running**: It uses your local hardware to run the selected **Gemma 4** model (E2B or E4B) to scrub the data.
3.  **If Ollama is missing**: It seamlessly falls back to the **Simulated Edge Agent**.
4.  **Final Routing**: Once scrubbed, the clinical payload is securely routed to **MedGemma 1.5 27B** for final reasoning.

## Choosing Your Model

Decurandi allows you to choose between two specialized Gemma 4 variants:

*   **Gemma 4 E2B (2-Billion Effective Parameters)**:
    - Optimized for speed and low memory usage.
    - Ideal for older hardware or simple text extraction tasks.
*   **Gemma 4 E4B (4-Billion Effective Parameters)**:
    - Optimized for high-quality clinical reasoning.
    - Better at handling complex symptoms and multi-modal inputs.
    - Recommended for modern mobile devices with 8GB+ RAM.

In **Simulation Mode**, the app intelligently maps these choices to Google's hosted models to provide the most accurate representation of on-device performance.




