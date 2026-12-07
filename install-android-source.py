#!/usr/bin/env python3
"""构建当前检出的源码并安装到安卓设备。 | Build the checked-out source and install it on Android."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "dm" / "tools"))
from android_installer import main

if __name__ == "__main__":
    sys.exit(main("source", ROOT))
