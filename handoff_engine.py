import subprocess
import os
import sys
import json
import uuid

# Configuration
TARGET_MODEL_ID = "qwen3.8:27b"
TARGET_MODEL_PROVIDER = "ollama"
TARGET_AGENT = "build"
OPENCODE_CLI = r"C:\Users\vinti\AppData\Roaming\rune-opencode.stable\cli\2.6.6-x64-f91d737a6ff1\opencode-cli.exe"

def trigger_handoff():
    print(f"[HANDOFF] Target: {TARGET_MODEL_ID} ({TARGET_MODEL_PROVIDER}). Initiating API-based transfer...")
    
    new_session_id = f"ses_{uuid.uuid4().hex[:16]}"
    
    # Build the payload for POST /api/session
    payload = {
        "id": new_session_id,
        "model": {
            "id": TARGET_MODEL_ID,
            "providerID": TARGET_MODEL_PROVIDER
        },
        "agent": TARGET_AGENT,
        "title": "SWE Handoff Session"
    }
    
    # Use the CLI API command
    cmd = [
        OPENCODE_CLI,
        "api",
        "POST",
        "/api/session",
        "-d",
        json.dumps(payload)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"[HANDOFF] Session {new_session_id} created successfully.")
        print(f"Output: {result.stdout}")
        
        # Now we need to 'run' the script in this new session to continue the chain
        # We use 'opencode run' but we point it to the session we just created
        # However, 'opencode run' with --session might be better
        
        run_cmd = [
            OPENCODE_CLI,
            "run",
            "--session", new_session_id,
            "--file", sys.argv[0],
            "--prompt", "System: Handoff complete. Execute your task."
        ]
        
        print(f"[HANDOFF] Launching script in new session: {new_session_id}")
        subprocess.Popen(run_cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
        sys.exit(0)

    except subprocess.CalledProcessError as e:
        print(f"[HANDOFF ERROR] API call failed: {e.stderr}")
        sys.exit(1)
    except Exception as e:
        print(f"[HANDOFF ERROR] {e}")
        sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print("[ERROR] No current model ID provided.")
        sys.exit(1)
        
    current_model_full = sys.argv[1]
    print(f"[BOOTLOADER] Current model: {current_model_full}")

    # Normalize for comparison
    current_model_id = current_model_full.split('/')[-1]
    target_model_id = TARGET_MODEL_ID # qwen3.8:27b

    if current_model_id != target_model_id:
        trigger_handoff()
    else:
        print(f"[BOOTLOADER] STATUS: ACTIVE. Model {current_model_id} is running.")
        print(f"[BOOTLOADER] Agent {TARGET_AGENT} is operational.")
        print("-" * 30)
        print("SWE TASK: Verify environment and list files.")
        print("-" * 30)
        subprocess.run(["dir", "G:\\My Drive\\Projects\\FoundationControl"], shell=True)

if __name__ == "__main__":
    main()
