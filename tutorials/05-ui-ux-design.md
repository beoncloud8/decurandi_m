# UI/UX Design: Glassmorphism & State Flow

Decurandi is designed to feel premium, calm, and professional. The user interface uses **Glassmorphism**—a design trend characterized by translucent, frosted-glass effects.

## Design Tokens (`src/index.css`)

We use a curated palette of indigo and emerald to evoke trust and health:

- **Primary (Indigo)**: `#4F46E5` (Action elements)
- **Accent (Emerald)**: `#10B981` (Positive indicators/tags)
- **Danger (Red)**: `#EF4444` (Recording state/Red flags)
- **Background**: A soft linear gradient from mint-green to indigo-white.

## Component Architecture

### The Glass Card
The `.glass` utility class provides the core aesthetic:
```css
.glass {
  background: var(--surface);
  backdrop-filter: blur(16px);
  border: 1px solid var(--surface-border);
  box-shadow: var(--shadow-sm);
}
```

### Interaction Feedback
- **Pulse Animation**: The microphone button pulses while recording to provide visual feedback.
- **Loading Overlay**: A full-screen frosted overlay with a custom spinner keeps the user informed during the multi-stage AI process.

## The Three-Stage Flow

The app state (`stage`) controls the user journey:

1.  **Intake**: Focuses on the input (Mic/Textarea).
2.  **Processing**: Visualizes the "thinking" process, explicitly naming the Edge and Cloud layers to build user trust.
3.  **Results**: Uses a tabbed interface to separate clinical data for doctors from guidance for patients.

---
[Back to Overview](./01-overview.md)
