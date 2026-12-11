"""Compatibility launcher for the ARBITRAGE MARKET TERMINAL Streamlit market terminal."""
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    app_path = Path(__file__).with_name("app.py")
    command = [sys.executable, "-m", "streamlit", "run", str(app_path), "--server.address", "127.0.0.1"]
    raise SystemExit(subprocess.call(command))
