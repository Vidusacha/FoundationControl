import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.auditor import Auditor

@pytest.fixture
def mock_config():
    return {
        "capture": {
            "out_dir": "data/runs"
        },
        "logging": {
            "dir": "data/logs"
        },
        "scheduling": {
            "enable_health_checks": True
        }
    }

@pytest.fixture
def auditor(mock_config):
    with patch("src.monitor.Monitor.analyze_run", return_value="Success"), \
         patch("src.monitor.Monitor._get_run_files", return_value={}), \
         patch("src.scheduler_manager.SchedulerManager.list_tasks", return_value=["task1", "task2"]), \
         patch("src.auditor.Auditor._get_dir_size", return_value=10.5), \
         patch("src.auditor.Auditor._get_free_space", return_value=50.0):
        from src.auditor import Auditor
        return Auditor(mock_config)

def test_auditor_get_system_health(auditor):
    # We need to mock the runs directory to have some runs
    with patch("src.auditor.resolve_path") as mock_resolve:
        mock_resolve.return_value = Path("tests/fake_runs")
        Path("tests/fake_runs").mkdir(exist_ok=True)
        (Path("tests/fake_runs") / "run1").mkdir(exist_ok=True)
    
        # Mock the scheduler's list_tasks method on the instance
        with patch.object(auditor.scheduler, 'list_tasks', return_value=["task1", "task2"]):
            health = auditor.get_system_health()
    
            assert "monitor" in health
            assert "scheduler" in health
            assert "disk_usage" in health
            assert health["scheduler"]["active_tasks_count"] == 2
        
        # Cleanup fake runs
        import shutil
        shutil.rmtree("tests/fake_runs")

def test_auditor_generate_markdown_report(auditor):
    data = {
        "monitor": {
            "total_runs": 5,
            "runs": {"Success": 4, "OCR_FAILED": 1}
        },
        "cleanup": {
            "log_files_count": 10,
            "log_dir_size_mb": 5.5
        },
        "scheduler": {
            "active_tasks_count": 1,
            "tasks": ["MyTask"]
        },
        "disk_usage": {
            "root_free_gb": 100.0
        }
    }
    report = auditor.generate_markdown_report(data)
    assert "# System Health Report" in report
    assert "Total runs analyzed: 5" in report
    assert "Success: 4" in report
    assert "Log files: 10" in report
    assert "MyTask" in report
    assert "Free space: 100.0 GB" in report

def test_auditor_run_audit(auditor, tmp_path):
    output_file = tmp_path / "test_report.md"
    
    with patch.object(Auditor, 'get_system_health') as mock_health, \
         patch.object(Auditor, 'generate_markdown_report') as mock_gen:
        
        mock_health.return_value = {"test": "data"}
        mock_gen.return_value = "# Test Report"
        
        auditor.run_audit(output_file)
        
        assert output_file.exists()
        assert output_file.read_text() == "# Test Report"
