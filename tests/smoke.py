"""Run from the project root with FreeCAD's Python via python -B -m tests.smoke."""

import FreeCAD as App
import Part

from surface_offset.core.sewing import stitch
from surface_offset.core.topology import collect_faces

doc = App.newDocument("SurfaceOffsetSmoke")
try:
    group = doc.addObject("App::Part", "Group")
    group.Placement = App.Placement(App.Vector(10, 0, 0), App.Rotation())
    obj = group.newObject("Part::Feature", "Patch")
    obj.Shape = Part.makePlane(1, 1)
    faces = collect_faces([(group, "Patch."), (group, "Patch.Face1")])
    assert len(faces) == 1 and faces[0].BoundBox.XMin == 10
    neighbor = Part.makePlane(1, 1, App.Vector(11, 0, 0))
    shell, report = stitch(faces + [neighbor])
    assert shell is not None and not report.closed and report.free_edges == 6, report
    shell, report = stitch(faces + [Part.makePlane(1, 1)])
    assert shell is None and not report.single_shell, report
    shell, report = stitch([face.copy() for face in Part.makeCylinder(2, 3).Faces])
    assert shell is not None and report.closed and report.free_edges == 0, report
    print("Stitch smoke OK")
finally:
    App.closeDocument(doc.Name)
