@echo off
title SISTEMA MINERO RDM - INICIANDO...
color 0A

echo ==========================================
echo      ARRANCANDO MOTORES (DOCKER) ...
echo ==========================================
docker-compose up -d

echo.
echo ==========================================
echo      ENCENDIENDO CEREBRO (BACKEND) ...
echo ==========================================
start "BACKEND API" cmd /k "cd backend && venv\Scripts\activate && uvicorn app.main:app --reload"

echo.
echo ==========================================
echo      ABRIENDO INTERFAZ (FRONTEND) ...
echo ==========================================
timeout /t 5
start "FRONTEND WEB" cmd /k "backend\venv\Scripts\activate && streamlit run prototipo/dashboard.py"

echo.
echo ==========================================
echo    ¡LISTO! EL SISTEMA ESTA FUNCIONANDO
echo ==========================================
echo Puedes minimizar esta ventana (NO LA CIERRES).
pause