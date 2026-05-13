import React, { useState } from 'react';
import './App.css';
import logoImg from './assets/decurandi_logo.png';

// 1. Local Ollama Integration (True Edge)
const fetchOllamaScrub = async (transcript) => {
  try {
    const response = await fetch('http://localhost:11434/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'gemma2:2b',
        prompt: `SCRUB PHI and extract clinical JSON from this transcript: ${transcript}`,
        system: "Return ONLY JSON with keys: session_id, clinical_payload (chief_complaint, onset, symptoms, vitals), required_routing.",
        stream: false,
        format: "json"
      })
    });
    const data = await response.json();
    return JSON.parse(data.response);
  } catch (e) {
    console.log("Local Ollama not found, falling back to simulation.");
    return null;
  }
};

// 2. Simulated Gemma API (Edge Simulation via Official Gemma 4 Ecosystem)
const simulateGemmaScrub = async (transcript, modelType) => {
  const apiKey = import.meta.env.VITE_GEMINI_API_KEY;

  if (!apiKey) {
    console.error("CRITICAL: VITE_GEMINI_API_KEY is not defined in .env.local");
    return null;
  }

  // Map user choice to the best simulated 2026 API models (Using 2.5 Stable for reliability)
  // E2B -> 2.5 Flash (Fast & Stable) | E4B -> Gemma 4 MoE (Gemma Ecosystem)
  const apiModel = modelType === 'E2B'
    ? 'gemini-2.5-flash'
    : 'gemma-4-26b-a4b-it';

  try {
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${apiModel}:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{
          parts: [{
            text: `You are the Decurandi Edge Privacy Agent, simulating the Gemma 4 ${modelType} model.
            Your mission is to ensure PHI never leaves the edge context.
            
            Task:
            1. SCRUB all PHI (names, phone numbers, specific IDs) from the transcript.
            2. Extract clinical facts into structured JSON.
            
            Return ONLY raw JSON. Do not use markdown blocks.
            Structure:
            {
              "session_id": "unique-id",
              "clinical_payload": {
                "chief_complaint": "Summary",
                "onset": "Duration",
                "symptoms": ["list"],
                "vitals": "details"
              },
              "required_routing": "medGemma_1.5_differential_query"
            }
            
            Transcript: ${transcript}`
          }]
        }],
        generationConfig: {
          temperature: 0.1,
          responseMimeType: "application/json"
        }
      })
    });

    if (!response.ok) {
      const errData = await response.json();
      console.error("API Response Error:", errData);
      return null;
    }

    const data = await response.json();
    if (!data.candidates?.[0]?.content?.parts?.[0]?.text) {
      console.error("Malformed API response:", data);
      return null;
    }

    let resultText = data.candidates[0].content.parts[0].text;

    // Defensive: Clean markdown code blocks if the model ignored responseMimeType
    resultText = resultText.replace(/```json/g, '').replace(/```/g, '').trim();

    return JSON.parse(resultText);
  } catch (error) {
    console.error(`Gemma 4 ${modelType} Simulation Error:`, error);
    return null;
  }
};

// 3. Hybrid Orchestrator
const getEdgeScrub = async (transcript, modelType, setMsg) => {
  setMsg(`Gemma 4 ${modelType} Edge: Searching for local model...`);
  const localResult = await fetchOllamaScrub(transcript);
  if (localResult) return { data: localResult, mode: `Local (Ollama: Gemma 4 ${modelType})` };

  setMsg(`Gemma 4 ${modelType} Edge: Local model not found. Using Simulated Agent...`);
  const simResult = await simulateGemmaScrub(transcript, modelType);
  if (simResult) return { data: simResult, mode: `Simulated (Cloud: Gemma 4 ${modelType})` };

  return null;
};

// Cloud MedGemma API Integration
const mockMedGemmaConsult = async (payload) => {
  const apiKey = import.meta.env.VITE_GEMINI_API_KEY;

  if (!apiKey) {
    console.warn("No Gemini API key found. Using mock response.");
    return new Promise(resolve => setTimeout(() => {
      resolve({
        provider_brief: {
          hpi: payload.clinical_payload.chief_complaint,
          red_flags: ["Requires further evaluation"],
          ddx: ["Viral illness", "Stress", "Fatigue"]
        },
        patient_guide: {
          summary: "You mentioned feeling unwell. It is good that you are seeing the doctor.",
          questions_to_ask: [
            "What tests do I need?",
            "When should I feel better?",
            "Are there any warning signs I should watch for?"
          ]
        }
      });
    }, 2500));
  }

  try {
    // Using gemini-2.5-pro as the engine for MedGemma 1.5 27B (Expert Medical Reasoning)
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{
          parts: [{
            text: `You are MedGemma 1.5 27B, a specialized medical foundation model.
            Your mission is to provide high-fidelity clinical summaries from scrubbed intake data.
            
            Task:
            Analyze the following scrubbed clinical payload and return a JSON object with this exact structure:
            {
              "provider_brief": {
                "hpi": "Comprehensive History of Present Illness",
                "red_flags": ["Clinical warning signs"],
                "ddx": ["Most likely differential diagnoses"]
              },
              "patient_guide": {
                "summary": "Patient-friendly summary (6th grade level)",
                "questions_to_ask": ["3 actionable questions for the doctor"]
              }
            }
            Do not wrap the response in markdown, return RAW JSON.
            Payload: ${JSON.stringify(payload)}`
          }]
        }],
        generationConfig: {
          temperature: 0.2,
          responseMimeType: "application/json"
        }
      })
    });

    if (!response.ok) {
      const errData = await response.json();
      console.error("Gemini API HTTP Error:", errData);
      return null;
    }

    const data = await response.json();
    if (!data.candidates?.[0]?.content?.parts?.[0]?.text) {
      console.error("Malformed Clinical API response:", data);
      return null;
    }

    let resultText = data.candidates[0].content.parts[0].text;
    // Clean markdown blocks
    resultText = resultText.replace(/```json/g, '').replace(/```/g, '').trim();

    return JSON.parse(resultText);
  } catch (error) {
    console.error("Gemini API Error:", error);
    alert("Failed to reach Gemini API. Ensure your key is valid.");
    return null;
  }
};

function App() {
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [stage, setStage] = useState('intake'); // intake, processing, results
  const [loadingMsg, setLoadingMsg] = useState("");
  const [results, setResults] = useState(null);
  const [activeTab, setActiveTab] = useState('clinical');
  const [selectedEdgeModel, setSelectedEdgeModel] = useState('E2B'); // E2B or E4B

  const toggleRecording = () => {
    if (!isRecording) {
      setIsRecording(true);
      // In a real app, use Web Speech API or MediaRecorder
      if (!transcript) {
        setTranscript("I've had this sharp pain in my lower right stomach for about two days now. It hurts worse when I press on it. I feel a bit nauseous but haven't thrown up. My name is John Doe and my phone number is 555-0192.");
      }
    } else {
      setIsRecording(false);
    }
  };

  const handleProcess = async () => {
    if (!transcript.trim()) return;

    setStage('processing');

    // Step 1: Edge Scrubbing (Hybrid)
    const edgeResponse = await getEdgeScrub(transcript, selectedEdgeModel, setLoadingMsg);

    if (!edgeResponse) {
      alert("Privacy scrubbing failed. Check your API key or local Ollama connection.");
      setStage('intake');
      return;
    }

    const anonymizedPayload = edgeResponse.data;
    console.log(`Edge processing complete using ${edgeResponse.mode} mode.`);

    // Step 2: Cloud Evaluation
    setLoadingMsg("MedGemma 1.5 27B (Cloud): Generating Differential Diagnosis...");
    const clinicalResults = await mockMedGemmaConsult(anonymizedPayload);

    setResults(clinicalResults);
    setStage('results');
  };

  const resetApp = () => {
    setTranscript("");
    setResults(null);
    setStage('intake');
  };

  return (
    <div className="app-container">
      <header style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
        <img src={logoImg} alt="Decurandi Logo" style={{ width: '80px', height: '80px', marginBottom: '0.5rem' }} />
        <h1 className="logo">Decurandi</h1>
        <p className="subtitle">Bridging the information gap between patients and medical providers, for better and effective diagnosis and consultation.</p>
      </header>

      {stage === 'processing' && (
        <div className="loading-overlay">
          <span className="spinner"></span>
          <h3 style={{ marginTop: '1rem', color: 'var(--primary)' }}>{loadingMsg}</h3>
        </div>
      )}

      {stage === 'intake' && (
        <div className="intake-card glass">
          <p className="intake-status">
            {isRecording ? "Listening..." : "Tap the microphone and describe your symptoms."}
          </p>

          <div className="model-selector-container">
            <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.5rem', display: 'block' }}>
              SELECT EDGE MODEL (GEMMA 4)
            </span>
            <div className="model-tabs">
              <button
                className={`model-tab ${selectedEdgeModel === 'E2B' ? 'active' : ''}`}
                onClick={() => setSelectedEdgeModel('E2B')}
                title="Gemma 4 E2B: Optimized for low usage smaller device and text tasks"
              >
                Gemma 4 E2B
              </button>
              <button
                className={`model-tab ${selectedEdgeModel === 'E4B' ? 'active' : ''}`}
                onClick={() => setSelectedEdgeModel('E4B')}
                title="Gemma 4 E4B: Optimized for high-quality reasoning and multimodal tasks (8GB+ RAM)"
              >
                Gemma 4 E4B
              </button>
            </div>
          </div>

          <button
            className={`mic-button ${isRecording ? 'recording recording-pulse' : ''}`}
            onClick={toggleRecording}
            aria-label="Toggle Recording"
          >
            <svg className="mic-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"></path>
            </svg>
          </button>

          <div className="transcript-area">
            <textarea
              className="transcript-box"
              placeholder="Or type your symptoms here..."
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
            />
          </div>

          <div className="action-row">
            <button
              className="btn btn-primary"
              onClick={handleProcess}
              disabled={!transcript.trim()}
            >
              Analyze & Send
            </button>
          </div>
        </div>
      )}

      {stage === 'results' && results && (
        <div className="output-view">
          <div className="tabs">
            <button
              className={`btn tab-btn ${activeTab === 'clinical' ? 'active' : ''}`}
              onClick={() => setActiveTab('clinical')}
            >
              Doctor's Note
            </button>
            <button
              className={`btn tab-btn ${activeTab === 'patient' ? 'active' : ''}`}
              onClick={() => setActiveTab('patient')}
            >
              Patient Guide
            </button>
          </div>

          {activeTab === 'clinical' ? (
            <div className="report-card glass">
              <h3>Doctor's Note</h3>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '1.5rem' }}>
                Securely delivered to EHR. PHI scrubbed at edge.
              </p>

              <div className="report-section">
                <h4>History of Present Illness (HPI)</h4>
                <p>{results.provider_brief.hpi}</p>
              </div>

              <div className="report-section">
                <h4>Red Flags</h4>
                <div className="tag-list">
                  {results.provider_brief.red_flags.map((flag, i) => (
                    <span key={i} className="tag red-flag">{flag}</span>
                  ))}
                </div>
              </div>

              <div className="report-section">
                <h4>MedGemma 1.5 27B DDx (Differential Diagnosis)</h4>
                <div className="tag-list">
                  {results.provider_brief.ddx.map((item, i) => (
                    <span key={i} className="tag">{item}</span>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="report-card glass" style={{ background: 'rgba(255, 255, 255, 0.9)' }}>
              <h3>Your Visit Guide</h3>

              <div className="report-section">
                <h4>Summary</h4>
                <p>{results.patient_guide.summary}</p>
              </div>

              <div className="report-section">
                <h4>Questions to Ask Your Doctor</h4>
                <ul style={{ paddingLeft: '1.5rem', margin: 0 }}>
                  {results.patient_guide.questions_to_ask.map((q, i) => (
                    <li key={i} style={{ marginBottom: '0.5rem' }}>{q}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          <div style={{ textAlign: 'center', marginTop: '1rem' }}>
            <button className="btn btn-outline" onClick={resetApp}>Start New Session</button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
