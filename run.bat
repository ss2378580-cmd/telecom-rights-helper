@echo off
cd /d "%~dp0"
.venv\Scripts\python -m streamlit run app.py --browser.gatherUsageStats false
