import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.scheduler_manager import SchedulerManager

class TestSchedulerManager(unittest.TestCase):
    def setUp(self):
        self.config = {"scheduler": {"log_dir": "logs"}}
        self.manager = SchedulerManager(config=self.config, log_path=Path("logs/test_scheduler.log"))

    @patch("subprocess.run")
    def test_create_task_hourly(self, mock_run):
        # Test creating an hourly task with schtasks
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_task(
            task_name="TestTask",
            command="python handoff_engine.py --agent build",
            schedule_type="HOURLY",
            frequency_hours=4
        )
        
        self.assertTrue(success)
        # Check if schtasks /create was called
        called_args = mock_run.call_args[0][0]
        self.assertIn("schtasks", called_args)
        self.assertIn("/create", called_args)
        self.assertIn("TestTask", called_args)
        self.assertIn("/sc", called_args)
        self.assertIn("HOURLY", called_args)
        self.assertIn("/mo", called_args)
        self.assertIn("4", called_args)

    @patch("subprocess.run")
    def test_create_task_daily(self, mock_run):
        # Test creating a daily task with schtasks
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_task(
            task_name="DailyTask",
            command="python handoff_engine.py",
            schedule_type="DAILY",
            start_time="10:00"
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("DAILY", called_args)
        self.assertIn("10:00", called_args)

    @patch("subprocess.run")
    def test_create_task_on_login(self, mock_run):
        # Test creating a task on login with schtasks
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_task(
            task_name="LoginTask",
            command="python handoff_engine.py",
            schedule_type="ONLOGON"
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("ONLOGON", called_args)

    @patch("subprocess.run")
    def test_create_task_interactive(self, mock_run):
        # Test creating an interactive task with schtasks
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_task(
            task_name="InteractiveTask",
            command="python handoff_engine.py --agent build",
            schedule_type="HOURLY",
            frequency_hours=4,
            interactive=True
        )
        
        self.assertTrue(success)
        # Check if schtasks /create was called with /it
        called_args = mock_run.call_args[0][0]
        self.assertIn("schtasks", called_args)
        self.assertIn("/create", called_args)
        self.assertIn("InteractiveTask", called_args)
        self.assertIn("/sc", called_args)
        self.assertIn("HOURLY", called_args)
        self.assertIn("/mo", called_args)
        self.assertIn("4", called_args)
        self.assertIn("/it", called_args)

    @patch("subprocess.run")
    def test_create_handoff_task_frequency(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        engine_path = Path("handoff_engine.py")
        
        # Test 2 times a day (every 12 hours)
        success = self.manager.create_handoff_task(
            task_name="Handoff2x",
            engine_path=engine_path,
            frequency_per_day=2,
            model="ollama/qwen3.8:27b"
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("HOURLY", called_args)
        self.assertIn("12", called_args)
        
        # Check if model argument is in the command
        tr_index = called_args.index("/tr")
        command_with_quotes = called_args[tr_index + 1]
        self.assertIn("--model ollama/qwen3.8:27b", command_with_quotes)

    @patch("subprocess.run")
    def test_create_handoff_task_on_login(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        engine_path = Path("handoff_engine.py")
        
        success = self.manager.create_handoff_task(
            task_name="LoginHandoff",
            engine_path=engine_path,
            on_login=True
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("ONLOGON", called_args)

    @patch("subprocess.run")
    def test_create_pipeline_task_frequency(self, mock_run):
        # Test creating a pipeline task with frequency
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_pipeline_task(
            task_name="PipelineTask",
            frequency_per_day=2
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("schtasks", called_args)
        self.assertIn("/create", called_args)
        self.assertIn("PipelineTask", called_args)
        self.assertIn("HOURLY", called_args)
        self.assertIn("12", called_args)

    @patch("subprocess.run")
    def test_create_pipeline_task_on_login(self, mock_run):
        # Test creating a pipeline task on login
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_pipeline_task(
            task_name="LoginPipeline",
            on_login=True
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("ONLOGON", called_args)
        
        # The command is the 6th argument (index 5) in the schtasks call
        # ['schtasks', '/create', '/tn', 'LoginPipeline', '/tr', 'COMMAND', '/sc', 'ONLOGON', '/f']
        tr_index = called_args.index("/tr")
        command_string = called_args[tr_index + 1]
        self.assertIn("-m", command_string)
        self.assertIn("src.run_all", command_string)

    @patch("subprocess.run")
    def test_create_pipeline_task_custom_python(self, mock_run):
        # Test creating a pipeline task with a custom python executable
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        custom_python = "C:/Users/vinti/test_venv/Scripts/python.exe"
    
        success = self.manager.create_pipeline_task(
            task_name="CustomPythonTask",
            frequency_per_day=2,
            python_executable=custom_python
        )
    
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        tr_index = called_args.index("/tr")
        command_string = called_args[tr_index + 1]
        self.assertIn(custom_python, command_string)
        self.assertIn("-m", command_string)
        self.assertIn("src.run_all", command_string)

    @patch("subprocess.run")
    def test_create_pipeline_task_interactive(self, mock_run):
        # Test creating a pipeline task with interactive flag
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        
        success = self.manager.create_pipeline_task(
            task_name="InteractivePipeline",
            frequency_per_day=2,
            interactive=True
        )
        
        self.assertTrue(success)
        called_args = mock_run.call_args[0][0]
        self.assertIn("/it", called_args)

    @patch("subprocess.run")
    def test_delete_task(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        self.manager.delete_task("TestTask")
        called_args = mock_run.call_args[0][0]
        self.assertIn("schtasks", called_args)
        self.assertIn("/delete", called_args)
        self.assertIn("/tn", called_args)
        self.assertIn("TestTask", called_args)
        self.assertIn("/f", called_args)

    @patch("subprocess.run")
    def test_list_tasks(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, 
            stdout='"Task1","Something"\n"Task2","SomethingElse"', 
            stderr=""
        )
        tasks = self.manager.list_tasks()
        self.assertEqual(tasks, ["Task1", "Task2"])

    @patch("subprocess.run")
    def test_run_now(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
        self.manager.run_now("TestTask")
        called_args = mock_run.call_args[0][0]
        self.assertIn("schtasks", called_args)
        self.assertIn("/run", called_args)
        self.assertIn("TestTask", called_args)

if __name__ == "__main__":
    unittest.main()
