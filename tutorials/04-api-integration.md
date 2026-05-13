# Clinical API Integration (MedGemma)

Once the data is scrubbed at the edge, Decurandi leverages the power of **Gemini 1.5 Pro** to perform complex clinical evaluation. We refer to this integration as **MedGemma**.

## The MedGemma Consult

The `mockMedGemmaConsult` function in `src/App.jsx` handles the communication with the Google Generative Language API.

### Prompt Engineering

Decurandi uses a highly specific system prompt to ensure the AI behaves as a clinical evaluation model:

```javascript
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
}`
```

### Key Parameters

- **Model**: `gemini-1.5-pro` (chosen for its large context window and superior reasoning).
- **Temperature**: `0.2` (low temperature ensures factual consistency and reduces "hallucinations").
- **Response Type**: `application/json` (enforces structured data output for easy parsing).

## Error Handling

The integration includes checks for:
- **API Key Presence**: Warns if the key is missing from `.env.local`.
- **Parsing Errors**: Safely handles malformed JSON responses.
- **Network Resilience**: Provides user feedback during long-running API calls.

---
[Next: UI/UX Design](./05-ui-ux-design.md)
