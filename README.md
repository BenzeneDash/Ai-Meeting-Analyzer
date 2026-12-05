# 🗒️ AI Meeting Notes Summarizer

Paste a meeting transcript — or upload one as PDF, DOCX, or TXT — and
get back structured meeting notes: a summary, key discussion points,
decisions made, and action items with owners. Powered by Llama-family
models via the [Groq](https://groq.com) API.

Handles long transcripts automatically with a map-reduce approach, so
it isn't limited to short meetings.

## Features

- 📋 Paste text directly, or 📤 upload a PDF/DOCX/TXT transcript
- 🧾 Structured output: summary, key points, decisions, action items (with owner + due date), next steps
- 📊 Action items rendered as a clean table
- 📚 Automatically chunks and processes long transcripts (map-reduce)
- ⬇️ Download the notes as a Markdown file
- ⚡ Fast inference via Groq

## Tech Stack

- **Frontend:** Streamlit
- **LLM:** Groq API (`openai/gpt-oss-20b` by default)
- **Parsing:** pypdf, docx2txt

## Setup

1. Clone the repo:
   ```bash
   git clone https://github.com/<your-username>/meeting-notes-summarizer.git
   cd meeting-notes-summarizer
   ```

2. Create and activate a virtual environment:
   ```bash
   # Windows (PowerShell)
   python -m venv venv
   venv\Scripts\activate

   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Add your Groq API key:
   ```bash
   cp .env.example .env
   ```
   Then open `.env` and paste your key. Get a free one at
   [console.groq.com/keys](https://console.groq.com/keys).

5. Run the app:
   ```bash
   streamlit run app.py
   ```

6. Open the local URL Streamlit prints (usually `http://localhost:8501`).

## How it works

1. Transcript text is either pasted directly or extracted from an
   uploaded file (`text_extractor.py`).
2. If short enough, it's sent to the LLM in a single call that
   requests a strict JSON response (summary, key points, decisions,
   action items, next steps).
3. If it's long, it's split into chunks on paragraph boundaries. Each
   chunk is summarized individually first (preserving names, decisions,
   and action items mentioned), then all chunk summaries are combined
   and passed through the same structured JSON prompt to produce the
   final notes.
4. The result is rendered in the UI and can be downloaded as Markdown.

## A note on the model

This project defaults to `openai/gpt-oss-20b`, Groq's current
recommended production model, since `llama-3.1-8b-instant` was
deprecated by Groq on June 17, 2026 with a shutdown date of
August 16, 2026. You can override the model via the `GROQ_MODEL`
environment variable in `.env`. Check
[console.groq.com/docs/deprecations](https://console.groq.com/docs/deprecations)
for the latest status of any model before relying on it long-term.

## Possible Extensions

- Speaker-aware notes if the transcript includes speaker labels
- Export directly to a calendar/task tool (e.g. create action items in Trello/Asana)
- Support audio file upload with transcription (e.g. via Whisper) before summarizing
- Swap Groq for OpenAI/Anthropic/local model via a config flag


