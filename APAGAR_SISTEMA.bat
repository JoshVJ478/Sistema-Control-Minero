@echo off
title APAGANDO SISTEMA MINERO...
color 0C

echo ==========================================
echo      DETENIENDO BASE DE DATOS...
echo ==========================================
docker-compose stop

echo.
echo ==========================================
echo      CERRANDO PROCESOS DE PYTHON...
echo ==========================================
taskkill /F /IM python.exe /T

echo.
echo ==========================================
echo      SISTEMA APAGADO CORRECTAMENTE
echo ==========================================
timeout /t 3