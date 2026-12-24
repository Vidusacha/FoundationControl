# Usage Guide

## Scheduling the Pipeline

You can schedule the full automation pipeline to run automatically using `foundation_ctl.py`.

### 1. Schedule the Full Pipeline
To run the `run_all.py` pipeline (e.g., 4 times a day):
```powershell
python -m src.foundation_ctl schedule --name "Foundation_Pipeline" --type pipeline --freq-per-day 4
```

To run the pipeline on system login:
```powershell
python -m src.foundation_ctl schedule --name "Foundation_Pipeline" --type pipeline --on-login
```

### 2. Schedule Handoff Engine
To schedule the `handoff_engine.py` (e.g., 2 times a day with specific model):
```powershell
python -m src.foundation_ctl schedule --name "Handoff_Task" --type handoff --freq-per-day 2 --model "ollama/qwen3.8:27b"
```

### 3. Manage Tasks
- **List all tasks**: `python -m src.foundation_ctl list`
- **Run a task now**: `python -m src.foundation_ctl run-now --name "TaskName"`
- **Delete a task**: `python -m src.foundation_ctl delete --name "TaskName"`

## Roles
- **Architect**: Responsible for design and oversight. Defined in `architect_role.md` and governed by `ARCHITECT_AGENT_REVIEW.md`.
- **Executor (Worker)**: Responsible for implementing tasks according to the Architect's plan.

## Safety Rules
- **Deny-Logic**: The system has built-in protection against clicking forbidden buttons (e.g., Logout, Exit, Purchase).
- **OCR Verification**: The system performs OCR before every click to prevent accidental actions.
- **Manual Override**: If a potentially dangerous action is detected, the system will log it as a "blocked target" instead of clicking.

## Data Management
- **Local Runs**: All capture data is stored in `data/runs/<run_id>/`.
- **Excel Master**: The primary data file (runs, screens, metrics) is defined in `config.json` (defaults to `data/progress.xlsx`). For image previews, a local Excel file (e.g., `D:\temp\FoundationControl_images.xlsx`) is used.
- **Syncing**: Use the `sync` command (if implemented) or wait for the automatic trigger in `run_all.py`.
