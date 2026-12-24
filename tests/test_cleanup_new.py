import unittest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import time
from src.cleanup import cleanup_temp_files

class TestCleanupNew(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_cleanup_temp_files(self):
        # Create a subdirectory for temp files
        temp_subdir = self.base_path / "temp_files"
        temp_subdir.mkdir()
        
        # Create an old file
        old_file = temp_subdir / "old.txt"
        old_file.write_text("old content")
        
        # Set its modification time to 10 days ago
        ten_days_ago = datetime.now() - timedelta(days=10)
        # Using touch with access/mtime might be tricky in pure python, 
        # but we can use os.utime
        import os
        os.utime(old_file, (ten_days_ago.timestamp(), ten_days_ago.timestamp()))
        
        # Create a new file
        new_file = temp_subdir / "new.txt"
        new_file.write_text("new content")
        
        # Run cleanup for files older than 5 days
        deleted_count = cleanup_temp_files(temp_subdir, days=5)
        
        self.assertEqual(deleted_count, 1)
        self.assertFalse(old_file.exists())
        self.assertTrue(new_file.exists())

    def test_cleanup_non_existent_dir(self):
        deleted_count = cleanup_temp_files(self.base_path / "non_existent", days=5)
        self.assertEqual(deleted_count, 0)

if __name__ == "__main__":
    unittest.main()
