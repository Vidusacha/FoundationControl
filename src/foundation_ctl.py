import argparse
import sys
import json
from pathlib import Path
from src.scheduler_manager import SchedulerManager
from src.monitor import Monitor
from src.config import load_config, PROJECT_ROOT
from src.utils.environment import validate_environment

def main():
    config = load_config()
    validate_environment(config)
    parser = argparse.ArgumentParser(description="FoundationControl CLI for automation.")
    subparsers = parser.add_subparsers(dest="command", help="Subcommands")

    # Schedule subcommand
    schedule_parser = subparsers.add_parser("schedule", help="Schedule a task")
    schedule_parser.add_argument("--name", required=True, help="Task name")
    schedule_parser.add_argument("--type", choices=["handoff", "pipeline"], default="handoff", help="Type of task to schedule")
    schedule_parser.add_argument("--freq-per-day", type=int, help="Frequency in times per day (1, 2, or 4)")
    schedule_parser.add_argument("--freq-hours", type=int, help="Frequency in hours (for HOURLY schedule)")
    schedule_parser.add_argument("--on-login", action="store_true", help="Run task on system login")
    schedule_parser.add_argument("--start", default=config.get("scheduling", {}).get("start_time", "09:00"), help="Start time (HH:MM)")
    
    # Engine specific args
    schedule_parser.add_argument("--engine-path", default=str(PROJECT_ROOT / "handoff_engine.py"), help="Path to handoff_engine.py")
    schedule_parser.add_argument("--model", help="Model for the engine")
    schedule_parser.add_argument("--agent", help="Agent for the engine")
    schedule_parser.add_argument("--prompt", help="Prompt for the engine")
    schedule_parser.add_argument("--location", help="Working directory for the engine")
    schedule_parser.add_argument("--engine-args", help="Additional JSON string of arguments for the engine")
    
    # Delete subcommand
    delete_parser = subparsers.add_parser("delete", help="Delete a task")
    delete_parser.add_argument("--name", required=True, help="Task name")
    
    # List subcommand
    subparsers.add_parser("list", help="List all tasks")

    # Health subcommand
    subparsers.add_parser("health", help="Run a system health check")

    # Audit subcommand
    audit_parser = subparsers.add_parser("audit", help="Run a system audit")
    audit_parser.add_argument("--output", default="data/reports/health_report.md", help="Output report path")

    # Run Now subcommand
    run_now_parser = subparsers.add_parser("run-now", help="Run a task immediately")
    run_now_parser.add_argument("--name", required=True, help="Task name")
    
    args = parser.parse_args()
    manager = SchedulerManager(config)

    if args.command == "schedule":
        manager.ensure_health_check_task()
        # Prepare kwargs for create_handoff_task
        kwargs = {}
        if args.model: kwargs["model"] = args.model
        if args.agent: kwargs["agent"] = args.agent
        if args.prompt: kwargs["prompt"] = args.prompt
        if args.location: kwargs["location"] = args.location
        
        if args.engine_args:
            try:
                extra_args = json.loads(args.engine_args)
                if isinstance(extra_args, dict):
                    kwargs.update(extra_args)
            except json.JSONDecodeError:
                print("Error: --engine-args must be valid JSON.")
                sys.exit(1)

        # Determine scheduling parameters
        on_login = args.on_login
        frequency_per_day = args.freq_per_day
        start_time = args.start
        
        # If no explicit flags, try to use config
        if not on_login and not frequency_per_day:
            sched_config = config.get("scheduling", {})
            if sched_config.get("on_login"):
                on_login = True
            elif sched_config.get("frequency_per_day"):
                frequency_per_day = sched_config.get("frequency_per_day")
            elif sched_config.get("frequency_hours"):
                pass

        if args.type == "pipeline":
            success = manager.create_pipeline_task(
                task_name=args.name,
                frequency_per_day=frequency_per_day,
                on_login=on_login,
                start_time=start_time
            )
        else:
            # Default to handoff
            success = manager.create_handoff_task(
                task_name=args.name,
                engine_path=Path(args.engine_path),
                frequency_per_day=frequency_per_day,
                on_login=on_login,
                start_time=start_time,
                **kwargs
            )

        if success:
            print(f"Successfully scheduled task: {args.name}")
        else:
            print(f"Failed to schedule task: {args.name}")
            sys.exit(1)

    elif args.command == "delete":
        success = manager.delete_task(args.name)
        if success:
            print(f"Successfully deleted task: {args.name}")
        else:
            print(f"Failed to delete task: {args.name}")
            sys.exit(1)

    elif args.command == "list":
        tasks = manager.list_tasks()
        if tasks:
            print("Scheduled Tasks:")
            for t in tasks:
                print(f" - {t}")
        else:
            print("No scheduled tasks found.")

    elif args.command == "health":
        manager.ensure_health_check_task()
        monitor = Monitor()
        monitor.run_health_check()

    elif args.command == "audit":
        from .auditor import Auditor
        config = load_config()
        auditor = Auditor(config)
        auditor.run_audit(Path(args.output))
        print(f"Audit completed. Report: {args.output}")
    elif args.command == "run-now":
        manager.ensure_health_check_task()
        success = manager.run_now(args.name)
        if success:
            print(f"Triggered task: {args.name}")
        else:
            print(f"Failed to trigger task: {args.name}")
            sys.exit(1)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
