"""
AI Meeting Notes Summarizer
-----------------------------
Paste a meeting transcript (or upload one as PDF/DOCX/TXT) and get
back a structured summary: overview, key discussion points, decisions
made, and action items with owners -- powered by Llama 3 via Groq.

Long transcripts are handled with a simple map-reduce approach so the
app isn't limited to short meetings.
"""

import json
import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from text_extractor import extract_text_from_file

load_dotenv()

st.set_page_config(
    page_title="AI Meeting Notes Summarizer",
    page_icon="🗒️",
    layout="centered",
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

CHUNK_CHAR_LIMIT = 8000

FINAL_SYSTEM_PROMPT = """You are an expert executive assistant who writes clear, \
accurate meeting notes. You will be given meeting transcript content \
(possibly pre-summarized in sections). Respond with ONLY a valid JSON \
object (no markdown, no backticks, no commentary) in exactly this shape:

{
  "title": "<a short descriptive title for this meeting>",
  "summary": "<a 2-4 sentence overview of what the meeting was about>",
  "key_points": ["<key discussion point 1>", "<key discussion point 2>", "..."],
  "decisions": ["<decision made 1>", "..."],
  "action_items": [
    {"task": "<what needs to be done>", "owner": "<who is responsible, or 'Unassigned' if unclear>", "due": "<deadline if mentioned, else 'Not specified'>"}
  ],
  "next_steps": ["<next step 1>", "..."]
}

Only include information that is actually present or reasonably implied \
in the transcript. If a section has nothing relevant (e.g. no clear \
decisions were made), return an empty list for it rather than inventing \
content.
"""

MAP_SYSTEM_PROMPT = """Summarize the following section of a longer meeting \
transcript in a detailed paragraph. Preserve any decisions made, action \
items mentioned (with owners and deadlines if stated), and key discussion \
points. Do not add any preamble."""


def chunk_text(text: str, limit: int = CHUNK_CHAR_LIMIT) -> list[str]:
    if len(text) <= limit:
        return [text]

    paragraphs = text.split("\n\n")
    chunks = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= limit:
            current += ("\n\n" if current else "") + para
        else:
            if current:
                chunks.append(current)
            while len(para) > limit:
                chunks.append(para[:limit])
                para = para[limit:]
            current = para

    if current:
        chunks.append(current)

    return chunks


def call_llm(client: Groq, system_prompt: str, user_content: str, json_mode: bool = False) -> str:
    kwargs = {}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        temperature=0.3,
        max_tokens=1500,
        **kwargs,
    )
    return response.choices[0].message.content.strip()


def generate_notes(transcript: str) -> dict:
    client = Groq(api_key=GROQ_API_KEY)
    chunks = chunk_text(transcript)

    if len(chunks) == 1:
        source_content = chunks[0]
    else:
        progress = st.progress(0, text="Reading through the transcript...")
        section_summaries = []
        for i, chunk in enumerate(chunks):
            section_summaries.append(call_llm(client, MAP_SYSTEM_PROMPT, chunk))
            progress.progress((i + 1) / (len(chunks) + 1), text=f"Processed section {i + 1} of {len(chunks)}...")
        progress.progress(1.0, text="Writing final notes...")
        source_content = "\n\n".join(section_summaries)
        progress.empty()

    raw = call_llm(client, FINAL_SYSTEM_PROMPT, source_content, json_mode=True)

    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:].strip()

    return json.loads(raw)


def notes_to_markdown(notes: dict) -> str:
    lines = [f"# {notes.get('title', 'Meeting Notes')}", ""]
    lines.append("## Summary")
    lines.append(notes.get("summary", ""))
    lines.append("")

    if notes.get("key_points"):
        lines.append("## Key Discussion Points")
        for point in notes["key_points"]:
            lines.append(f"- {point}")
        lines.append("")

    if notes.get("decisions"):
        lines.append("## Decisions Made")
        for decision in notes["decisions"]:
            lines.append(f"- {decision}")
        lines.append("")

    if notes.get("action_items"):
        lines.append("## Action Items")
        lines.append("| Task | Owner | Due |")
        lines.append("|------|-------|-----|")
        for item in notes["action_items"]:
            lines.append(f"| {item.get('task', '')} | {item.get('owner', '')} | {item.get('due', '')} |")
        lines.append("")

    if notes.get("next_steps"):
        lines.append("## Next Steps")
        for step in notes["next_steps"]:
            lines.append(f"- {step}")
        lines.append("")

    return "\n".join(lines)


def render_notes(notes: dict) -> None:
    st.markdown(f"### {notes.get('title', 'Meeting Notes')}")
    st.markdown(notes.get("summary", ""))

    if notes.get("key_points"):
        st.markdown("#### 🔑 Key Discussion Points")
        for point in notes["key_points"]:
            st.markdown(f"- {point}")

    if notes.get("decisions"):
        st.markdown("#### ✅ Decisions Made")
        for decision in notes["decisions"]:
            st.markdown(f"- {decision}")

    if notes.get("action_items"):
        st.markdown("#### 📌 Action Items")
        st.table(notes["action_items"])

    if notes.get("next_steps"):
        st.markdown("#### ➡️ Next Steps")
        for step in notes["next_steps"]:
            st.markdown(f"- {step}")


def main():
    st.title("🗒️ AI Meeting Notes Summarizer")
    st.caption(
        "Paste a transcript or upload one, and get a structured summary "
        "with key points, decisions, and action items -- powered by "
        "Llama 3 via Groq."
    )

    if not GROQ_API_KEY:
        st.warning(
            "No GROQ_API_KEY found. Add it to a `.env` file "
            "(see `.env.example`) before generating notes."
        )

    tab_paste, tab_upload = st.tabs(["📋 Paste Transcript", "📤 Upload File"])

    transcript = ""

    with tab_paste:
        pasted = st.text_area("Paste your meeting transcript here", height=280, key="pasted_transcript")
        if pasted:
            transcript = pasted

    with tab_upload:
        uploaded_file = st.file_uploader(
            "Upload a transcript file", type=["pdf", "docx", "txt"], accept_multiple_files=False
        )
        if uploaded_file is not None:
            with st.spinner("Extracting text..."):
                extracted = extract_text_from_file(uploaded_file)
            if extracted.strip():
                transcript = extracted
                with st.expander("Show extracted text"):
                    st.text(extracted)
            else:
                st.error("Couldn't extract any text from this file.")

    if transcript:
        st.caption(f"{len(transcript):,} characters ready to summarize.")

    if st.button("Generate Notes", type="primary", use_container_width=True):
        if not GROQ_API_KEY:
            st.error("Please set GROQ_API_KEY before generating notes.")
            return
        if not transcript.strip():
            st.error("Please paste a transcript or upload a file first.")
            return

        with st.spinner("Generating meeting notes..."):
            try:
                notes = generate_notes(transcript)
            except json.JSONDecodeError:
                st.error("The model returned a response that couldn't be parsed. Please try again.")
                return
            except Exception as e:
                st.error(f"Something went wrong: {e}")
                return

        st.divider()
        render_notes(notes)

        markdown_output = notes_to_markdown(notes)
        st.download_button(
            "Download notes as Markdown",
            data=markdown_output,
            file_name="meeting_notes.md",
            mime="text/markdown",
        )


if __name__ == "__main__":
    main()
