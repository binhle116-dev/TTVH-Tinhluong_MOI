@echo off
cd /d "C:\Users\TTVH-LeThanhBinh\Documents\New project"
python -m uvicorn webapp.main:app --host 0.0.0.0 --port 8501 --reload
