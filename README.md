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

## Test
    .venv\Scripts\python evaluate.py
    .venv\Scripts\python evaluate.py --answers
