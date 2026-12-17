@echo off
rem Inicia Tilcayo en Windows con la configuracion de tilcayo.env. Ver INSTALAR.md, seccion Windows.
rem La tarea programada "Tilcayo" ejecuta este archivo al encender la maquina.
setlocal
cd /d "%~dp0..\.."
if not exist "tilcayo.env" (
    echo Falta tilcayo.env en %CD%: copie despliegue\tilcayo.env.ejemplo y complete la clave. >> tilcayo.log
    exit /b 1
)
rem Cada linea NOMBRE=valor pasa a ser una variable de entorno; las que empiezan con # se ignoran.
for /f "usebackq eol=# tokens=1,* delims==" %%a in ("tilcayo.env") do set "%%a=%%b"
rem El registro solo anota ruta, tamano y tiempo de cada documento: nunca el texto ni los datos leidos.
".venv\Scripts\python.exe" servicio.py >> tilcayo.log 2>&1
