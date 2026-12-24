import argparse
import os
import shutil
import subprocess
import sys
import platform
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def is_in_venv():
    """Check if the current script is running inside a virtual environment."""
    return (
        hasattr(sys, 'real_prefix') or
        (sys.base_prefix != sys.prefix)
    )

def create_directories():
    """Create the required directory structure."""
    dirs = [
        "data/runs",
        "data/logs",
        "data/probe",
        "data/locks"
    ]
    for d in dirs:
        try:
            os.makedirs(d, exist_ok=True)
            logger.info(f"Directory ensured: {d}")
        except Exception as e:
            logger.error(f"Failed to create directory {d}: {e}")
            raise

def setup_config():
    """Copy config.example.json to config.json if config.json doesn't exist."""
    if not os.path.exists("config.json"):
        if os.path.exists("config.example.json"):
            try:
                shutil.copy("config.example.json", "config.json")
                logger.info("Created config.json from config.example.json")
            except Exception as e:
                logger.error(f"Failed to copy config.example.json: {e}")
                raise
        else:
            logger.warning("config.example.json not found. Skipping config setup.")
    else:
        logger.info("config.json already exists. Skipping.")

def install_dependencies():
    """Install dependencies from requirements.txt."""
    if os.path.exists("requirements.txt"):
        logger.info("Installing dependencies from requirements.txt...")
        try:
            # Use sys.executable to ensure we use the current python interpreter
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            logger.info("Dependencies installed successfully.")
        except subprocess.CalledProcessError as e:
            logger.error(f"Error installing dependencies: {e}")
            raise
    else:
        logger.warning("requirements.txt not found. Skipping dependency installation.")

def setup_venv():
    """
    If not in a venv, attempt to create one and run this script inside it.
    Note: This is a simplification for the task.
    """
    if not is_in_venv():
        logger.info("No virtual environment detected. Attempting to create one...")
        venv_dir = "venv"
        try:
            subprocess.check_call([sys.executable, "-m", "venv", venv_dir])
            logger.info(f"Virtual environment created in {venv_dir}")
            
            # Determine the path to the new venv's python executable
            if platform.system() == "Windows":
                new_python = os.path.join(venv_dir, "Scripts", "python.exe")
            else:
                new_python = os.path.join(venv_dir, "bin", "python")
            
            if not os.path.exists(new_python):
                logger.error(f"Could not find new python executable at {new_python}")
                sys.exit(1)
                
            logger.info(f"Re-running deploy.py using {new_python}...")
            # Re-run the current script with the new python
            subprocess.check_call([new_python, __file__] + sys.argv[1:])
            sys.exit(0) # Exit the current process
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to set up virtual environment: {e}")
            sys.exit(1)
        except Exception as e:
            logger.error(f"An error occurred during venv setup: {e}")
            sys.exit(1)
    else:
        logger.info("Running inside a virtual environment.")

def main():
    """Main deployment function."""
    parser = argparse.ArgumentParser(description="FoundationControl Deployment Script")
    parser.add_argument("--skip-venv", action="store_true", help="Skip virtual environment setup")
    parser.add_argument("--skip-deps", action="store_true", help="Skip dependency installation")
    parser.add_argument("--skip-config", action="store_true", help="Skip configuration setup")
    parser.add_argument("--skip-dirs", action="store_true", help="Skip directory creation")
    args = parser.parse_args()

    logger.info("=== FoundationControl Deployment ===")
    
    try:
        # 1. Set up venv if needed
        if not args.skip_venv:
            setup_venv()
        else:
            logger.info("Skipping venv setup as requested.")

        # 2. Create directories
        if not args.skip_dirs:
            create_directories()
        else:
            logger.info("Skipping directory creation as requested.")

        # 3. Setup config
        if not args.skip_config:
            setup_config()
        else:
            logger.info("Skipping config setup as requested.")

        # 4. Install dependencies
        if not args.skip_deps:
            install_dependencies()
        else:
            logger.info("Skipping dependency installation as requested.")
        
        logger.info("=== Deployment Completed Successfully! ===")
        
    except Exception as e:
        logger.error(f"=== Deployment Failed! ===\n{e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
