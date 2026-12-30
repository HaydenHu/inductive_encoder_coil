"""Guard against a broken kicad-python wheel loaded earlier in the KiCad process."""

from __future__ import annotations

import os
import sys


def ensure() -> str | None:
    vendor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kipy_vendor")
    if os.path.isdir(os.path.join(vendor, "kipy")) and vendor not in sys.path:
        sys.path.insert(0, vendor)  # local dev copy only, never shipped

    broken = False
    ct = sys.modules.get("kipy.common_types")
    if ct is not None and not hasattr(ct, "PageSettings"):
        broken = True
    pb = sys.modules.get("kipy.proto.common.types.base_types_pb2")
    if pb is not None and not hasattr(pb, "PageSettings"):
        broken = True
    if broken:
        return (
            "检测到已加载存在缺陷的 kicad-python 0.9.3（缺少 PageSettings），"
            "会导致 IPC 操作失败。请完全退出 KiCad 11 后重新启动。"
        )
    return None
