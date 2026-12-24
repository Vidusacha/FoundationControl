"""Cleanup utility for old data and artifacts."""
import shutil
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

def cleanup_temp_files(directory: Path, days: int) -> int:
    """Deletes files in directory older than N days."""
    if not directory.exists():
        return 0
    
    cutoff = datetime.now() - timedelta(days=days)
    deleted_count = 0
    
    for item in directory.iterdir():
        try:
            mtime = datetime.fromtimestamp(item.stat().st_mtime)
            if mtime < cutoff:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
                deleted_count += 1
        except Exception as e:
            logger.error("Failed to prune %s: %s", item, e)
            
    return deleted_count

def prune_by_age(directory: Path, days: int) -> int:
    """Deletes files/dirs in directory older than N days."""
    if not directory.exists():
        return 0
    
    cutoff = datetime.now() - timedelta(days=days)
    deleted_count = 0
    
    # Sort by modification time to ensure we handle older ones first if we had a count limit
    # but here we just do age.
    
    for item in directory.iterdir():
        try:
            mtime = datetime.fromtimestamp(item.stat().st_mtime)
            if mtime < cutoff:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
                deleted_count += 1
        except Exception as e:
            logger.error("Failed to prune %s: %s", item, e)
            
    return deleted_count

def prune_by_count(directory: Path, max_count: int) -> int:
    """Keeps only the most recent N items in the directory."""
    if not directory.exists():
        return 0
    
    items = sorted(
        [i for i in directory.iterdir()],
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    if len(items) <= max_count:
        return 0
    
    to_delete = items[max_count:]
    deleted_count = 0
    
    for item in to_delete:
        try:
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
            deleted_count += 1
        except Exception as e:
            logger.error("Failed to prune %s: %s", item, e)
            
    return deleted_count

def prune_logs(directory: Path, days: int) -> int:
    """Deletes log files in directory older than N days."""
    if not directory.exists():
        return 0
    
    cutoff = datetime.now() - timedelta(days=days)
    deleted_count = 0
    
    for item in directory.glob("*.log*"):
        try:
            mtime = datetime.fromtimestamp(item.stat().st_mtime)
            if mtime < cutoff:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
                deleted_count += 1
        except Exception as e:
            logger.error("Failed to prune log %s: %s", item, e)
            
    return deleted_count

def run_cleanup(config: dict[str, Any], target_type: str = 'all') -> int:
    """Runs configured cleanup tasks."""
    from .config import resolve_path
    hardening_cfg = config.get("hardening", {})
    cleanup_cfg = hardening_cfg.get("cleanup", {})
    
    days = cleanup_cfg.get("retention_days", 7)
    max_runs = cleanup_cfg.get("max_runs_count", 50)
    max_notifs = cleanup_cfg.get("max_notifications_count", 100)
    
    total_deleted = 0
    
    # 1. Cleanup runs
    if target_type in ('all', 'runs'):
        runs_root = resolve_path(config.get("capture", {}).get("out_dir", "data/runs"))
        
        # For runs, we first check for active runs to avoid deleting current work
        active_run_ids = set()
        if runs_root.exists():
            for rd in runs_root.iterdir():
                if rd.is_dir():
                    manifest_path = rd / "manifest.json"
                    if manifest_path.exists():
                        try:
                            import json
                            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                            if manifest.get("status") == "running":
                                active_run_ids.add(rd.name)
                        except Exception:
                            pass
        
        # Prune by age first, but skip active runs
        if runs_root.exists():
            for rd in runs_root.iterdir():
                if rd.is_dir() and rd.name not in active_run_ids:
                    try:
                        mtime = datetime.fromtimestamp(rd.stat().st_mtime)
                        cutoff = datetime.now() - timedelta(days=days)
                        if mtime < cutoff:
                            shutil.rmtree(rd)
                            total_deleted += 1
                    except Exception as e:
                        logger.error("Failed to prune run dir %s: %s", rd, e)
        
        # Then prune by count (excluding active runs)
        if runs_root.exists():
            remaining_dirs = sorted(
                [d for d in runs_root.iterdir() if d.is_dir() and d.name not in active_run_ids],
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )
            if len(remaining_dirs) > max_runs:
                for rd in remaining_dirs[max_runs:]:
                    try:
                        shutil.rmtree(rd)
                        total_deleted += 1
                    except Exception as e:
                        logger.error("Failed to prune run dir %s (count): %s", rd, e)
    
    # 2. Cleanup Excel thumbs
    if target_type in ('all', 'excel'):
        excel_cfg = config.get("excel", {})
        images_cfg = excel_cfg.get("images", {})
        thumb_dir = resolve_path(images_cfg.get("thumb_dir", "D:/temp/FoundationControlScreens"))
        total_deleted += prune_by_age(thumb_dir, days)
    
    # 3. Cleanup notifications
    if target_type in ('all', 'notifications'):
        notif_cfg = config.get("notifications", {})
        if notif_cfg.get("enabled", True):
            notif_dir = resolve_path(notif_cfg.get("dir", "data/notifications"))
            total_deleted += prune_by_age(notif_dir, days)
            total_deleted += prune_by_count(notif_dir, max_notifs)
    
    # 4. Cleanup logs
    if target_type in ('all', 'logs'):
        log_cfg = config.get("logging", {})
        log_dir = resolve_path(log_cfg.get("dir", "data/logs"))
        total_deleted += prune_logs(log_dir, days)

    # 5. Cleanup system temp files
    if target_type in ('all', 'tmp'):
        temp_dir = resolve_path(config.get("cleanup", {}).get("temp_dir", "temp"))
        total_deleted += cleanup_temp_files(temp_dir, days)
    
    return total_deleted
