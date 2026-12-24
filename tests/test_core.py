import sys
import os
import unittest
import numpy as np
import cv2
import sqlite3
import tempfile

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from graph_manager import GraphManager
from fingerprint import VisualFingerprint

class TestFoundationControlCore(unittest.TestCase):
    def setUp(self):
        # Create a temporary database file
        # Using NamedTemporaryFile(delete=False) to have a path we can control
        self.tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db_path = self.tmp_file.name
        self.tmp_file.close() # Close it so GraphManager can open it
        self.graph_manager = GraphManager(self.db_path)
        self.fingerprinter = VisualFingerprint()

    def tearDown(self):
        # Ensure no connections are open
        # In GraphManager, we use 'with sqlite3.connect' which should close,
        # but let's be sure by checking if we can access it.
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except PermissionError:
            # If it's still locked, we'll just ignore it for the test runner 
            # but it's a sign of a leak.
            pass

    def test_fingerprint_uniqueness(self):
        img1 = np.zeros((100, 100, 3), dtype=np.uint8)
        img2 = np.zeros((100, 100, 3), dtype=np.uint8)
        img2[0, 0, 0] = 255
        
        text1 = "Hello World"
        text2 = "hello world"
        text3 = "Hello World!"
        
        fp1 = self.fingerprinter.generate_fingerprint(text1, img1)
        fp2 = self.fingerprinter.generate_fingerprint(text2, img2)
        fp_norm_match = self.fingerprinter.generate_fingerprint(text1, img1)
        fp_norm_match_2 = self.fingerprinter.generate_fingerprint(text2, img1)
        
        self.assertNotEqual(fp1, fp2)
        self.assertEqual(fp_norm_match, fp_norm_match_2)
        
        fp3 = self.fingerprinter.generate_fingerprint(text3, img1)
        self.assertNotEqual(fp1, fp3)

    def test_db_crud_and_transitions(self):
        fp = "test_fingerprint"
        text = "Screen Text"
        screen_id = self.graph_manager.add_screen(fp, text, 'full', 'Test Screen')
        
        # Test get_screen by ID
        screen = self.graph_manager.get_screen(screen_id)
        self.assertIsNotNone(screen)
        self.assertEqual(screen['fingerprint'], fp)

        # Test get_screen by Fingerprint (NEW)
        screen_by_fp = self.graph_manager.get_screen_by_fingerprint(fp)
        self.assertIsNotNone(screen_by_fp)
        self.assertEqual(screen_by_fp['id'], screen_id)
        
        elem_id = self.graph_manager.add_element(screen_id, "Button", "[10,10,50,20]", "button")
        elements = self.graph_manager.get_elements_for_screen(screen_id)
        self.assertEqual(len(elements), 1)
        
        screen2_id = self.graph_manager.add_screen("fp2", "Screen 2")
        trans_id = self.graph_manager.add_transition(screen_id, screen2_id, elem_id, "click")
        
        transitions = self.graph_manager.get_transitions(from_screen_id=screen_id)
        self.assertEqual(len(transitions), 1)
        self.assertEqual(transitions[0]['to_screen_id'], screen2_id)


if __name__ == '__main__':
    unittest.main()
