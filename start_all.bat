@echo off
title ProofMesh Launch Hub
echo ======================================================================
echo Launching ProofMesh (Backend + Frontend)
echo ======================================================================

echo Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "ProofMesh Backend" cmd /k "cd /d d:\A\proofmesh\backend && python -m uvicorn app.main:app --port 8000 --host 127.0.0.1 --reload"

timeout /t 3 /nobreak >nul

echo Starting React Frontend on http://127.0.0.1:5173 ...
start "ProofMesh Frontend" cmd /k "cd /d d:\A\proofmesh\frontend && npm run dev"

echo.
echo Both servers started in separate windows!
echo Open your browser at: http://127.0.0.1:5173
echo.
pause
