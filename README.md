# FoundationControl
 
Automated game tracking and orchestration system for **Foundation Galactic Frontier**.
 
## Overview
FoundationControl is designed to monitor game state, capture screenshots, perform OCR, and sync data to Google Sheets/Excel. It uses an agent-orchestrator model to allow seamless transitions between different LLMs (e.g., Gemma 4 $\to$ Qwen 3.8).
 
## Core Features
- **Agent Orchestration**: Seamless handoff between models via `handoff_engine.py`, now supporting full context preservation (task description, constraints, and findings).
- **Architectural Oversight**: A formal Architect role ensures design consistency and strategic decision-making, defined in `architect_role.md` and governed by `ARCHITECT_AGENT_REVIEW.md`.
- **Automated Tracking**: Capture game window, process OCR, and manage runs.
- **Data Sync**: Local Excel master-file with periodic Google Drive/Sheets synchronization. File paths can be customized in `config.json`.
- **Deny-Logic**: Built-in protection against clicking forbidden buttons (e.g., Exit, Purchase).
 
## Project Structure
- `src/`: Core logic (window management, capture, OCR, crawler, sheets, excel).
- `tools/`: Utility scripts (OCR probes, republishing tools).
- `data/`: Local storage for runs, logs, and captured images.
- `assets/`: Visual templates for deny-logic.
 
## Requirements
- Python 3.13+
- Ollama (for local LLM execution)
- Tesseract OCR
- Google Cloud Service Account (for Sheets/Drive sync)
 
## Installation
1. Clone the repository.
2. Run the setup script: `setup.bat`. This will create a virtual environment and install all necessary dependencies.
3. Configure `config.json` (copy from `config.example.json`) and set up your `.env` file.
 
## Deployment
To deploy the system on a target machine:
1. Ensure Python 3.13+ is installed.
2. Copy the entire project folder.
3. Run `setup.bat` to prepare the environment.
4. Configure the application using `config.json` and `.env`.
5. Refer to [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) for a complete pre-flight check.
 
## Scheduling & Automation

To automate the FoundationControl pipeline using Windows Task Scheduler, use the `foundation_ctl` CLI.

### Common Commands

- **Schedule a pipeline run (frequency-based):**
  `python -m src.foundation_ctl schedule --name "Daily_Run" --type pipeline --freq-per-day 4`
  *(Runs 4 times a day, every 6 hours)*

- **Schedule a handoff task (frequency-based):**
  `python -m src.foundation_ctl schedule --name "Handoff_Task" --type handoff --freq-per-day 2 --model "ollama/qwen3.8:27b"`

- **Schedule a pipeline run on system login:**
  `python -m src.foundation_ctl schedule --name "Login_Run" --type pipeline --on-login`

### Configuration Notes

- **Virtual Environment:** The scheduler automatically uses the project's Python executable if configured.
- **Interactive Mode:** Tasks that require interaction with the game window (e.g., `run_all`) are configured with the `/it` flag in Windows Task Scheduler to ensure they run in the user's interactive session.
- **Logs:** Automated runs will generate logs in `data/logs/` as per the current configuration.
