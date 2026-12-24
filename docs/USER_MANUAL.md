# User Manual - FoundationControl

Welcome to FoundationControl. This manual is designed to help you operate the system with minimal technical knowledge.

## 1. System Overview
FoundationControl is an automated system that monitors your screen, performs OCR (Optical Character Recognition) to read text, and manages various tasks based on what it sees. It is designed to run continuously with minimal supervision.

## 2. Getting Started

### How to Start the System
To start the system, you can:
1. **Double-click the `main.py` file** (if configured for your desktop).
2. **Run the startup script** if provided by your administrator.

Once started, you will see logs appearing in the console or in the `data/logs/` folder, indicating that the system is working.

### Checking if the System is Working
You can verify the system is running by:
- **Checking the Logs**: Open the `data/logs/` folder and look at the most recent log file.
- **Checking Health Status**: Look at the `data/health_status.txt` file. If it says "OK", the system is running normally.

## 3. Daily Operation

### What to Expect
The system will run in the background. It will capture screenshots, read text, and perform actions automatically. You do not need to interact with the system windows unless specifically prompted.

### When to Intervene
You only need to interact with the system if:
- **An Alert Occurs**: The system may send an alert via Google Sheets or local logs if it encounters a critical error.
- **Errors are Reported**: If you see error messages in the log files.

## 4. Troubleshooting (Quick Guide)

If something doesn't seem right, try these simple steps before calling technical support:

| Problem | Possible Cause | What to Do |
| :--- | :--- | :--- |
| **System isn't doing anything** | It might have stopped or crashed. | Check the `data/health_status.txt` file. If it's not "OK", restart the system. |
| **Information is being read incorrectly** | The screen might be obscured or the lighting changed. | Ensure the screen is clear and nothing is blocking the view. |
| **Error messages in logs** | Could be an internet connection issue or a missing file. | Check your internet connection and ensure the system has access to its data folders. |

**For more complex issues, please contact your system administrator.**
