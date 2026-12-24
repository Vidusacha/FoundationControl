import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

PROJECT_DIR = str(Path(__file__).resolve().parent)
ENV_PATH = Path(PROJECT_DIR) / ".env"

FALLBACKS = {
    "OPENCODE_CLI": r"C:\Users\vinti\AppData\Roaming\rune-opencode.stable\cli\2.6.6-x64-f91d737a6ff1\opencode-cli.exe",
    "OPENCODE_LAUNCHER_MODEL": "ollama/qwen3.8:27b",
    "OPENCODE_LAUNCHER_AGENT": "build",
    "OPENCODE_LAUNCHER_TITLE": "FoundationControl Session",
    "OPENCODE_LAUNCHER_PROMPT": "",
}


def load_env(path: Path = ENV_PATH) -> dict[str, str]:
    """Minimal dependency-free .env parser: KEY=VALUE, '#' comments, optional quotes."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as e:
        print(f"Warning: Failed to read .env file at {path}: {e}")
        return values
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_config(path: Path = Path(PROJECT_DIR) / "config.json") -> dict:
    """Load configuration from JSON file."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def get_setting(key: str, cli_value: str | None, env_values: dict[str, str], config_values: dict[str, str]) -> str:
    """Precedence: CLI argument > process environment > .env > config.json > built-in fallback."""
    if cli_value is not None:
        return cli_value
    return os.environ.get(key) or env_values.get(key) or config_values.get(key) or FALLBACKS[key]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create an OpenCode session for any model/agent pair via the CLI API."
    )
    parser.add_argument("current_model", nargs="?", help="Legacy bootloader model hint (informational)")
    parser.add_argument("--model", default=None, help="Model as provider/model or provider/model#variant")
    parser.add_argument("--agent", default=None, help="OpenCode agent id")
    parser.add_argument("--prompt", default=None, help="Initial prompt sent to the new session")
    parser.add_argument("--task-desc", default=None, help="Original task description")
    parser.add_argument("--constraints", default=None, help="Task constraints")
    parser.add_argument("--findings", default=None, help="Summary of previous agent's findings")
    parser.add_argument("--title", default=None, help="Session title")
    parser.add_argument(
        "--cli",
        default=None,
        help="Absolute path to opencode CLI (or OPENCODE_CLI / .env); resolved to absolute path",
    )
    parser.add_argument("--location", default=PROJECT_DIR, help="Session working directory (absolute)")
    parser.add_argument("--session-id", default=None, help="Reuse this ses... id; retries are safe")
    parser.add_argument(
        "--queue-only",
        action="store_true",
        help="Queue the prompt without starting the agent (resume=false)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the CLI commands without executing them",
    )
    return parser


def parse_model(value: str) -> dict:
    """Convert provider/model[#variant] into the Model.Ref expected by /api/session."""
    provider, separator, model_id = value.partition("/")
    if not separator or not provider or not model_id:
        raise ValueError(f"--model must have the form provider/model, got: {value!r}")
    variant = None
    if "#" in model_id:
        model_id, variant = model_id.split("#", 1)
    ref = {"id": model_id, "providerID": provider}
    if variant:
        ref["variant"] = variant
    return ref


def resolve_cli(value: str) -> str:
    """Resolve the CLI to an absolute, existing executable path."""
    expanded = os.path.expandvars(os.path.expanduser(value))
    if not os.path.isabs(expanded):
        found = shutil.which(expanded)
        if not found:
            raise FileNotFoundError(f"OpenCode CLI not found: {value!r}")
        expanded = found
    path = Path(expanded).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"OpenCode CLI is not a file: {path}")
    return str(path)


def cli_api(cli: str, method: str, path: str, payload: dict | None, dry_run: bool) -> dict:
    args = [cli, "api", method, path]
    if payload is not None:
        args += ["-d", json.dumps(payload, ensure_ascii=True)]
    if dry_run:
        print("[DRY-RUN] " + " ".join(args))
        return {}
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"CLI {method} {path} failed (exit {result.returncode}): {detail}")
    output = result.stdout.strip()
    if not output:
        return {}
    try:
        decoded = json.loads(output)
    except json.JSONDecodeError:
        return {"raw": output}
    if isinstance(decoded, dict) and decoded.get("data") is not None:
        return decoded["data"]
    return decoded if isinstance(decoded, dict) else {"raw": output}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        env_values = load_env()
        config_data = load_config()
        config_values = config_data.get("orchestration", {})
        cli = resolve_cli(get_setting("OPENCODE_CLI", args.cli, env_values, config_values))
        model_ref = parse_model(get_setting("OPENCODE_LAUNCHER_MODEL", args.model, env_values, config_values))
        agent = get_setting("OPENCODE_LAUNCHER_AGENT", args.agent, env_values, config_values)
        title = get_setting("OPENCODE_LAUNCHER_TITLE", args.title, env_values, config_values)
        prompt = get_setting("OPENCODE_LAUNCHER_PROMPT", args.prompt, env_values, config_values)
        location_str = str(Path(os.path.expandvars(os.path.expanduser(args.location))).resolve())
        location = Path(location_str)
        
        # Lock mechanism to prevent overlapping runs in the same location
        lock_file = location / ".session.lock"
        if lock_file.exists():
            # Check if the process that created the lock is still running
            try:
                with open(lock_file, "r") as f:
                    lock_pid = int(f.read().strip())
                import psutil
                if psutil.pid_exists(lock_pid):
                    print(f"Error: Another session is already running in {location} (PID: {lock_pid})")
                    return 1
            except Exception:
                pass # If lock is corrupted, we might want to overwrite it
            
            # If we get here, either the process died or lock is corrupt. 
            # We will overwrite it below.

        # Create lock
        with open(lock_file, "w") as f:
            import psutil
            f.write(str(os.getpid()))

        try:
            session_id = args.session_id or f"ses_{uuid.uuid4().hex[:16]}"
            if not session_id.startswith("ses"):
                raise ValueError("--session-id must start with 'ses'")

            payload = {
                "id": session_id,
                "title": title,
                "agent": agent,
                "model": model_ref,
                "location": {"directory": location_str},
            }
            if args.current_model and not argv:
                print(f"[BOOTLOADER] source model: {args.current_model}")

            created = cli_api(cli, "post", "/api/session", payload, args.dry_run)
            session_id = created.get("id", session_id)

            prompt_sent = False
            # Build augmented prompt with context
            full_prompt = prompt
            context_parts = []
            if args.task_desc:
                context_parts.append(f"## Original Task\n{args.task_desc}")
            if args.constraints:
                context_parts.append(f"## Constraints\n{args.constraints}")
            if args.findings:
                context_parts.append(f"## Previous Findings\n{args.findings}")
            
            if context_parts:
                context_block = "\n\n".join(context_parts)
                if full_prompt:
                    full_prompt = f"{context_block}\n\n---\n\n{full_prompt}"
                else:
                    full_prompt = context_block

            if full_prompt:
                prompt_payload = {"text": full_prompt}
                if args.queue_only:
                    prompt_payload["resume"] = False
                cli_api(
                    cli,
                    "post",
                    f"/api/session/{session_id}/prompt",
                    prompt_payload,
                    args.dry_run,
                )
                prompt_sent = True

            print(
                json.dumps(
                    {
                        "status": "ok",
                        "session_id": session_id,
                        "model": model_ref,
                        "agent": agent,
                        "title": title,
                        "location": location_str,
                        "prompt_sent": prompt_sent,
                        "queue_only": args.queue_only,
                        "dry_run": args.dry_run,
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        finally:
            # Always release the lock
            if lock_file.exists():
                lock_file.unlink()

    except (ValueError, FileNotFoundError, RuntimeError, OSError) as exc:
        import psutil
        # If we fail early, we might still have a lock if we created it. 
        # But the `finally` block handles it if we are inside the `try`.
        # If it's before the `try`, it's cleaner.
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
