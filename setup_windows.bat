@echo off
echo Installing dependencies for Windows...

:: Check if Python is installed
python --version 2>NUL
if %ERRORLEVEL% NEQ 0 (
    echo Python not found. Please install Python 3.8 or newer.
    exit /b 1
)

:: Create a Python virtual environment
echo Creating virtual environment...
python -m venv venv
call venv\Scripts\activate

:: Install requirements
echo Installing Python dependencies...
pip install -r requirements_win.txt

:: Create database directories
echo Creating database directories...
mkdir backend\db\chromadb 2>NUL

echo Setup complete. To start the application:
echo 1. Start the backend: python backend/main.py
echo 2. Start the frontend: cd frontend && npm install && npm start