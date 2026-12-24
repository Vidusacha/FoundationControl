import os
import shutil
import zipfile
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def create_package(output_dir="dist"):
    """Creates a deployment package (ZIP) of the project."""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logger.info(f"Created directory: {output_dir}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_name = f"foundation_control_deploy_{timestamp}.zip"
    package_path = os.path.join(output_dir, package_name)

    # Files and directories to include
    include_dirs = ["src", "tests", "docs", "config", "data", "scripts", "tools", "assets"]
    include_files = ["requirements.txt", "deploy.py", "setup.bat", "README.md", "design.md", "AUTONOMOUS_WORKER_PROTOCOL.md", "DEPLOYMENT_CHECKLIST.md"]
    
    # Files to exclude
    exclude_patterns = [
        ".venv",
        ".git",
        "__pycache__",
        ".pytest_cache",
        ".env",
        "config.json",
        "tasks",
        "logs",
        "dist",
        ".idea",
        ".vscode"
    ]

    logger.info(f"Creating package: {package_path}")

    try:
        with zipfile.ZipFile(package_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add files
            for file_name in include_files:
                if os.path.exists(file_name):
                    zipf.write(file_name)
                    logger.info(f"Added file: {file_name}")
                else:
                    logger.warning(f"File not found, skipping: {file_name}")

            # Add directories
            for directory in include_dirs:
                if os.path.exists(directory):
                    for root, dirs, files in os.walk(directory):
                        # Filter directories to exclude
                        dirs[:] = [d for d in dirs if d not in exclude_patterns and not d.startswith('.')]
                        
                        for file in files:
                            file_path = os.path.join(root, file)
                            
                            # Check if file is in exclude patterns
                            should_exclude = False
                            for pattern in exclude_patterns:
                                if pattern in file_path:
                                    should_exclude = True
                                    break
                            
                            if not should_exclude:
                                arcname = os.path.relpath(file_path, os.getcwd())
                                zipf.write(file_path, arcname)
                                logger.info(f"Added: {arcname}")
                else:
                    logger.warning(f"Directory not found, skipping: {directory}")

        logger.info(f"Successfully created package: {package_path}")
        return package_path

    except Exception as e:
        logger.error(f"Failed to create package: {e}")
        raise

if __name__ == "__main__":
    try:
        path = create_package()
        print(f"Package created at: {path}")
    except Exception as e:
        print(f"Error: {e}")
        exit(1)
