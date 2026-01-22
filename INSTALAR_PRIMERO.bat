@echo off
title INSTALANDO SISTEMA MINERO...
color 0B
echo ==================================================
echo    CONFIGURANDO EL ENTORNO (SOLO LA PRIMERA VEZ)
echo ==================================================

echo 1. Creando entorno virtual...
python -m venv backend\venv

echo.
echo 2. Instalando librerias necesarias...
call backend\venv\Scripts\activate
pip install -r requirements.txt

echo.
echo ==================================================
echo    INSTALACION COMPLETA!
echo    Ahora puedes usar el archivo INICIAR_SISTEMA.bat
echo ==================================================
pause