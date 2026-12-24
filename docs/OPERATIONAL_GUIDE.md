# Operational Guide - FoundationControl

This guide provides instructions for deploying, operating, and maintaining the FoundationControl system.

## 1. System Overview
FoundationControl is an automated system designed for continuous operation, featuring robust health monitoring, automated recovery, and integrated alerting.

## 2. Deployment

### Prerequisites
- **Python 3.13+**
- **Tesseract OCR** (installed and in system PATH)
- **Ollama** (running locally for LLM capabilities)
- **Google Cloud Service Account Key** (for Google Sheets/Drive integration)

### Installation Steps
1.  **Clone the repository** to the target machine.
2.  **Set up the environment**:
    - Copy `.env.example` to `.env` and fill in the required credentials.
    - Copy `config.example.json` to `config.json` and update paths.
3.  **Run the deployment script**:
    ```bash
    python deploy.py
    ```
    *This script will create necessary directories, install dependencies from `requirements.txt`, and set up the virtual environment.*

4.  **Verify Installation**:
    - Run the full test suite:
      ```bash
      C:/Users/vinti/test_venv/Scripts/python.exe -m pytest
      ```

## 3. Operation

### Starting the System
The system can be started manually:
```bash
python main.py
```
Or scheduled using Windows Task Scheduler (recommended for production).

### Monitoring
- **Logs**: System logs are stored in `data/logs/`.
- **Health Status**: The current system health can be checked in `data/health_status.txt`.
- **Alerting**: Critical errors are reported via Google Sheets and/or local log analysis.

## 4. Maintenance

### Updating the System
1.  Pull the latest changes from the repository.
2.  Run `python deploy.py` to ensure all dependencies are up to date.
3.  Run the full test suite to ensure compatibility.

### Log Rotation and Cleanup
The `src/cleanup.py` module automatically manages log rotation and cleans up temporary files. You can trigger manual cleanup if needed.

## 6. System Integrity Verification

After deployment or any major update, perform the following checks to ensure system integrity:

1. **Environment Check**: Verify that all prerequisites (Python, Tesseract, Ollama, Google Cloud credentials) are correctly installed and configured.
2. **Dependency Check**: Ensure all required Python packages are installed.
3. **Test Suite Execution**: Run the full test suite to confirm all components are working as expected:
   ```bash
   C:/Users/vinti/test_venv/Scripts/python.exe -m pytest
   ```
4. **Cold Start Verification**: Verify that the system can recover from a full power-off/reboot scenario.
5. **Log and Data Verification**: Ensure that the system is correctly creating logs and data files in the `data/` directory.
6. **Windows Display Warning**: Be aware that `OSError: screen grab failed` may occur on some Windows multi-monitor setups due to `PIL.ImageGrab` limitations. The system includes retries, but this is a known environmental factor.
- **OCR Errors**: Ensure Tesseract is installed and the path is correctly set in `config.json`.
- **API Errors**: Check your Google Cloud credentials and internet connection.
- **Focus Issues**: Ensure the machine is not being used for other tasks that might interfere with window focus.
