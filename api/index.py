import sys
import os

# Add the project root to sys.path so we can import the neurocast_dt package
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from neurocast_dt.orchestrator.service import app
