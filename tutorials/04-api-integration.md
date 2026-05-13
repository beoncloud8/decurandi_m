Once the data is scrubbed at the edge, Decurandi leverages the power of **MedGemma 1.5 27B** to perform complex clinical evaluation.

## The MedGemma Consult

The `mockMedGemmaConsult` function in `src/App.jsx` handles the communication with the Google Generative Language API.

### Prompt Engineering

Decurandi uses a highly specific system prompt to ensure the AI behaves as a clinical evaluation model:

```javascript
text: `You are MedGemma 1.5 27B, a specialized medical foundation model.
Analyze the following scrubbed clinical payload and return a JSON object...`
```

### Key Parameters

- **Engine**: `gemini-2.5-pro` (The 2026 state-of-the-art stable reasoning model).
- **Identity**: `MedGemma 1.5 27B` (Persona-based expert medical model).
- **Temperature**: `0.2` (Ensures clinical consistency).
- **Response Type**: `application/json` (Strict structure for EHR integration).

## Error Handling

The integration includes checks for:
- **API Key Presence**: Warns if the key is missing from `.env.local`.
- **Parsing Errors**: Safely handles malformed JSON responses.
- **Network Resilience**: Provides user feedback during long-running API calls.

---
[Next: UI/UX Design](./05-ui-ux-design.md)
