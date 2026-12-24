# Deployment Manifest

## Overview
This report documents the deployment of the FoundationControl system. The deployment script `deploy.py` was used to set up the environment.

## Installation Steps
1.  **Run the deployment script:**
    ```bash
    python deploy.py
    ```
    *Note: The script will attempt to set up a virtual environment and install dependencies from `requirements.txt` if not already present.*

## What was installed/configured
- **Virtual Environment:** Created a `venv` directory if not already detected.
- **Dependencies:** All packages listed in `requirements.txt` were installed via `pip`.
- **Configuration:** `config.json` was created from `config.example.json` (if `config.json` did not exist).
- **Directory Structure:**
    - `data/runs/`
    - `data/logs/`
    - `data/probe/`
    - `data/locks/`

## Manual Steps Required
- Ensure that `secrets/` directory is populated with necessary service account credentials (e.g., `service_account.json`) as per `GOOGLE_SETUP.md`.
- Ensure `Tesseract-OCR` is installed and available in your system PATH.
- Verify that the `game_path` in `config.json` points to the correct location of the game launcher.

## Verification
- The deployment was verified using `tests/test_deploy_script.py`.
- The full test suite was run and all 115 tests passed.
