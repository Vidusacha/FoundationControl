import hashlib
import numpy as np
import cv2
from typing import List, Tuple, Optional

class VisualFingerprint:
    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalizes text for hashing: lowercase and stripped."""
        if not text:
            return ""
        return " ".join(text.lower().split())

    @staticmethod
    def hash_image_region(region: np.ndarray) -> str:
        """Generates SHA256 hash of a image region."""
        # Convert to grayscale to be less sensitive to minor color shifts if needed, 
        # but requirement says SHA256 of visual regions.
        # Let's just use the raw bytes of the region as provided.
        return hashlib.sha256(region.tobytes()).hexdigest()

    def generate_fingerprint(self, ocr_text: str, image: np.ndarray, regions: Optional[List[Tuple[int, int, int, int]]] = None) -> str:
        """
        Generates a combined hash.
        
        :param ocr_text: The OCR'd text from the screen.
        :param image: The screen image as a numpy array (OpenCV format).
        :param regions: A list of (x, y, w, h) tuples representing key visual regions.
        :return: A combined hex string.
        """
        # 1. Hash the normalized OCR text
        norm_text = self.normalize_text(ocr_text)
        text_hash = hashlib.sha256(norm_text.encode('utf-8')).hexdigest()
        
        # 2. Hash the visual regions
        region_hashes = []
        if regions:
            for (x, y, w, h) in regions:
                # Crop the region
                region = image[y:y+h, x:x+w]
                if region.size > 0:
                    region_hashes.append(self.hash_image_region(region))
        else:
            # If no regions, hash the whole image
            region_hashes.append(self.hash_image_region(image))
            
        # Sort hashes to ensure order doesn't matter if regions are passed in different orders? 
        # Actually, regions are usually spatially defined, so order might matter for identity.
        # But for "fingerprint", we want stability.
        
        # 3. Combine
        combined_input = text_hash + "".join(region_hashes)
        return hashlib.sha256(combined_input.encode('utf-8')).hexdigest()
