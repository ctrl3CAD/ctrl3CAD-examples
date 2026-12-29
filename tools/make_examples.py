#!/usr/bin/env python3
"""Makes the examples again with ctrl3d-cli, the program without its window.

    tools/make_examples.py <path to ctrl3d-cli> [example ...]

It needs Pillow for the pictures; belt-conveyor also needs ffmpeg and a clone of ctrl3cad-library beside this one.

Every example is a function here: the same steps you would do in the window, one call each. An example
whose model reports an error is not written over the one that is there; the script says so and stops.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
# The motor and the profiles come from the library: a clone of ctrl3cad-library beside this one, or where CTRL3D_LIBRARY says.
LIBRARY = Path(os.environ.get("CTRL3D_LIBRARY", ROOT.parent / "ctrl3cad-library"))


class Program:
    def __init__(self, cli):
        self.process = subprocess.Popen([cli, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.count = 0
        self.ask("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "examples", "version": "1"}})

    def ask(self, method, params):
        self.count += 1
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.count, "method": method, "params": params}) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())

    def __call__(self, tool, **arguments):
        answer = self.ask("tools/call", {"name": tool, "arguments": arguments})
        result = answer.get("result", {})
        if "error" in answer or result.get("isError"):
            raise RuntimeError(f"{tool}: {json.dumps(answer)[:500]}")
        text = result["content"][0]["text"]
        try:
            return json.loads(text)
        except ValueError:
            return {"text": text}

    def sketch(self, **geometry):
        return self("add_sketch", **geometry)["id"]

    def sound(self):
        model = self("get_model")
        if model["errors"]:
            raise RuntimeError(f"the model has errors: {model['errors']}")
        return model

    def picture(self, folder):
        drawn = folder / "picture.png"
        self("render", path=str(drawn), width=1200, height=800, samples=96, floor=True)
        Image.open(drawn).convert("RGB").save(folder / "picture.jpg", quality=90)
        drawn.unlink()


def keep(answer, file):
    """An answer of the program as a file, its paths from the example's own folder."""
    text = json.dumps(answer, ensure_ascii=False, indent=1).replace(str(file.parent) + "/", "")
    file.write_text(text + "\n", encoding="utf-8")


def rectangle(x, y, w, h):
    return [[x, y, x + w, y], [x + w, y, x + w, y + h], [x + w, y + h, x, y + h], [x, y + h, x, y]]


def bearing_housing(p, to):
    p("new_document", name="Bearing housing")
    p("extrude", sketch=p.sketch(plane="Top", lines=rectangle(-80, -50, 160, 100)), depth=16)
    p("extrude", sketch=p.sketch(plane="Top", offset=16, circles=[[0, 0, 40]]), depth=34)
    p("cut", sketch=p.sketch(plane="Top", offset=50, circles=[[0, 0, 26]]), depth=20)
    p("cut", sketch=p.sketch(plane="Top", offset=50, circles=[[0, 0, 18]]), depth=60, through=True)
    p("hole", sketch=p.sketch(plane="Top", offset=16, circles=[[x, y, 5.5] for x in (-64, 64) for y in (-34, 34)]), diameter=11, through=True, kind="counterbore", head_diameter=18, head_depth=7)
    tapped = p("hole", sketch=p.sketch(plane="Top", offset=50, circles=[[33, 0, 3]]), diameter=6, depth=14, pitch=1.0)
    p("circular_pattern", features=[tapped["feature"]["id"]], axis_direction=[0, 1, 0], count=6)
    p("set_appearance", material="cast-iron")
    p("set_properties", properties={"Part number": "EX-001", "Description": "Bearing housing 6205"})
    model = p.sound()
    p("save_document", path=str(to / "bearing-housing.ctrl3d"))
    p.picture(to)
    p("new_drawing", name="Bearing housing", format="A3", model=str(to / "bearing-housing.ctrl3d"), title_block={"title": "Bearing housing 6205", "number": "EX-001"})
    drawing = p("get_drawing")
    views = drawing["sheets"][0]["views"] if "sheets" in drawing else drawing["views"]
    for view in views[:3]:
        p("auto_dimension", view=view["id"])
    p("save_document", path=str(to / "bearing-housing.ctrl3ddrw"))
    p("export_drawing", path=str(to / "bearing-housing.pdf"))
    return f"{model['massGrams'] / 1000:.2f} kg"


def pipe_flange(p, to):
    p("new_document", name="Flange")
    # Half of the section, turned about Y.
    outline = [(27.3, 0), (82.5, 0), (82.5, 18), (46, 18), (33.5, 38), (30.15, 45), (27.3, 45)]
    p("revolve", sketch=p.sketch(plane="Front", lines=[[*a, *b] for a, b in zip(outline, outline[1:] + outline[:1])]))
    hole = p("hole", sketch=p.sketch(plane="Top", offset=18, circles=[[62.5, 0, 9]]), diameter=18, through=True)
    p("circular_pattern", features=[hole["feature"]["id"]], axis_direction=[0, 1, 0], count=4)
    p("set_appearance", material="steel")
    model = p.sound()
    p("save_document", path=str(to / "flange.ctrl3d"))
    p.picture(to)
    return f"{model['massGrams'] / 1000:.2f} kg"


def sheet_metal_cover(p, to):
    p("new_document", name="Cover")
    p("base_flange", sketch=p.sketch(plane="Top", lines=rectangle(0, 0, 200, 120)), thickness=1.5, radius=2)
    for a, b in (((0, 0), (200, 0)), ((200, 0), (200, 120)), ((200, 120), (0, 120)), ((0, 120), (0, 0))):
        p("edge_flange", a=a, b=b, height=40, radius=2)
    p("cut", sketch=p.sketch(plane="Top", circles=[[x, y, 2.7] for x in (20, 180) for y in (20, 100)]), depth=5, through=True)
    p("form", sketch=p.sketch(plane="Top", lines=rectangle(70, 40, 60, 40)), depth=4, radius=1.5)
    p("set_appearance", material="steel")
    p.sound()
    p("save_document", path=str(to / "cover.ctrl3d"))
    p("export_flat_pattern", path=str(to / "cover-flat.dxf"))
    p.picture(to)


def welded_table(p, to):
    p("new_document", name="Table frame")
    tube = dict(profile="rect_tube", width=50, height=50, wall=3)
    p("structural_member", sketch=p.sketch(plane="Top", offset=775, lines=rectangle(-600, -350, 1200, 700)), corner="mitred", **tube)
    for z in (-350, 350):
        p("structural_member", sketch=p.sketch(plane="Front", offset=z, lines=[[x, 0, x, 775] for x in (-600, 600)]), **tube)
        p("structural_member", sketch=p.sketch(plane="Front", offset=z, lines=[[-600, 150, 600, 150]]), **tube)
    p("structural_member", sketch=p.sketch(plane="Right", lines=[[-350, 150, 350, 150]]), **tube)
    p("set_appearance", material="steel")
    p.sound()
    cuts = p("cut_list", stock=[6000])
    keep(cuts, to / "cut-list.json")
    p("save_document", path=str(to / "table-frame.ctrl3d"))
    p("weldment_assembly", path=str(to / "table-frame.ctrl3dasm"))
    p.picture(to)


def gear_pair(p, to):
    answer = p("gear", gear={"kind": "external", "module": 3, "teeth": 19, "helix_angle": 15, "shift": 0.2, "width": 30, "bore": 25, "shaft": "keyway", "tooth_chamfer": 0.5},
               mate={"teeth": 47, "width": 28, "bore": 40, "shaft": "keyway", "tooth_chamfer": 0.5}, torque=120, speed=1450, folder=str(to / "parts"), assembly=str(to / "gear-pair.ctrl3dasm"))
    keep(answer, to / "rating.json")
    p("open_document", path=str(to / "gear-pair.ctrl3dasm"))
    p.sound()
    p.picture(to)


def linear_axis(p, to):
    p("new_assembly", name="Linear axis")
    p("save_document", path=str(to / "linear-axis.ctrl3dasm"))
    answer = p("linear_axis", stroke=600, size=20, rails=2, carriages=2, screw=20, lead=10, load=600, speed=0.4, cycles_per_minute=6, sensors=True, folder=str(to / "parts"))
    keep(answer, to / "checks.json")
    p.sound()
    p("save_document", path=str(to / "linear-axis.ctrl3dasm"))
    p.picture(to)


def robot_cell(p, to):
    parts = to / "parts"
    parts.mkdir()
    p("new_document", name="Table")
    p("extrude", sketch=p.sketch(plane="Top", lines=rectangle(-250, -350, 500, 700)), depth=400)
    p("set_appearance", color="#8a9096")
    p("save_document", path=str(parts / "table.ctrl3d"))
    p("new_document", name="Box")
    p("extrude", sketch=p.sketch(plane="Top", lines=rectangle(-50, -50, 100, 100)), depth=80)
    p("set_appearance", color="#c98b4a")
    p("save_document", path=str(parts / "box.ctrl3d"))
    p("new_assembly", name="Robot cell")
    p("save_document", path=str(to / "robot-cell.ctrl3dasm"))
    p("place_robot", id="kuka_kr6_r900_sixx", folder=str(parts / "robot"))
    shutil.copyfile(ROOT / "tools" / "Apache-2.0.txt", parts / "robot" / "LICENSE.txt")
    (parts / "robot" / "SOURCE.txt").write_text("The robot's shapes: ros-industrial/kuka_experimental, Apache License 2.0.\nhttps://github.com/ros-industrial/kuka_experimental\n", encoding="utf-8")
    p("add_component", path=str(parts / "table.ctrl3d"), name="Table", position=[600, 0, 0])
    p("add_component", path=str(parts / "box.ctrl3d"), name="Box", position=[550, 400, 200])
    # Over the box and on it, then where it goes; the tool looks down into the surface.
    taught = {}
    for point, place in (("PICK", [550, 480, 200]), ("DROP", [550, 480, -200])):
        taught[point] = p("robot_target", robot="R1", name="Main", point=point, position=place, normal=[0, 1, 0], along=[1, 0, 0], approach=120)["axes"]
    ways = lambda point, last: [{"type": "PTP", "point": f"{point}_UP", "speed": 60}, {"type": "LIN", "point": point, "speed": 250}, last, {"type": "LIN", "point": f"{point}_UP", "speed": 250}]
    ran = p("robot_program", robot="R1", name="Main", steps=ways("PICK", {"type": "GRIP", "part": "Box"}) + ways("DROP", {"type": "RELEASE"}) + [{"type": "HOME"}])
    if ran.get("problems"):
        raise RuntimeError(f"the program has problems: {ran['problems']}")
    p("robot_program_export", name="Main", folder=str(to / "program"))
    p("robot_move", name="R1", axes=taught["PICK"]["PICK_UP"])
    cell = to / "robot-cell.ctrl3dasm"
    p("save_document", path=str(cell))
    p.picture(to)
    cell.write_text(cell.read_text(encoding="utf-8").replace(str(to) + "/", ""), encoding="utf-8")
    return f"{ran.get('duration', 0):.1f} s"


def placed(x, y, at):
    """Where a component stands whose own X and Y point along x and y."""
    z = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
    return [v for row in range(3) for v in (x[row], y[row], z[row], at[row])]


def belt_conveyor(p, to):
    """X along the belt, Y up, Z across; the drive is at the end +X, its chain on the side +Z."""
    parts, packages = to / "parts", str(to.parent / "packages")
    p("library", **{"from": str(LIBRARY), "packages": packages, "install": ["weg_w22", "item_profiles"]})
    belt_width, top, radius, thick = 300, 747, 30, 3                     # top: of the frame's beams
    axis, end, middle = top + 5 - radius, 910, (657.7, 340.0)            # rollers at +-end; the motor's shaft
    speed, teeth = 925, (17, 68)
    along, across = (1, 0, 0), (0, 0, 1)

    p("new_assembly", name="Belt conveyor")
    p("save_document", path=str(to / "belt-conveyor.ctrl3dasm"))
    profile = "item Profile 8 40x40 light"
    frame = p("profile_frame", post=profile, beam=profile, width=1700, depth=480, height=750, lowest=250, across=2, load=400, folder=str(parts), name="Frame", packages=packages)
    p("save_document", path=str(to / "belt-conveyor.ctrl3dasm"))
    nut = next(parts.glob("T-nut*.ctrl3d"))

    def part(name, color=None, **look):
        if color:
            p("set_appearance", color=color, **look)
        p.sound()
        p("save_document", path=str(parts / f"{name}.ctrl3d"))

    def outline(points):
        return [[*points[i], *points[(i + 1) % len(points)]] for i in range(len(points))]

    def block(lines, start, length, circles=(), arcs=(), plane="Front"):
        p("extrude", sketch=p.sketch(plane=plane, offset=start, lines=lines, circles=list(circles), arcs=list(arcs)), depth=length)

    def slot(x, y, half, r):
        """A slot along X."""
        return [[x - half, y + r, x + half, y + r], [x + half, y - r, x - half, y - r]], [[x + half, y, x + half, y - r, x + half, y + r], [x - half, y, x - half, y + r, x - half, y - r]]

    def standard(name, kind, size, **more):
        p("toolbox_part", kind=kind, size=size, **more)
        p("save_document", path=str(parts / f"{name}.ctrl3d"))

    # The plates of the bearings, bolted to the slots of the post and the beam; the tail's holes are slots to stretch the belt.
    fixed = [(755, 727), (800, 727), (830, 690), (830, 660)]
    for name, stretch in (("Bearing plate, drive", 0), ("Bearing plate, tail", 16)):
        p("new_document", name=name)
        lines, arcs = rectangle(740, 645, 245, 125), []
        circles = [[x, y, 4.5] for x, y in fixed] + ([] if stretch else [[end - 49.5, axis, 5.5], [end + 49.5, axis, 5.5], [end, axis, 20]])
        for x, half, r in ((end - 49.5, stretch / 2, 5.5), (end + 49.5, stretch / 2, 5.5), (end, stretch / 2, 20)) if stretch else ():
            more = slot(x, axis, half, r)
            lines, arcs = lines + more[0], arcs + more[1]
        block(lines, 0, 10, circles, arcs)
        part(name, "#9aa3ab", material="aluminium")
    # A roller: tube, two discs and the shaft; the driven one has a longer end with a keyway.
    for name, reach in (("Roller, driven", 324), ("Roller, tail", 296)):
        p("new_document", name=name)
        block([], -160, 320, [[0, 0, radius], [0, 0, radius - 5]])
        for z in (-150, 140):
            block([], z, 10, [[0, 0, radius - 5]])
        block([], -296, 296 + reach, [[0, 0, 12.5]])
        if reach > 300:
            p("cut", sketch=p.sketch(plane="Front", offset=reach, lines=rectangle(-4, 8.5, 8, 6)), depth=30)
        part(name, "#b9c0c6", material="steel")
    p("new_document", name="Conveyor belt")
    out = radius + thick
    block([[-end, axis + out, end, axis + out], [end, axis - out, -end, axis - out], [-end, axis + radius, end, axis + radius], [end, axis - radius, -end, axis - radius]], -belt_width / 2, belt_width,
          arcs=[[end, axis, end, axis - r, end, axis + r] for r in (out, radius)] + [[-end, axis, -end, axis + r, -end, axis - r] for r in (out, radius)])
    part("Conveyor belt", "#2f6b57", material="pvc")
    p("new_document", name="Slider bed 1740 x 320 x 5")
    block(rectangle(-870, top, 1740, 5), -160, 320)
    p("hole", sketch=p.sketch(plane="Top", offset=top + 5, circles=[[x, z, 4.5] for x in (-830, -270, 270, 830) for z in (-100, 100)]), diameter=9, through=True, kind="countersink", head_diameter=18.4, head_angle=90)
    part("Slider bed 1740 x 320 x 5", "#c9ced2", material="stainless")
    p("new_document", name="Side guide 1600")
    guide = outline([(-163, top), (-235, top), (-235, top + 2), (-165, top + 2), (-165, top + 55), (-163, top + 55)])
    block(guide, -800, 1600, plane="Right")
    p("hole", sketch=p.sketch(plane="Top", offset=top + 2, circles=[[x, -220, 4.5] for x in (-700, -350, 0, 350, 700)]), diameter=9, through=True)
    part("Side guide 1600", "#c9ced2", material="stainless")
    p("new_document", name="Motor plate")
    x0 = middle[0]
    block(rectangle(x0 - 110, 250, 220, 10), -240, 490)
    for z in (232, 132):
        p("hole", sketch=p.sketch(plane="Top", offset=260, circles=[[x0 + s * 62.5, -z, 4] for s in (-1, 1)]), diameter=8, pitch=1.25, through=True)
    p("hole", sketch=p.sketch(plane="Top", offset=260, circles=[[x0 + s * 100, z, 4.5] for s in (-1, 1) for z in (-220, 220)]), diameter=9, through=True)
    part("Motor plate", "#9aa3ab", material="steel")
    # The chain's guard: a shell round both sprockets, open towards the machine.
    dx, dy = end - x0, axis - middle[1]
    length = (dx * dx + dy * dy) ** 0.5
    small, large = 48.0, 122.0
    lean = (large - small) / length
    level = (1 - lean * lean) ** 0.5
    # The outer tangents of two circles, on the left and on the right of the line from the motor up.
    left = (-dy / length * level - dx / length * lean, dx / length * level - dy / length * lean)
    right = (dy / length * level - dx / length * lean, -dx / length * level - dy / length * lean)

    def hull(less):
        a, b = small - less, large - less
        at = lambda c, r, d: (c[0] + r * d[0], c[1] + r * d[1])
        la, lb, ra, rb = at(middle, a, left), at((end, axis), b, left), at(middle, a, right), at((end, axis), b, right)
        return [[*la, *lb], [*rb, *ra]], [[end, axis, *rb, *lb], [*middle, *la, *ra]]

    p("new_document", name="Chain guard")
    lines, arcs = hull(0)
    block(lines, 284, 48, arcs=arcs)
    lines, arcs = hull(2)
    p("cut", sketch=p.sketch(plane="Front", offset=330, lines=lines, arcs=arcs), depth=46)
    spacers = [(830, 565), (830, 630)]
    p("hole", sketch=p.sketch(plane="Front", offset=332, circles=[[x, y, 4.5] for x, y in spacers]), diameter=9, through=True)
    part("Chain guard", "#e8b21a", opacity=35, material="steel")
    p("new_document", name="Spacer 16 x 90, M8")
    block([], 0, 90, [[0, 0, 8]])
    for z in (90, 0):
        p("hole", sketch=p.sketch(plane="Front", offset=z, circles=[[0, 0, 4]]), diameter=8, pitch=1.25, depth=20, **({} if z else {"flip": True}))
    part("Spacer 16 x 90, M8", "#9aa3ab", material="steel")
    p("new_document", name="Box")
    block(rectangle(-100, 0, 200, 140), -110, 220)
    p("fillet", radius=3)
    part("Box", "#b08a62")

    standard("Bearing unit UCFL 205", "flange_unit_2", "205")
    standard("Hexagon screw M10 x 30", "hex_bolt", "M10", length=30)
    standard("Nut M10", "hex_nut", "M10")
    standard("Socket head screw M8 x 16", "socket_cap_screw", "M8", length=16)
    standard("Button head screw M8 x 20", "button_head_screw", "M8", length=20)
    standard("Button head screw M8 x 12", "button_head_screw", "M8", length=12)
    standard("Countersunk screw M8 x 16", "countersunk_screw", "M8", length=16)
    standard("Key 8 x 7 x 25", "parallel_key", "8 x 7", length=25)
    motor = "W22 0.37 kW 6P 80 B3"
    p("library_product", name=motor, packages=packages, model=str(parts / f"{motor}.ctrl3d"))
    for name, z, bore in (("Sprocket 06B z17", teeth[0], 19), ("Sprocket 06B z68", teeth[1], 25)):
        p("chain", sprocket={"chain": "06B", "teeth": z, "bore": bore, "shaft": "keyway", "hub": "front"}, part=str(parts / f"{name}.ctrl3d"), drawing=str(parts / f"{name}.pdf"))

    p("open_document", path=str(to / "belt-conveyor.ctrl3dasm"))
    base = p("set_joints", values=[])["components"][0]["id"]

    def add(file, name, x=along, y=(0, 1, 0), at=(0, 0, 0)):
        return p("add_component", path=str(file if hasattr(file, "parts") else parts / f"{file}.ctrl3d"), name=name, placement=placed(x, y, at))["id"]

    add("Slider bed 1740 x 320 x 5", "Slider bed")
    for x in (-830, -270, 270, 830):
        for z in (-100, 100):
            add("Countersunk screw M8 x 16", "Bed screw", at=(x, top + 5, z))
            add(nut, "T-nut, bed", across, at=(x, top, z))
    for side in (1, -1):
        turned = (side, 0, 0)
        add("Side guide 1600", "Side guide", turned)
        for x in (-700, -350, 0, 350, 700):
            add("Button head screw M8 x 12", "Guide screw", at=(x, top + 2, side * 220))
            add(nut, "T-nut, guide", at=(x, top, side * 220))
    for tail in (0, 1):
        for side in (1, -1):
            s = -1 if tail else 1
            outward = (0, 0, side)
            # Drawn for +X on +Z; turned about an axis for the other corners.
            add("Bearing plate, tail" if tail else "Bearing plate, drive", "Bearing plate", (s, 0, 0), at=(0, 0, side * (240 if side == s else 250)))
            for i, (x, y) in enumerate(fixed):
                add("Button head screw M8 x 20", "Plate screw", along, outward, (s * x, y, side * 250))
                add(nut, "T-nut, plate", along if i < 2 else (0, 1, 0), outward, (s * x, y, side * 240))
            unit = add("Bearing unit UCFL 205", "Bearing unit", (0, 1, 0), (-side, 0, 0), (s * end, axis, side * 250))
            for x in (-49.5, 49.5):
                add("Hexagon screw M10 x 30", "Bearing screw", along, outward, (s * end + x, axis, side * (250 + 13)))
                add("Nut M10", "Bearing nut", along, (0, 0, -side), (s * end + x, axis, side * 240))
    add("Motor plate", "Motor plate")
    for s in (-1, 1):
        for z in (-220, 220):
            add("Button head screw M8 x 20", "Motor plate screw", at=(x0 + s * 100, 260, z))
            add(nut, "T-nut, motor plate", at=(x0 + s * 100, 250, z))
        for z in (232, 132):
            add("Socket head screw M8 x 16", "Motor screw", at=(x0 + s * 62.5, 260 + 8, z))
    add(motor, "Motor", at=(*middle, 282))
    guard = add("Chain guard", "Chain guard")
    for x, y in spacers:
        add("Spacer 16 x 90, M8", "Spacer", at=(x, y, 240))
        add(nut, "T-nut, guard", (0, 1, 0), across, (x, y, 240))
        add("Button head screw M8 x 12", "Guard screw", along, across, (x, y, 332))
    plane = 292                                                          # the middle of the chain
    driving = add("Sprocket 06B z17", "Sprocket z17", at=(*middle, plane - 5.3196 / 2))
    driven = add("Sprocket 06B z68", "Sprocket z68", at=(end, axis, plane - 5.3196 / 2))
    head = add("Roller, driven", "Driven roller", at=(end, axis, 0))
    tail_ = add("Roller, tail", "Tail roller", at=(-end, axis, 0))
    add("Conveyor belt", "Conveyor belt")
    boxes = [add("Box", f"Box {i + 1}", at=(x, top + 5 + thick, 0)) for i, x in enumerate((-50, -400, -750))]
    answer = p("chain", components=[driving, driven], base=base, adjust=0, folder=str(parts))
    if answer["layout"]["problems"]:
        raise RuntimeError(answer["layout"]["problems"])
    # The driven roller, its key, the other roller and the boxes go with the chain. The chain laid the sprocket
    # into its links: the roller's keyway turns after it.
    state = p("set_joints", values=[])
    place = next(c["placement"] for c in state["components"] if c["id"] == driven)
    p("set_component", id=head, placement=[*place[:11], 0])
    a, b = place[0], place[4]
    key = add("Key 8 x 7 x 25", "Key", (0, 0, 1), (-b, a, 0), (end - 8.5 * b, axis + 8.5 * a, 308))
    motor_joint, chain_joint = state["joints"][0]["id"], state["joints"][1]["id"]
    surface = 3.141592653589793 * (2 * radius + thick) / 360          # mm of belt a degree of the roller, at the belt's middle
    p("motion", name="Drive", elements=[
        {"tag": "-M1", "type": "motor", "kind": "asynchronous", "component": "Motor", "params": {"n": speed, "P": 0.37, "nN": speed, "Mmax": 8.02, "nmax": 1000, "J": 0.0025}},
        {"tag": "-G1", "type": "gearbox", "kind": "chain", "from": "-M1", "params": {"i": teeth[1] / teeth[0], "eta": 0.96}},
        {"tag": "-W1", "type": "belt", "from": "-G1", "params": {"d": 2 * radius + thick, "eta": 0.95}},
        {"tag": "-R1", "type": "linear load", "from": "-W1", "params": {"m": 34, "mu": 0.35}}])
    along_joints = []
    for one, name, where in ((head, "Driven roller", (end, axis, 0)), (key, "Key", (end, axis, 0)), (tail_, "Tail roller", (-end, axis, 0))):
        made = p("add_joint", type="Revolute", base=base, moving=one, name=name, point=list(where), direction=[0, 0, 1], low=-1e6, high=1e6)
        along_joints.append((made, teeth[0] / teeth[1]))
    for i, one in enumerate(boxes):
        made = p("add_joint", type="Prismatic", base=base, moving=one, name=f"Box {i + 1}", point=[0, top, 0], direction=[1, 0, 0], low=0, high=860)
        along_joints.append((made, -surface * teeth[0] / teeth[1]))
    joints = {j["name"]: j["id"] for j in p("set_joints", values=[])["joints"]}
    names = ["Driven roller", "Key", "Tail roller"] + [f"Box {i + 1}" for i in range(len(boxes))]
    p("set_joints", values=[{"id": joints[n], "driver": motor_joint, "ratio": ratio} for n, (_, ratio) in zip(names, along_joints)])
    # The motor's start, the boxes 850 mm along and the stop.
    study = dict(name="Run", profile={"element": "-W1", "distance": 850, "speed": 0.75, "accel": 1.0, "back": False}, bindings=[{"joint": motor_joint, "element": "-M1", "quantity": "angle", "scale": -1}], drive="Drive")
    p("motion_study", keep=True, **study)
    p.sound()
    hits = [a for a in p("collisions")["pairs"] if not a["fitted"] and not {a["aName"].rstrip(" 0123456789"), a["bName"].rstrip(" 0123456789")} & {"Bearing nut", "Motor screw", "Guard screw"}]
    if hits:                                                             # screws in their threads apart
        raise RuntimeError(f"parts run into each other: {hits}")
    keep(p("chain", drive={"power": 0.37, "speed": speed, "ratio": teeth[1] / teeth[0], "teeth": teeth[0], "driven": teeth[1], "chain": "06B", "application": 1.4, "centre": 458})["rating"], to / "chain.json")
    keep(p("motion_sizing", name="Drive", **study["profile"]), to / "drive.json")
    file = to / "belt-conveyor.ctrl3dasm"
    p("save_document", path=str(file))
    p.picture(to)
    # The film: the guard away, for the chain to be seen.
    p("set_component", id=guard, hidden=True)
    p("motion_video", name="Run", path=str(to / "run.mp4"), width=1280, height=720)
    p("camera", name="Drive", position=[1250, 700, 1250], target=[785, 535, 290], up=[0, 1, 0], fov=38, near=50, far=5000, width=1280, height=720)
    p("motion_video", name="Run", path=str(to / "drive.mp4"), view="Drive", width=1280, height=720)
    p("open_document", path=str(file))

    p("new_drawing", name="Belt conveyor", model=str(file), format="A1", scale=0.2, isometric=True, parts_list=True)
    front, plan, side, view = (v["id"] for v in p("get_drawing")["sheets"][0]["views"])
    p("set_drawing_view", id=view, scale="1:10", position=[722, 490])
    for one, at in ((front, {"position": [270, 460]}), (side, {"offset": 278}), (plan, {"offset": 235})):
        p("set_drawing_view", id=one, tangent_lines=False, **at)
    lift = axis + out
    for one, kind, points, place in ((front, "horizontal", [[-end, axis], [end, axis]], [0, -150]), (front, "horizontal", [[-985, 670], [1032, 722]], [0, -260]),
                                     (front, "vertical", [[-800, 0], [-900, lift]], [-1100, 400]), (front, "vertical", [[-811, 0], [-750, 895]], [-1190, 400]),
                                     (front, "vertical", [[811, 0], [middle[0], middle[1]]], [450, 170]), (side, "horizontal", [[-240, 100], [240, 100]], [0, -150]),
                                     (side, "horizontal", [[-296, axis], [332, axis]], [0, -260]), (plan, "vertical", [[-end, -belt_width / 2], [-end, belt_width / 2]], [-1100, 0])):
        p("add_dimension", view=one, kind=kind, points=points, place=place)
    p("auto_balloons", view=view)
    p("save_document", path=str(to / "belt-conveyor.ctrl3ddrw"))
    p("export_drawing", path=str(to / "belt-conveyor.pdf"))
    shutil.rmtree(packages)
    for made in (file, to / "belt-conveyor.ctrl3ddrw"):
        made.write_text(made.read_text(encoding="utf-8").replace(str(to) + "/", ""), encoding="utf-8")


def steel_hall(p, to):
    answer = p("steel_hall", span=12000, eaves=4500, bays=3, spacing=5000, design=True, model_folder=str(to), report=str(to / "calculation.pdf"), structure=str(to / "structural-model.ifc"))
    if not answer["carries"]:
        raise RuntimeError("the hall does not carry")
    p("open_document", path=str(next(to.glob("Hall*/Hall*.ctrl3dasm"))))
    p.picture(to)
    return f"worst {answer['worst']:.2f}"


EXAMPLES = {
    "bearing-housing": bearing_housing,
    "flange": pipe_flange,
    "sheet-metal-cover": sheet_metal_cover,
    "table-frame": welded_table,
    "gear-pair": gear_pair,
    "linear-axis": linear_axis,
    "robot-cell": robot_cell,
    "belt-conveyor": belt_conveyor,
    "steel-hall": steel_hall,
}


def main():
    program = Program(sys.argv[1])
    for name in sys.argv[2:] or EXAMPLES:
        with tempfile.TemporaryDirectory() as folder:
            made = Path(folder) / name
            made.mkdir()
            print(name, EXAMPLES[name](program, made) or "", flush=True)
            shutil.rmtree(ROOT / name, ignore_errors=True)
            shutil.copytree(made, ROOT / name)


if __name__ == "__main__":
    main()
