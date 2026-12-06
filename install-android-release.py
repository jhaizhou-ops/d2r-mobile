#!/usr/bin/env python3
"""用自己的游戏文件安装官方安卓发布版。 | Install an official Android release using your own game files."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "dm" / "tools"))
from android_installer import main

if __name__ == "__main__":
    sys.exit(main("release", ROOT))
