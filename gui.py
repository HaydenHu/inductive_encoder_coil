"""wxPython settings window for the inductive encoder coil generator."""

from __future__ import annotations

import locale
import math
import os
import traceback

import wx

HERE = os.path.dirname(os.path.abspath(__file__))


def is_zh() -> bool:
    try:
        lang = locale.getdefaultlocale()[0]
        return lang is not None and lang.startswith("zh")
    except Exception:
        return False


UI_T = {
    "win_title": "电感编码器线圈参数设置" if is_zh() else "Inductive Encoder Coil Settings",
    "mid_r": "中心半径 (mm)" if is_zh() else "Mid Radius (mm)",
    "amplitude": "波形幅度 (mm)" if is_zh() else "Amplitude (mm)",
    "pole_pairs": "极对数" if is_zh() else "Pole Pairs",
    "track_width": "走线宽度 (mm)" if is_zh() else "Track Width (mm)",
    "via_od": "过孔外径 (mm)" if is_zh() else "Via Outer (mm)",
    "via_drill": "过孔孔径 (mm)" if is_zh() else "Via Drill (mm)",
    "seg_smooth": "单段平滑点数" if is_zh() else "Smooth Segments",
    "use_bezier": "使用贝塞尔曲线" if is_zh() else "Use Bezier Curve",
    "btn_gen": "生成线圈" if is_zh() else "Generate",
    "btn_cancel": "关闭" if is_zh() else "Close",
    "tip1": "SIN/COS 差分感应线圈" if is_zh() else "SIN/COS Differential Coil",
    "tip2": "过孔：波峰/波谷处换层" if is_zh() else "Via: Switch at Peak/Valley",
    "tip3": "同层走线互不短路交叉" if is_zh() else "No crossing in same layer",
    "err_param": "参数输入非法：请确保数值为正数且中心半径大于波形幅度。"
                 if is_zh() else
                 "Invalid parameters: values must be positive and mid radius > amplitude.",
    "msg_finish": "线圈生成完成！已自动分组" if is_zh() else "Generated! Objects grouped",
    "err_gen": "线圈生成失败" if is_zh() else "Coil generation failed",
}


def _find_icon() -> str | None:
    for candidate in ("icons/icon_light_48.png", "icon.png", "icons/icon_dark_48.png"):
        path = os.path.join(HERE, candidate)
        if os.path.isfile(path):
            return path
    return None


class CoilCanvas(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.SetBackgroundColour("#FFFFFF")
        self.periods = 8
        self.amplitude = 1.2
        self.Bind(wx.EVT_PAINT, self.OnPaint)

    def set_params(self, params: dict):
        self.periods = max(1, int(params.get("PERIODS", 8)))
        self.amplitude = float(params.get("AMPL", 1.2))
        self.Refresh()

    def OnPaint(self, event):
        dc = wx.PaintDC(self)
        w, h = self.GetClientSize()
        if w < 40 or h < 40:
            return
        cx, cy = w // 2, h // 2
        radius = min(w, h) // 2 - 20

        dc.SetPen(wx.Pen("#888888", 2))
        dc.DrawCircle(cx, cy, radius)

        dc.SetPen(wx.Pen("#FF0000", 3))
        scale = max(10, radius - 18)
        amp_px = min(16, max(3, scale * self.amplitude / 10.0))
        pre_x, pre_y = cx + scale, cy
        for i in range(1, 361):
            ang = math.radians(i)
            r = scale + amp_px * math.sin(ang * self.periods + math.pi / 2)
            x1 = cx + r * math.cos(ang)
            y1 = cy + r * math.sin(ang)
            dc.DrawLine(int(pre_x), int(pre_y), int(x1), int(y1))
            pre_x, pre_y = x1, y1

        dc.SetTextForeground("#222222")
        font = wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
        dc.SetFont(font)
        dc.DrawText(UI_T["tip1"], cx - 65, 12)
        dc.DrawText(UI_T["tip2"], cx - 80, max(12, h - 26))


class CoilSettingsDialog(wx.Frame):
    """Non-modal settings frame so the PCB editor stays usable."""

    def __init__(self, parent, generate_callback):
        super().__init__(
            parent,
            title=UI_T["win_title"],
            style=wx.CAPTION | wx.CLOSE_BOX | wx.DEFAULT_DIALOG_STYLE
            | wx.RESIZE_BORDER | wx.STAY_ON_TOP,
        )
        self.generate_callback = generate_callback
        self.SetSizeHints(500, 400)
        self.SetSize(520, 420)

        icon_path = _find_icon()
        if icon_path:
            try:
                self.SetIcon(wx.Icon(icon_path, wx.BITMAP_TYPE_PNG))
            except Exception:
                pass

        main_panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        split_sizer = wx.BoxSizer(wx.HORIZONTAL)

        left_panel = wx.Panel(main_panel)
        grid = wx.FlexGridSizer(8, 2, 10, 10)
        grid.AddGrowableCol(1, 1)

        self.defaults = {
            "R_MID": 10.0,
            "AMPL": 1.2,
            "PERIODS": 8,
            "TRACK_W": 0.2,
            "VIA_SIZE": 0.6,
            "VIA_DRILL": 0.3,
            "SEG_POINTS": 48,
            "USE_BEZIER": False,
        }

        self.ctrl = {}
        items = [
            (UI_T["mid_r"], "R_MID"),
            (UI_T["amplitude"], "AMPL"),
            (UI_T["pole_pairs"], "PERIODS"),
            (UI_T["track_width"], "TRACK_W"),
            (UI_T["via_od"], "VIA_SIZE"),
            (UI_T["via_drill"], "VIA_DRILL"),
            (UI_T["seg_smooth"], "SEG_POINTS"),
        ]

        for label, key in items:
            grid.Add(wx.StaticText(left_panel, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            tc = wx.TextCtrl(left_panel, value=str(self.defaults[key]))
            self.ctrl[key] = tc
            grid.Add(tc, 1, wx.EXPAND)

        grid.Add(wx.StaticText(left_panel, label=UI_T["use_bezier"]), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        cb = wx.CheckBox(left_panel)
        cb.SetValue(self.defaults["USE_BEZIER"])
        self.ctrl["USE_BEZIER"] = cb
        grid.Add(cb, 0, wx.ALIGN_CENTER_VERTICAL)

        left_panel.SetSizer(grid)
        self.canvas = CoilCanvas(main_panel)

        split_sizer.Add(left_panel, 2, wx.ALL | wx.EXPAND, 10)
        split_sizer.Add(self.canvas, 3, wx.ALL | wx.EXPAND, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_generate = wx.Button(main_panel, label=UI_T["btn_gen"])
        btn_close = wx.Button(main_panel, label=UI_T["btn_cancel"])
        btn_sizer.Add(btn_generate, 0, wx.RIGHT, 10)
        btn_sizer.Add(btn_close)

        btn_generate.Bind(wx.EVT_BUTTON, self.OnGenerate)
        btn_close.Bind(wx.EVT_BUTTON, self.OnClose)

        main_sizer.Add(split_sizer, 1, wx.EXPAND)
        main_sizer.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 15)
        main_panel.SetSizer(main_sizer)
        self.Layout()

    def GetParams(self):
        try:
            p = {
                "R_MID": float(self.ctrl["R_MID"].GetValue()),
                "AMPL": float(self.ctrl["AMPL"].GetValue()),
                "PERIODS": int(self.ctrl["PERIODS"].GetValue()),
                "TRACK_W": float(self.ctrl["TRACK_W"].GetValue()),
                "VIA_SIZE": float(self.ctrl["VIA_SIZE"].GetValue()),
                "VIA_DRILL": float(self.ctrl["VIA_DRILL"].GetValue()),
                "SEG_POINTS": int(self.ctrl["SEG_POINTS"].GetValue()),
                "USE_BEZIER": self.ctrl["USE_BEZIER"].GetValue(),
            }
        except (ValueError, TypeError):
            return None
        if (min(p["R_MID"], p["AMPL"], p["TRACK_W"], p["VIA_SIZE"],
                p["VIA_DRILL"]) <= 0
                or p["R_MID"] <= p["AMPL"]
                or p["PERIODS"] < 1
                or p["SEG_POINTS"] < 1
                or p["VIA_DRILL"] >= p["VIA_SIZE"]):
            return None
        return p

    def OnGenerate(self, evt):
        params = self.GetParams()
        if params is None:
            wx.MessageBox(UI_T["err_param"], UI_T["win_title"], wx.ICON_WARNING)
            return
        self.canvas.set_params(params)
        try:
            self.generate_callback(params)
        except Exception:
            err = UI_T["err_gen"] + ":\n\n" + traceback.format_exc()
            wx.MessageBox(err, UI_T["win_title"], wx.ICON_ERROR)

    def OnClose(self, evt):
        self.Close()
