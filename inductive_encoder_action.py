"""KiCad 11 action plugin entry point (IPC API)."""

from __future__ import annotations

import importlib
import os
import sys
import threading
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from kipy_bootstrap import ensure as _ensure_kipy11

IDENTIFIER = "com.haydenhu.inductive-encoder-coil"
PLUGIN_MODULES = ("EncoderSinCosCoil", "gui")


def _ensure_kipy_path() -> None:
    """Locate KiCad 11's bundled kipy from base_prefix and prepend to sys.path."""
    try:
        import kipy  # noqa: F401
        return
    except ImportError:
        pass
    base = getattr(sys, "base_prefix", None) or sys.prefix
    ver = "python%d.%d" % (sys.version_info.major, sys.version_info.minor)
    candidates = [
        base,
        os.path.join(base, "Lib", "site-packages"),
        os.path.join(base, "lib", ver, "site-packages"),
        os.path.join(base, "lib", ver, "dist-packages"),
        os.path.join(base, "lib", "site-packages"),
    ]
    parent = os.path.dirname(base)
    if parent and parent != base:
        candidates += [
            os.path.join(parent, "bin"),
            os.path.join(parent, "bin", "Lib", "site-packages"),
        ]
    for d in candidates:
        if d and d not in sys.path and os.path.isdir(os.path.join(d, "kipy")):
            sys.path.insert(0, d)
            return


def _kipy_available() -> bool:
    try:
        import kipy  # noqa: F401
        return True
    except ImportError:
        return False


def _reload_plugin_modules() -> None:
    """KiCad caches imports for the life of the process: reload on every open."""
    for name in PLUGIN_MODULES:
        if name not in sys.modules:
            continue
        try:
            importlib.reload(sys.modules[name])
        except Exception:
            continue


def _missing_dependencies() -> list[str]:
    checks = (
        ("wx", "wxPython"),
        ("google.protobuf", "protobuf"),
        ("pynng", "pynng"),
        ("zstandard", "zstandard"),
    )
    missing = []
    for module, package in checks:
        try:
            __import__(module)
        except ImportError:
            missing.append(package)
    return missing


def _dependency_help(missing: list[str]) -> str:
    pip = os.path.join(sys.prefix, "Scripts", "python.exe")
    if not os.path.isfile(pip):
        pip = "python"
    return (
        "缺少运行依赖：" + "、".join(missing) + "\n\n"
        "KiCad 首次启动插件时会自动安装依赖，但网络可能导致失败。\n"
        "请手动安装一次，然后重新打开插件：\n\n"
        f'  "{pip}" -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt\n\n'
        "requirements.txt 位于本插件目录。"
    )


def _show_error(msg: str, title: str = "Inductive Encoder Coil") -> None:
    print(msg, file=sys.stderr)
    try:
        import wx
        if not wx.GetApp():
            wx.App(False)
        wx.MessageBox(msg, title, wx.OK | wx.ICON_ERROR)
    except Exception:
        pass


class KiCad11Session:
    """IPC session with a lock around pynng Req0 send/recv."""

    def __init__(self, timeout_ms: int = 15000):
        from kipy import KiCad
        from kipy.proto.common.types import DocumentType

        self.kicad = KiCad(timeout_ms=timeout_ms)
        self._client = self.kicad._client
        self._lock = threading.RLock()
        raw_send = self._client.send

        def locked_send(command, response_type):
            with self._lock:
                return raw_send(command, response_type)

        self._client.send = locked_send
        self.version = str(self.kicad.get_version())
        try:
            self.plugin_settings_path = self.kicad.get_plugin_settings_path(IDENTIFIER)
        except Exception:
            self.plugin_settings_path = None
        docs = list(self.kicad.get_open_documents(DocumentType.DOCTYPE_PCB))
        if not docs:
            raise RuntimeError("当前没有打开的 PCB 编辑器 / No PCB editor is open")
        self.board_doc = docs[0]
        self.board = self.kicad.get_board()


def main() -> int:
    _ensure_kipy_path()
    if not _kipy_available():
        _show_error(
            "找不到 KiCad 自带的 kipy 模块。请确认正在运行 KiCad 11，"
            "且安装目录下 bin\\kipy 存在，然后完全退出 KiCad 重启。"
        )
        return 1

    _reload_plugin_modules()
    missing = _missing_dependencies()
    if missing:
        _show_error(_dependency_help(missing))
        return 1

    try:
        import wx
        kipy_msg = _ensure_kipy11()
        if kipy_msg:
            _show_error(kipy_msg)
            return 1

        app = wx.App(False) if not wx.GetApp() else None
        from EncoderSinCosCoil import generate_coils
        from gui import CoilSettingsDialog, UI_T

        try:
            session = KiCad11Session()
        except Exception as exc:
            _show_error(
                "无法连接 KiCad 11 IPC API。\n\n请确认：\n"
                "  1. 已打开 PCB 编辑器；\n"
                "  2. 偏好设置 → 插件 → 已勾选“启用 KiCad API”；\n"
                "  3. 只保留一个 KiCad 实例。\n\n"
                f"详细错误: {exc}"
            )
            return 1

        def on_generate(params):
            generate_coils(session.board, params)
            wx.MessageBox(UI_T["msg_finish"], UI_T["win_title"], wx.ICON_INFORMATION)

        frame = CoilSettingsDialog(None, on_generate)
        frame.Show()
        if app is not None:
            app.MainLoop()
        return 0
    except Exception:
        _show_error("插件启动失败:\n\n" + traceback.format_exc())
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
