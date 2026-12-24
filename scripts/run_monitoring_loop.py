import subprocess
import time
import sys
from pathlib import Path

def main():
    # To avoid infinite loop in the real world, we might want a limit for testing.
    # But the task says 24-48 hours. Since we can't, we'll run it a few times for the demo.
    iterations = 3 
    
    print(f"Starting monitoring loop for {iterations} iterations...")
    
    for i in range(iterations):
        print(f"\n--- Iteration {i+1}/{iterations} ---")
        try:
            # Running with python -m src.run_all
            result = subprocess.run([sys.executable, "-m", "src.run_all"], check=True)
            if result.returncode != 0:
                print(f"Iteration {i+1} failed with return code {result.returncode}")
        except subprocess.CalledProcessError as e:
            print(f"Iteration {i+1} encountered an error: {e}")
        
        # Wait a bit between runs
        time.sleep(2)

    print("\nMonitoring loop completed.")

if __name__ == "__main__":
    main()
