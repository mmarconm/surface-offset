"""Selection bindings and publication for Extend to Open."""

import re
from dataclasses import dataclass

import FreeCAD as App
import FreeCADGui as Gui
import Part

from surface_offset import icon_path
from surface_offset.core.extend import extend_to_open, measure
from surface_offset.gui.extend_panel import ExtendPanel


@dataclass(frozen=True)
class FaceRef:
    root: str
    path: str
    index: int
    label: str

    def resolve(self, doc):
        obj = doc.getObject(self.root)
        if obj is None:
            raise ValueError("Source object missing. Select the face again.")
        shape = Part.getShape(obj, self.path, transform=True)
        if shape.isNull() or self.index >= len(shape.Faces):
            raise ValueError("Source face missing. Select the face again.")
        return shape, shape.Faces[self.index]


def current_faces(doc):
    if doc != App.ActiveDocument:
        raise ValueError("Return to the original document.")
    refs = []
    for entry in Gui.Selection.getSelectionEx(doc.Name, 0):
        for name in entry.SubElementNames or [""]:
            prefix, dot, item = name.rpartition(".")
            if not re.fullmatch(r"Face[1-9][0-9]*", item):
                raise ValueError("Pick a face in the 3D view.")
            refs.append(FaceRef(entry.Object.Name, prefix + dot, int(item[4:]) - 1,
                                f"{entry.Object.Label} · {name}"))
    return refs


def inputs(doc, start, end):
    if doc != App.ActiveDocument:
        raise ValueError("Return to the original document.")
    if (start.root, start.path) == (end.root, end.path):
        raise ValueError("Choose faces on two different objects.")
    inner, face = start.resolve(doc)
    _, reference = end.resolve(doc)
    return inner, face, reference


def publish(doc, start, end, overrun, detailed):
    cutter = extend_to_open(*inputs(doc, start, end), overrun, detailed)
    doc.openTransaction("Extend to Open")
    try:
        obj = doc.addObject("Part::Feature", "ExtendedCutter")
        obj.Label = "Extended Cutter"
        obj.Shape = cutter
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise


class ExtendCommand:
    def GetResources(self):
        return {
            "Pixmap": icon_path("extend"),
            "MenuText": "Extend to Open",
            "ToolTip": "Extend an inner solid past a parallel outer face.\n"
                       "Pick the inner face first, then the outer face.\n"
                       "Use the new Extended Cutter as the tool in Part Cut.",
        }

    def IsActive(self):
        return App.ActiveDocument is not None and not Gui.Control.activeDialog()

    def Activated(self):
        doc = App.ActiveDocument
        panel = ExtendPanel(
            lambda: current_faces(doc),
            lambda a, b: measure(*inputs(doc, a, b)).gap,
            lambda *args: publish(doc, *args),
        )
        Gui.Control.showDialog(panel)
