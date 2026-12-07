---
name: ees-cad
description: CAD team. Make or clean 2D cutting files (DXF), check G-code and STL before they leave the computer, and build parametric parts from dimensions. Use for any DXF, G-code, STL, CNC router, laser, 3D print or technical drawing task.
argument-hint: "[what to make or check]"
---
# CAD team

Machine output is the one place where a small mistake breaks a tool or wastes a sheet. So nothing is called done from reading code. Every file is measured by a checker and the numbers go in the report.

## Route
- New part from dimensions: Part flow.
- Existing DXF that is messy (too many nodes, broken contours, holes made of segments): DXF Clean flow.
- G-code from any source: G-code flow. You check it. You never send it to a machine.
- STL for printing: run `ees check stl <file>` and fix until it is watertight.

## Units and frame (state them before drawing)
Millimetres. Origin at the lower left of the part's bounding box unless the user says otherwise. X to the right, Y up, Z=0 on the material top, cutting depth negative. Write units, origin, material thickness and tool diameter at the top of REPORT.md. If one of these is unknown and the task needs it, ask. Do not guess a thickness or a tool.

## Part flow
1. Restate every dimension as a table: feature, size, position, tolerance, layer. Mark the values you derived. Count the features (4 holes, 1 slot).
2. Generate the geometry with a script, never by typing DXF text by hand. Use ezdxf when it is installed. Otherwise run `ees cad writer --out dxf_writer.py` and import that module (lines, arcs, circles, closed polylines with bulge, rounded rectangle, slot, hole grid).
3. Rules for cutting geometry: holes are true CIRCLE entities; contours are closed and made of lines and arcs that meet end to end; no SPLINE, ELLIPSE, TEXT, DIMENSION or blocks in a cut file; everything at Z=0; one layer per operation (for example CUT_OUTER, CUT_INNER, HOLES, ENGRAVE); no duplicate or overlapping entities.
4. Run `ees check dxf <file> --clean --bed 1300x2500` with the real bed size, or `--machine <name>` when cad/machines.json has a profile (create the file with `ees cad init`). `--clean` is the strict cut-ready mode: polygon circles, tiny segments and undeclared units fail. Fix every FAIL. Read every WARN, then fix it or explain it in the report.
5. Measure back from the saved file, not from your script variables: bounding box, hole count, each diameter and centre, each contour closed, cut length per layer (the FACTS block of the checker gives `per_layer` and `length_total`). Put the table in REPORT.md beside the requested values with the difference.

## DXF Clean flow
A clean DXF is not "fewer points". It means: holes are real circles, contours are lines and arcs that join smoothly, and the difference from the source has been measured.
1. Run `ees check dxf` on the source and keep the output as the "before" record.
2. Rebuild: fit circles to closed many-vertex polylines, merge collinear segments, close gaps smaller than the tolerance the user gave (default 0.05 mm), drop exact duplicates. Never move a feature to make it look nicer.
3. Run `ees check dxf <result> --clean` and fix until it passes.
4. Report: source file, entity and vertex counts before and after, largest shift in mm (sample the new contour against the old one), duplicates and double cuts found, and anything you could not clean.
5. Say plainly that the file has not been tested in the CAM program or on the machine.

## G-code flow
1. Run `ees check gcode <file> --bed 1300x2500 --safe-z 5 --max-depth <material thickness + 0.5>`, or `--machine <name>`. Add `--max-feed` and `--max-plunge` when the user gave machine limits.
2. FAIL means do not run: missing G21, a rapid below safe height, a move outside the bed, no spindle start before cutting, no feed before the first cut, a plunge faster than the limit, arc end points that do not match, no program end. When you repair a program, keep the intended geometry: compare bounding box, deepest Z and cut length before and after, and list every change with its line number. Do not quietly clamp a coordinate to a value just inside a limit. A move that leaves the bed is a defect to report: remove it when it cuts nothing and is not needed, otherwise stop and ask.
3. Check tool compensation by hand: an outside contour is offset outward by the tool radius, a hole or pocket inward. The check reports the tool path bounding box; compare it with the part size plus or minus the tool diameter.
4. The controller dialect matters (Mach3, NC Studio, GRBL). If you do not know it, say so in the report.

## Stop and ask
Unknown material thickness, tool diameter, bed size or controller when the task depends on it; a dimension that conflicts with another; anything that would be sent to a machine. The user runs the machine, not you.

Exit evidence: the file, the checker output saved beside it as `<name>.check.txt`, and REPORT.md with the measured table. Status words are PASS, FAIL and NOT_RUN.
