"""测试引导：把插件仓库加入包搜索路径。

LangBot 运行时把插件目录作为顶层路径、以 ``main`` 导入主模块；库代码仍以
``langbot_plugin_voicehubpay.lib`` 形式被测试直接引用，因此这里加入父目录。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))
