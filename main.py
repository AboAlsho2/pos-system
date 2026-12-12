"""Entry point.

Run from source:   python main.py
Build an EXE:      pyinstaller --noconfirm --onefile --windowed --name POS main.py
"""
from pos.main import main

if __name__ == "__main__":
    main()
