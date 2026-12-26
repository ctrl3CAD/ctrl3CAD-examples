#!/usr/bin/env python3
"""Makes the examples again with ctrl3d-cli, the program without its window.

    tools/make_examples.py <path to ctrl3d-cli> [example ...]

It needs Pillow for the pictures.

Every example is a function here: the same steps you would do in the window, one call each. An example
whose model reports an error is not written over the one that is there; the script says so and stops.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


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
