# Usage Guide

## Running the Project

### 1. Basic Execution (Dry Run)
To perform a simulation without making real clicks or capturing images:
```powershell
python -m src.run_all --dry-run --max-steps 5
```

### 2. Real Execution
To run the full cycle (clicks, capture, etc.):
```powershell
python -m src.run_all --real-clicks --max-steps 10
```

### 3. Agent Handoff (Orchestration)
To initiate the automated transition from the Orchestrator (Gemma) to the Software Engineer (Qwen):
```powershell
python G:/My Drive/Projects/FoundationControl/handoff_engine.py ollama/gemma4:26b
```

## Configuration

- **`config.json`**: Main configuration for window names, OCR settings, and crawler behavior.
- **`.env`**: Stores sensitive data like Google Service Account JSON and Spreadsheet IDs.

## Data Management
- **Local Runs**: All capture data is stored in `data/runs/<run_id>/`.
- **Excel Master**: The primary data file is located at `D:\temp\FoundationControl_progress.xlsx`.
- **Syncing**: Use the `sync` command (if implemented) or wait for the automatic trigger in `run_all.py`.
