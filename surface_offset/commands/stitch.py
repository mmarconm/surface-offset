import FreeCAD as App
import FreeCADGui as Gui

from surface_offset import icon_path
from surface_offset.core.sewing import stitch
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


def apply_stitch(doc, tolerance):
    shell, report = stitch(selected_faces(doc), tolerance)
    if shell is None:
        return report
    doc.openTransaction("Stitch Surfaces")
    try:
        obj = doc.addObject("Part::Feature", "StitchedShell")
        obj.Label = "Stitched Shell"
        obj.Shape = shell
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return report


class StitchCommand:
    def GetResources(self):
        return {
            "Pixmap": icon_path("stitch"),
            "MenuText": "Stitch Surfaces",
            "ToolTip": "Ctrl-select adjacent faces or surface objects.\n"
                       "Join matching edges into one open or closed shell.",
        }

    def IsActive(self):
        return App.ActiveDocument is not None and not Gui.Control.activeDialog()

    def Activated(self):
        doc = App.ActiveDocument
        panel = StitchPanel(lambda: selected_faces(doc), lambda mm: apply_stitch(doc, mm))
        Gui.Control.showDialog(panel)
        Gui.Selection.addObserver(panel, Gui.Selection.ResolveMode.NoResolve)
        panel.refresh()
