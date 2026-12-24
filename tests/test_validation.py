import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
from src.validation import ValidationEngine

class TestValidationEngine(unittest.TestCase):
    def setUp(self):
        self.engine = ValidationEngine()

    def test_check_process_running_true(self):
        with patch('psutil.process_iter') as mock_iter:
            mock_proc = MagicMock()
            mock_proc.info = {'name': 'python.exe'}
            mock_iter.return_value = [mock_proc]
            
            self.assertTrue(self.engine.check_process_running('python'))

    def test_check_process_running_false(self):
        with patch('psutil.process_iter') as mock_iter:
            mock_iter.return_value = []
            self.assertFalse(self.engine.check_process_running('nonexistent_process'))

    def test_check_file_exists_true(self):
        with patch('os.path.exists', return_value=True):
            self.assertTrue(self.engine.check_file_exists('dummy_file.txt'))

    def test_check_file_exists_false(self):
        with patch('os.path.exists', return_value=False):
            self.assertFalse(self.engine.check_file_exists('dummy_file.txt'))

    def test_check_directory_exists_true(self):
        with patch('os.path.isdir', return_value=True):
            self.assertTrue(self.engine.check_directory_exists('dummy_dir'))

    def test_check_directory_exists_false(self):
        with patch('os.path.isdir', return_value=False):
            self.assertFalse(self.engine.check_directory_exists('dummy_dir'))

    def test_validate_outcome_all_pass(self):
        expected_state = {
            'process_running': 'python',
            'file_exists': 'test.txt'
        }
        
        with patch.object(ValidationEngine, 'check_process_running', return_value=True), \
             patch.object(ValidationEngine, 'check_file_exists', return_value=True):
            self.assertTrue(self.engine.validate_outcome(expected_state))

    def test_validate_outcome_one_fails(self):
        expected_state = {
            'process_running': 'python',
            'file_exists': 'test.txt'
        }
        
        with patch.object(ValidationEngine, 'check_process_running', return_value=True), \
             patch.object(ValidationEngine, 'check_file_exists', return_value=False):
            self.assertFalse(self.engine.validate_outcome(expected_state))

    def test_validate_outcome_process_not_running(self):
        expected_state = {'process_not_running': 'python'}
        
        with patch.object(ValidationEngine, 'check_process_running', return_value=False):
            self.assertTrue(self.engine.validate_outcome(expected_state))

    def test_validate_outcome_process_not_running_fails(self):
        expected_state = {'process_not_running': 'python'}
        
        with patch.object(ValidationEngine, 'check_process_running', return_value=True):
            self.assertFalse(self.engine.validate_outcome(expected_state))

    def test_validate_outcome_unknown_key(self):
        expected_state = {'unknown_key': 'value'}
        self.assertTrue(self.engine.validate_outcome(expected_state))

if __name__ == '__main__':
    unittest.main()
