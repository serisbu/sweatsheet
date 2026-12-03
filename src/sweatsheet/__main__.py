"""Lets `python -m sweatsheet` work, and gives PyInstaller a script to start from."""

import sys

from sweatsheet.cli import main

if __name__ == "__main__":
    sys.exit(main())
