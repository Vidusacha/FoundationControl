import argparse
import sys
import os
from pathlib import Path

# Add project root to sys.path to allow importing src
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

try:
    from src.scheduler_manager import SchedulerManager
except ImportError as e:
    print(f"Error importing SchedulerManager: {e}")
    print(f"Current sys.path: {sys.path}")
    sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Setup Windows Task Scheduler for FoundationControl")
    parser.add_argument("--task-name", default="FoundationControl_RunAll", help="Name of the scheduled task")
    parser.add_argument("--mode", choices=["login", "frequency"], required=True, help="Scheduling mode: 'login' or 'frequency'")
    parser.add_argument("--frequency", type=int, choices=[1, 2, 4], help="Frequency (1, 2, or 4 runs per day) - required if mode is 'frequency'")
    parser.add_argument("--python", default=None, help="Path to the Python executable (e.g., .venv/Scripts/python.exe)")
    parser.add_argument("--start-time", default="09:00", help="Start time in HH:MM format")
    parser.add_argument("--delete", action="store_true", help="Delete the existing task with the given name")

    args = parser.parse_args()

    # Resolve python executable
    python_exe = args.python
    if not python_exe:
        # Try common locations
        venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
        if venv_python.exists():
            python_exe = str(venv_python)
        else:
            python_exe = sys.executable
    else:
        python_exe = os.path.abspath(python_exe)

    # Initialize SchedulerManager
    # We need a config dict, but SchedulerManager doesn't strictly need it for create_pipeline_task 
    # except for logging.
    config = {"scheduler": {"log_dir": "logs"}}
    # Since we are running from scripts/, we need to make sure logs dir is handled correctly
    # SchedulerManager uses resolve_path which might depend on PROJECT_ROOT.
    # Let's just pass a simple config.
    manager = SchedulerManager(config=config)

    if args.delete:
        print(f"Deleting task: {args.task_name}")
        if manager.delete_task(args.task_name):
            print("Successfully deleted.")
        else:
            print("Failed to delete or task does not exist.")
        return

    try:
        if args.mode == "login":
            print(f"Creating login task: {args.task_name}")
            success = manager.create_pipeline_task(
                task_name=args.task_name,
                on_login=True,
                python_executable=python_exe
            )
        elif args.mode == "frequency":
            if not args.frequency:
                print("Error: --frequency is required when mode is 'frequency'")
                return
            print(f"Creating frequency task: {args.task_name} ({args.frequency} times/day)")
            success = manager.create_pipeline_task(
                task_name=args.task_name,
                frequency_per_day=args.frequency,
                start_time=args.start_time,
                python_executable=python_exe
            )
        
        if success:
            print("Task created successfully.")
            print(f"Using Python: {python_exe}")
        else:
            print("Failed to create task.")

    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
