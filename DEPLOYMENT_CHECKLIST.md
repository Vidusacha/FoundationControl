# Deployment Checklist - FoundationControl

Follow these steps before deploying to a production-like environment.

## 1. Environment Preparation
- [ ] Python 3.13+ installed.
- [ ] Virtual environment created via `setup.bat`.
- [ ] All dependencies installed.
- [ ] Tesseract OCR installed and in PATH.
- [ ] Ollama installed and running.

## 2. Configuration & Security
- [ ] `config.json` created from `config.example.json`.
- [ ] `.env` file created with sensitive credentials (do NOT commit to git).
- [ ] `.env` file permissions restricted (read-only for the user running the process).
- [ ] Google Cloud Service Account JSON key is present and path is correct in `config.json`.
- [ ] Log directory is writable.

## 3. System Verification
- [ ] Run `python -m tests.test_all` (or equivalent full suite) to ensure 0 failures.
- [ ] Verify that `SecretRedactorFilter` is active in logging.
- [ ] Check that `.session.lock` is properly cleaned up after a run.

## 4. Deployment Execution
- [ ] Copy project to target machine.
- [ ] Run `setup.bat`.
- [ ] Verify all paths in `config.json` are absolute and correct for the target machine.
- [ ] (Optional) Set up Windows Task Scheduler for automated runs.
