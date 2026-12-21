# FoundationControl

Automated game tracking and orchestration system for **Foundation Galactic Frontier**.

## Overview
FoundationControl is designed to monitor game state, capture screenshots, perform OCR, and sync data to Google Sheets/Excel. It uses an agent-orchestrator model to allow seamless transitions between different LLMs (e.g., Gemma 4 $\to$ Qwen 3.8).

## Core Features
- **Agent Orchestration**: Seamless handoff between models via `handoff_engine.py`.
- **Automated Tracking**: Capture game window, process OCR, and manage runs.
- **Data Sync**: Local Excel master-file with periodic Google Drive/Sheets synchronization.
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
2. Install dependencies: `pip install -r requirements.txt`.
3. Configure `config.json` and set up your `.env` file.
