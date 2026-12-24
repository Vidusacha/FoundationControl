import unittest
from unittest.mock import MagicMock
from src.scanner import ScannerEngine

class TestScannerThrottle(unittest.TestCase):
    def test_set_throttle(self):
        scanner = ScannerEngine()
        scanner.set_throttle(2.5)
        self.assertEqual(scanner._throttle_factor, 2.5)

if __name__ == "__main__":
    unittest.main()
