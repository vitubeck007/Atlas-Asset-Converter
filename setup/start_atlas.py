"""Entry point for the private Python runtime installed alongside Atlas."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas.server import main

if __name__ == "__main__":
    main(open_browser="--sem-navegador" not in sys.argv)
