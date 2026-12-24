@echo off
setlocal enabledelayedexpansion

echo [INFO] Starting Setup for FoundationControl...

:: 1. Check for uv
uv --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARN] 'uv' not found. Falling back to standard venv/pip.
    set USE_UV=0
) else (
    echo [INFO] 'uv' found. Using it for faster environment setup.
    set USE_UV=1
)

:: 2. Create Virtual Environment
if not exist .venv (
    echo [INFO] Creating virtual environment...
    if "!USE_UV!"=="1" (
        uv venv
    ) else (
        python -m venv .venv
    )
) else (
    echo [INFO] Virtual environment '.venv' already exists.
)

:: 3. Install Dependencies
echo [INFO] Installing dependencies...
if "!USE_UV!"=="1" (
    .venv\Scripts\python.exe -m pip install --upgrade pip
    uv pip install -r requirements.txt
) else (
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)

if %errorlevel% neq 0 (
    echo [ERROR] Dependency installation failed.
    exit /b 1
)

:: 4. Config Setup
if not exist config.json (
    echo [INFO] Creating config.json from config.example.json...
    copy config.example.json config.json >nul
) else (
    echo [INFO] config.json already exists.
)

:: 5. Create essential directories
echo [INFO] Ensuring required directories exist...
for %%d in (data\logs data\runs data\shots secrets) do (
    if not exist %%d (
        echo [INFO] Creating directory: %%d
        mkdir %%d
    )
)

:: 6. Check for Tesseract (Warning only)
echo [INFO] Checking for Tesseract OCR...
where tesseract >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARN] Tesseract OCR not found in PATH. 
    echo [WARN] Please install it from: https://github.com/UB-Mannheim/tesseract/wiki
) else (
    echo [INFO] Tesseract OCR found.
)

echo [SUCCESS] Setup completed successfully!
echo [INFO] To run the project, use:
echo .venv\Scripts\python.exe -m src.run_all
echo.
pause
