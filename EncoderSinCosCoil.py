"""Generate SIN/COS differential inductive encoder coils via the KiCad 11 IPC API.

Legacy SWIG ``pcbnew`` calls are gone in KiCad 11; all board items are built as
``kipy`` protobuf wrappers and sent to the running editor in one batch.
"""

from __future__ import annotations

import math
import uuid

from kipy import board_types as bty
from kipy.geometry import Vector2
from kipy.proto.board import board_types_pb2
from kipy.proto.common.types import base_types_pb2, enums_pb2

NM_PER_MM = 1_000_000

NET_SIN = "COIL_SIN"
NET_COS = "COIL_COS"
GROUP_SIN = "COIL_SIN"
GROUP_COS = "COIL_COS"

F_CU = bty.BoardLayer.BL_F_Cu
B_CU = bty.BoardLayer.BL_B_Cu


def _nm(mm: float) -> int:
    return int(round(mm * NM_PER_MM))


def _vec(x_mm: float, y_mm: float) -> Vector2:
    return Vector2.from_xy(_nm(x_mm), _nm(y_mm))


def _new_id() -> base_types_pb2.KIID:
    return base_types_pb2.KIID(value=str(uuid.uuid4()))


def _net(name: str) -> board_types_pb2.Net:
    proto = board_types_pb2.Net()
    proto.name = name
    return proto


def make_track(p0, p1, width_mm: float, layer: int, net_name: str) -> bty.Track:
    proto = board_types_pb2.Track()
    proto.id.CopyFrom(_new_id())
    proto.start.CopyFrom(_vec(*p0).proto)
    proto.end.CopyFrom(_vec(*p1).proto)
    proto.width.value_nm = _nm(width_mm)
    proto.layer = layer
    proto.net.CopyFrom(_net(net_name))
    return bty.Track(proto=proto)


def make_bezier(p0, c1, c2, p3, width_mm: float, layer: int, net_name: str) -> bty.BoardBezier:
    proto = board_types_pb2.BoardGraphicShape()
    proto.id.CopyFrom(_new_id())
    proto.layer = layer
    proto.net.CopyFrom(_net(net_name))
    stroke = proto.shape.attributes.stroke
    stroke.width.value_nm = _nm(width_mm)
    stroke.style = enums_pb2.SLS_SOLID
    proto.shape.attributes.fill.fill_type = base_types_pb2.GFT_UNFILLED
    proto.shape.bezier.start.CopyFrom(_vec(*p0).proto)
    proto.shape.bezier.control1.CopyFrom(_vec(*c1).proto)
    proto.shape.bezier.control2.CopyFrom(_vec(*c2).proto)
    proto.shape.bezier.end.CopyFrom(_vec(*p3).proto)
    return bty.BoardBezier(proto=proto)


def make_via(pos, size_mm: float, drill_mm: float, net_name: str) -> bty.Via:
    via = bty.Via()
    via.proto.id.CopyFrom(_new_id())
    via.position = _vec(*pos)
    via.type = bty.ViaType.VT_THROUGH
    via.net = bty.Net(name=net_name)

    padstack = via.padstack
    padstack.type = bty.PST_NORMAL
    padstack.layers = [F_CU, B_CU]
    padstack.drill.start_layer = F_CU
    padstack.drill.end_layer = B_CU
    padstack.drill.shape = bty.DrillShape.DS_CIRCLE
    padstack.drill.diameter = Vector2.from_xy(_nm(drill_mm), _nm(drill_mm))

    if len(padstack.copper_layers) == 0:
        padstack.copper_layers.append(bty.PadStackLayer())
    layer = padstack.copper_layers[0]
    layer.layer = F_CU
    layer.shape = bty.PadStackShape.PSS_CIRCLE
    layer.size = Vector2.from_xy(_nm(size_mm), _nm(size_mm))
    return via


def _make_group(name: str, item_ids) -> bty.Group:
    proto = board_types_pb2.Group()
    proto.id.CopyFrom(_new_id())
    proto.name = name
    for item_id in item_ids:
        proto.items.add().CopyFrom(item_id)
    return bty.Group(proto=proto)


def build_coil_items(p: dict):
    """Build all tracks/bezier shapes and vias; return (items, per_net_index)."""
    r_mid = float(p["R_MID"])
    ampl = float(p["AMPL"])
    periods = max(1, int(p["PERIODS"]))
    track_w = float(p["TRACK_W"])
    via_size = float(p["VIA_SIZE"])
    via_drill = float(p["VIA_DRILL"])
    seg_points = max(1, int(p["SEG_POINTS"]))
    use_bezier = bool(p.get("USE_BEZIER", False))

    def point(t: float, phase: float):
        w = t * periods + phase
        r = r_mid + ampl * math.sin(w)
        return (r * math.cos(t), r * math.sin(t))

    def tangent(t: float, phase: float):
        w = t * periods + phase
        r = r_mid + ampl * math.sin(w)
        dr = ampl * periods * math.cos(w)
        dx = dr * math.cos(t) - r * math.sin(t)
        dy = dr * math.sin(t) + r * math.cos(t)
        norm = math.hypot(dx, dy)
        return (dx / norm, dy / norm) if norm > 0 else (1.0, 0.0)

    items = []
    net_indices = {NET_SIN: [], NET_COS: []}

    def add(item, net_name: str):
        net_indices[net_name].append(len(items))
        items.append(item)

    def draw_coil(net_name: str, phase: float, start_layer: int):
        layer = start_layer
        for s in range(2 * periods):
            st = math.pi * s / periods
            ed = math.pi * (s + 1) / periods

            if use_bezier:
                p0 = point(st, phase)
                p3 = point(ed, phase)
                t0 = tangent(st, phase)
                t1 = tangent(ed, phase)
                length = math.hypot(p3[0] - p0[0], p3[1] - p0[1])
                alpha = length / 3.0
                beta = length / 3.0
                c1 = (p0[0] + alpha * t0[0], p0[1] + alpha * t0[1])
                c2 = (p3[0] - beta * t1[0], p3[1] - beta * t1[1])
                add(make_bezier(p0, c1, c2, p3, track_w, layer, net_name), net_name)
                end = p3
            else:
                px, py = point(st, phase)
                for i in range(1, seg_points + 1):
                    t = st + (ed - st) * i / seg_points
                    x, y = point(t, phase)
                    add(make_track((px, py), (x, y), track_w, layer, net_name), net_name)
                    px, py = x, y
                end = (px, py)

            # Peak/valley via at the layer transition point
            add(make_via(end, via_size, via_drill, net_name), net_name)
            layer = B_CU if layer == F_CU else F_CU

    # Sine on F.Cu, cosine on B.Cu: same-layer traces never cross
    draw_coil(NET_SIN, math.pi / 2, F_CU)
    draw_coil(NET_COS, -math.pi / 2, B_CU)
    return items, net_indices


def generate_coils(board, p: dict) -> dict:
    """Create SIN/COS coil items and their net groups in the open PCB editor.

    ``board`` is a ``kipy.Board`` instance.  Returns a small summary dict.
    """
    items, net_indices = build_coil_items(p)
    commit = None
    try:
        commit = board.begin_commit()
    except Exception:
        commit = None

    try:
        created = board.create_items(items)
        if len(created) != len(items):
            raise RuntimeError(f"IPC 创建的图元数量不符: {len(created)} != {len(items)}")

        groups = []
        for net_name, group_name in ((NET_SIN, GROUP_SIN), (NET_COS, GROUP_COS)):
            ids = [created[i].id for i in net_indices[net_name]]
            groups.append(_make_group(group_name, ids))
        board.create_items(groups)
    except Exception:
        if commit is not None:
            try:
                board.drop_commit(commit)
            except Exception:
                pass
        raise
    else:
        if commit is not None:
            try:
                board.push_commit(commit, "Generate inductive encoder coils")
            except Exception:
                pass

    return {"items": len(items), "groups": len(groups)}
