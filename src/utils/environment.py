from pathlib import Path
from ..config import resolve_path

def validate_environment(config: dict) -> None:
    """
    Verifies that all necessary directories exist and creates them if not.
    Also checks for essential configuration settings.
    """
    required_dirs = [
        "data/logs",
        "data/runs",
        "data/shots",
        "secrets"
    ]
    
    for dir_path in required_dirs:
        p = resolve_path(dir_path)
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            print(f"[INFO] Created missing directory: {p}")
        elif not p.is_dir():
            print(f"[ERROR] Path exists but is not a directory: {p}")
            raise FileNotFoundError(f"Expected directory, found file: {p}")

    # Additional checks can be added here, e.g., checking for Tesseract if needed
    # or verifying that config keys exist.
    print("[INFO] Environment validation completed successfully.")

if __name__ == "__main__":
    # Simple test if run directly
    from .config import load_config
    print("Testing environment validation...")
    validate_environment(load_config())
