"""Surface Inspector uses the same global selection as Smart Stitch."""
import FreeCAD as App
import FreeCADGui as Gui

from surface_offset import icon_path
from surface_offset.gui.inspector_panel import InspectorPanel
from .stitch import selected_faces


class InspectorCommand:
    def GetResources(self):
        return {
            "Pixmap": icon_path("inspector"),
            "MenuText": "Surface Inspector",
            "ToolTip": "Select surfaces or faces to inspect shared and free edges.\n"
                       "Compare nearby edges or simulate sewing without saving geometry.",
        }

    def IsActive(self):
        return App.ActiveDocument is not None and not Gui.Control.activeDialog()

    def Activated(self):
        doc = App.ActiveDocument
        panel = InspectorPanel(lambda: selected_faces(doc))
        Gui.Control.showDialog(panel)
        Gui.Selection.addObserver(panel, Gui.Selection.ResolveMode.NoResolve)
        panel.refresh()
