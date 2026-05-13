# Getting Started with Decurandi

Follow these steps to set up the Decurandi development environment and run the application locally.

## Prerequisites

- **Node.js**: Version 18 or higher.
- **npm**: Version 9 or higher.
- **Gemini API Key**: You will need an API key from [Google AI Studio](https://aistudio.google.com/).

## Installation

1.  **Clone the repository** (if you haven't already):
    ```bash
    git clone <repository-url>
    cd decurandi
    ```

2.  **Install dependencies**:
    ```bash
    npm install
    ```

## Environment Configuration

Decurandi requires a Gemini API key for clinical evaluation.

1.  Copy the example environment file:
    ```bash
    cp .env.local.example .env.local
    ```
2.  Open `.env.local` and add your API key:
    ```env
    VITE_GEMINI_API_KEY=your_api_key_here
    ```

## Running the App

Start the development server with Hot Module Replacement (HMR):

```bash
npm run dev
```

The application will be available at `http://localhost:5173`.

## Project Structure

- `src/App.jsx`: Main application logic and state management.
- `src/index.css`: Global styles, design tokens, and glassmorphism utilities.
- `src/assets/`: Static assets like logos and icons.
- `tutorials/`: Documentation and project guides.

---
[Next: Privacy Architecture](./03-privacy-architecture.md)
