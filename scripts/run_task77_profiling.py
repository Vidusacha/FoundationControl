import time
import os
import sys
from pathlib import Path

# Add repo root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.scanner import ScannerEngine
from src.walker import Walker
from src.profiler import PerformanceProfiler
from src.config import load_config
from src.graph_manager import GraphManager
from src.interaction import NullInteractionEngine
from unittest.mock import MagicMock, patch

def run_profile():
    config = load_config()
    output_dir = Path("data/profiling_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    profiler = PerformanceProfiler(output_dir, interval=1.0)
    profiler.start()
    
    print("Starting profiling run...")
    
    try:
        # Mocking setup
        graph = GraphManager(":memory:")
        # Add some fake nodes to the graph so Walker has something to do
        # This is a bit complex, let's just use a minimal setup
        
        scanner = ScannerEngine(config=config, graph=graph)
        interaction = NullInteractionEngine()
        walker = Walker(graph, scanner=scanner, interaction=interaction)
        
        # Simulate a loop for a short time (e.g., 30 seconds instead of 1 hour)
        start_time = time.time()
        duration = 30 
        
        print(f"Running simulation for {duration} seconds...")
        
        count = 0
        # We patch capture_window to avoid real OS calls and invalid handles
        with patch("src.scanner.capture_window") as mock_capture:
            # Setup mock return value for capture_window
            # It should return a path to a dummy image
            dummy_image = output_dir / "dummy.png"
            if not dummy_image.exists():
                from PIL import Image
                Image.new('RGB', (800, 600), color='red').save(dummy_image)
            
            mock_capture.return_value = str(dummy_image)

            while time.time() - start_time < duration:
                # Simulate a scan
                # We need a WindowInfo mock
                from src.scanner import WindowInfo
                mock_window = MagicMock(spec=WindowInfo)
                mock_window.hwnd = 12345
                mock_window.title = "Test Window"
                mock_window.rect = (0, 0, 800, 600)
                
                # We might need to mock capture_window and recognize to avoid real IO/OCR
                # But let's see if it works with mocks first.
                # For now, let's just do a very basic loop.
                
                # Actually, let's just mock the heavy parts
                # (In a real scenario, we'd want to see the real impact, but here we are in a dev env)
                
                # For the sake of this task, let's assume we want to see the impact of 
                # ScannerEngine and Walker.
                
                # To avoid too much noise, let's just call them.
                # But since I don't have a real window, I'll mock scan_screen.
                
                scanner.scan_screen(mock_window, dry_run=True)
                
                # Simulate walker action
                # walker.get_next_action(...)
                
                count += 1
                time.sleep(0.5)
            
        print(f"Simulation finished. Performed {count} iterations.")
        
    except Exception as e:
        print(f"Error during profiling: {e}")
        import traceback
        traceback.print_exc()
    finally:
        profiler.stop()
        print(f"Profiler stopped. Summary:\n{profiler.summary()}")
        print(f"Metrics saved to: {profiler.get_report_path()}")

if __name__ == "__main__":
    run_profile()
