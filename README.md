# ctrl3CAD examples

Models, assemblies, drawings and calculations to open in [ctrl3CAD](https://github.com/ctrl3CAD/ctrl3CAD), change and learn from. Download the repository with **Code > Download ZIP**, unpack it whole (an assembly needs the parts beside it) and open a file with **File > Open**.

| Example | What it shows | Open |
| --- | --- | --- |
| [![](bearing-housing/picture.jpg)](bearing-housing) | **Bearing housing.** Sketches, extrusions, cuts, counterbores, an M6 thread, a circular pattern; a drawing with dimensions made from it | `bearing-housing.ctrl3d`, `.ctrl3ddrw`, `.pdf` |
| [![](flange/picture.jpg)](flange) | **Flange.** A section turned about an axis, holes on a circle | `flange.ctrl3d` |
| [![](sheet-metal-cover/picture.jpg)](sheet-metal-cover) | **Sheet metal cover.** Bent walls, holes, a pressed form, the flat pattern for the laser | `cover.ctrl3d`, `cover-flat.dxf` |
| [![](table-frame/picture.jpg)](table-frame) | **Welded table frame.** Square tubes along sketch lines, fitted ends, the cut list, every bar as a part of its own with the welds | `table-frame.ctrl3d`, `.ctrl3dasm`, `cut-list.json` |
| [![](gear-pair/picture.jpg)](gear-pair) | **Helical gears.** 19 and 47 teeth in mesh, coupled so that they turn, rated to ISO 6336 | `gear-pair.ctrl3dasm`, `rating.json` |
| [![](linear-axis/picture.jpg)](linear-axis) | **Linear axis.** Rails, carriages, a ball screw and sensors; stroke 600 mm, life and critical speed checked | `linear-axis.ctrl3dasm`, `checks.json` |
| [![](robot-cell/picture.jpg)](robot-cell) | **Robot cell.** A KUKA KR 6 R900 takes a box from one place to another; its program in KRL | `robot-cell.ctrl3dasm`, `program/Main.src` |
| [![](belt-conveyor/picture.jpg)](belt-conveyor) | **Belt conveyor.** An aluminium frame, a NORD bevel geared motor of 0.18 kW pushed on the driven roller's shaft and held by a torque arm; the rollers and the boxes move together. The drive sized, a drawing with the parts list, two films | `belt-conveyor.ctrl3dasm`, `.ctrl3ddrw`, `.pdf`, `drive.json`, `run.mp4`, `drive.mp4` |
| [![](steel-hall/picture.jpg)](steel-hall) | **Steel hall 12 × 15 m.** Sections found by the program, joints, foundations, drawing, the calculation, and the structural model for a structural program | `Hall 12 x 15 m.ctrl3dasm`, `calculation.pdf`, `structural-model.ifc` |

> The calculations show what the program does. They are not checked for any real use; have a real structure or machine checked by a qualified person.

## Making them again

`tools/make_examples.py` builds every example with `ctrl3d-cli`, the program without its window. It is also an example itself: the same calls drive the program from a script or an AI agent (see [MCP](https://github.com/ctrl3CAD/ctrl3CAD/blob/main/docs/mcp.md)).

```
python3 tools/make_examples.py path/to/ctrl3d-cli robot-cell
```

`belt-conveyor` takes its motor and profiles from the library: put a clone of [ctrl3cad-library](https://github.com/ctrl3CAD/ctrl3cad-library) beside this repository, or give its folder in `CTRL3D_LIBRARY`.

## Adding one

A folder with the model, a `picture.jpg` and a row in the table. If it can be made by the script, add it there.

## Licence

The examples are CC0-1.0: use them for anything. The robot's shapes come from [ROS-Industrial](https://github.com/ros-industrial/kuka_experimental) under the Apache License 2.0; its text is in `robot-cell/parts/robot/LICENSE.txt`.
