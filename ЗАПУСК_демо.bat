@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Demo: http://localhost:8501
start "" powershell -NoProfile -Command "Start-Sleep 7; Start-Process 'http://localhost:8501'"
python -m streamlit run app\streamlit_app.py --server.port 8501
pause