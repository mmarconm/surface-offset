from functools import partial

import FreeCAD as App
import FreeCADGui as Gui

from surface_offset import icon_path
from surface_offset.core.smart_stitch import validate_output
from surface_offset.core.topology import collect_faces
from surface_offset.gui.stitch_panel import StitchPanel

COMMAND = "SurfaceOffset_Stitch"


def selected_faces(doc):
    if App.ActiveDocument != doc:
        raise ValueError("Return to the original document.")
    selection = Gui.Selection.getSelectionEx(doc.Name, 0)
    return collect_faces(
        (entry.Object, name)
        for entry in selection
        for name in (entry.SubElementNames or [""])
    )


def apply_stitch(doc, sources, shape, solid):
    current = selected_faces(doc)
    if len(current) != len(sources) or any(
        not a.isSame(b) or a.Orientation != b.Orientation for a, b in zip(current, sources)
    ):
        raise ValueError("Selection changed. Preview again.")
    validate_output(shape, solid)
    doc.openTransaction("Smart Stitch")
    try:
        obj = doc.addObject("Part::Feature", "StitchedSolid" if solid else "StitchedShell")
        obj.Label = "Stitched Solid" if solid else "Stitched Shell"
        obj.Shape = shape
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return obj.Label


class StitchCommand:
    def GetResources(self):
        return {
            "Pixmap": icon_path("stitch"),
            "MenuText": "Smart Stitch",
            "ToolTip": "Select two or more faces or an entire surface set.\n"
                       "Preview open edges, review repairs and build a shell or solid.",
        }

    def IsActive(self):
        return App.ActiveDocument is not None and not Gui.Control.activeDialog()

    def Activated(self):
        doc = App.ActiveDocument
        panel = StitchPanel(lambda: selected_faces(doc), partial(apply_stitch, doc))
        Gui.Control.showDialog(panel)
        Gui.Selection.addObserver(panel, Gui.Selection.ResolveMode.NoResolve)
        panel.refresh()
