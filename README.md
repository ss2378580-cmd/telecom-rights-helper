# Telecom Rights Helper (RAG chatbot)

Answers Indian telecom consumer questions from TRAI documents, with sources.

## Run
1. Get a free API key: https://aistudio.google.com/apikey (Gemini) or https://console.groq.com/keys (Groq).
2. Put it in `.streamlit/secrets.toml`. Never share or upload that file.
3. Double-click `run.bat`.

## Fresh set-up on another laptop (Python 3.12)
    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python ingest.py

## Deploy (Streamlit Community Cloud)
Main file `app.py`, Python 3.12. Add `GROQ_API_KEY = "..."` in the app's Secrets box, never in the code.
The search index is built on first start, which takes a few minutes.

## Test
    .venv\Scripts\python evaluate.py
    .venv\Scripts\python evaluate.py --answers
