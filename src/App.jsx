import React, { useState } from 'react';
import './App.css';
import logoImg from './assets/decurandi_logo.png';

// Simulated Gemma API (Edge Simulation via Gemini 1.5 Flash)
const simulateGemmaScrub = async (transcript) => {
  const apiKey = import.meta.env.VITE_GEMINI_API_KEY;
  
  if (!apiKey) {
    console.warn("No Gemini API key found for Edge Simulation. Using static mock.");
    return new Promise(resolve => setTimeout(() => {
      resolve({
        session_id: "demo-session-123",
        clinical_payload: {
          chief_complaint: "Patient reports feeling unwell (Static Mock).",
          onset: "Not specified",
          symptoms: transcript.split(' ').filter(w => w.length > 5),
          vitals: "Unknown"
        },
        required_routing: "medGemma_1.5_differential_query"
      });
    }, 1000));
  }

  try {
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{
          parts: [{
            text: `You are the Decurandi Edge Privacy Agent (simulating a local Gemma model).
            Your task is to SCRUB all Protected Health Information (PHI) like names, phone numbers, and addresses from the transcript.
            Then, extract the clinical facts into a JSON object.
            
            Return ONLY raw JSON with this exact structure:
            {
              "session_id": "gen-unique-id",
              "clinical_payload": {
                "chief_complaint": "Summary of symptoms",
                "onset": "How long they have had it",
                "symptoms": ["list", "of", "symptoms"],
                "vitals": "Any vitals mentioned"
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

    const data = await response.json();
    const resultText = data.candidates[0].content.parts[0].text;
    return JSON.parse(resultText);
  } catch (error) {
    console.error("Edge Simulation Error:", error);
    return null;
  }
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
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{
          parts: [{
            text: `You are the MedGemma Clinical Evaluation Model.
            Analyze the following scrubbed clinical payload and return a JSON object with this exact structure:
            {
              "provider_brief": {
                "hpi": "History of Present Illness summary",
                "red_flags": ["Array of warning signs"],
                "ddx": ["Array of potential differential diagnoses"]
              },
              "patient_guide": {
                "summary": "A 6th-grade reading level summary for the patient.",
                "questions_to_ask": ["Array of 3 questions they should ask their doctor."]
              }
            }
            Do not wrap the response in markdown code blocks, just return raw JSON.
            Payload: ${JSON.stringify(payload)}`
          }]
        }],
        generationConfig: {
          temperature: 0.2,
          responseMimeType: "application/json"
        }
      })
    });

    const data = await response.json();
    const resultText = data.candidates[0].content.parts[0].text;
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
    
    // Step 1: Local Scrubbing (Privacy Guard)
    setLoadingMsg("Gemma 4 Edge (Simulated): Scrubbing PHI & extracting clinical data...");
    const anonymizedPayload = await simulateGemmaScrub(transcript);
    
    if (!anonymizedPayload) {
      alert("Privacy scrubbing failed. Please try again.");
      setStage('intake');
      return;
    }
    
    // Step 2: Cloud Evaluation
    setLoadingMsg("MedGemma 1.5 (Cloud): Generating Differential Diagnosis...");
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
      <header style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
        <img src={logoImg} alt="Decurandi Logo" style={{width: '80px', height: '80px', marginBottom: '0.5rem'}} />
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
              <p style={{fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '1.5rem'}}>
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
                <h4>MedGemma DDx (Differential Diagnosis)</h4>
                <div className="tag-list">
                  {results.provider_brief.ddx.map((item, i) => (
                    <span key={i} className="tag">{item}</span>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="report-card glass" style={{background: 'rgba(255, 255, 255, 0.9)'}}>
              <h3>Your Visit Guide</h3>
              
              <div className="report-section">
                <h4>Summary</h4>
                <p>{results.patient_guide.summary}</p>
              </div>

              <div className="report-section">
                <h4>Questions to Ask Your Doctor</h4>
                <ul style={{paddingLeft: '1.5rem', margin: 0}}>
                  {results.patient_guide.questions_to_ask.map((q, i) => (
                    <li key={i} style={{marginBottom: '0.5rem'}}>{q}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          <div style={{textAlign: 'center', marginTop: '1rem'}}>
            <button className="btn btn-outline" onClick={resetApp}>Start New Session</button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
