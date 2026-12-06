#!/usr/bin/env python3
"""安装本地测试包中的 APK 及匹配源码。 | Install the APK and matching source included in this local test bundle."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "dm" / "tools"))
from android_installer import main

if __name__ == "__main__":
    sys.exit(main("bundle", ROOT))
