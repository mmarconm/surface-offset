"""Workbench commands and atomic publication of static geometry."""

import FreeCAD as App
import FreeCADGui as Gui

from surface_offset import icon_path
from surface_offset.core.native import native_offset, offset_with_caps
from surface_offset.core.solid import conter, solidificar
from surface_offset.gui.modeling_panel import ModelingPanel
from .selection import resolve


TOOLS = {
    "solid": (
        "Make Solid", "solid",
        "Select one closed shell in the tree.\n"
        "Create a solid and correct its orientation if needed.",
    ),
    "native": (
        "Native Offset", "offset",
        "Select connected faces, a shell or a solid.\n"
        "Create an inward or outward offset with OpenCASCADE.\n"
        "On open surfaces, direction follows the face normals.",
    ),
    "normals": (
        "Offset Normals", "normals",
        "Build inner curves and try to reconstruct a solid.\n"
        "Select a solid or closed shell, or pick planar faces to keep their planes.\n"
        "Select edges alone for curves only.",
    ),
    "caps": (
        "Offset End Caps", "caps",
        "Select one side face with two closed rims, one edge per rim.\n"
        "Offset the side and build a solid with two approximate caps.",
    ),
}


def execute(doc, mode, distance, join, rebuild, detailed):
    target = resolve(doc, mode)
    warnings = ()
    if mode == "solid":
        shape = solidificar(target.shape)
        outputs = [("SurfaceSolid", "Surface Solid", shape)]
    elif mode == "native":
        shape = native_offset(target.shape, distance, join)
        outputs = [("SurfaceOffset", f"Offset {distance:+g} mm", shape)]
    elif mode == "caps":
        shape = offset_with_caps(target.shape, distance)
        if distance < 0 and target.exterior is not None:
            conter(target.exterior.copy(), shape)
        outputs = [("CappedOffset", f"Offset {distance:+g} mm (rebuilt caps)", shape)]
    else:
        # Keep native tools usable even on installations without NumPy.
        from surface_offset.core.offset import offset_normals

        result = offset_normals(target.shape, distance, target.edges, target.fixed, rebuild)
        warnings = result.warnings
        planes = "".join(f" Face{i}" for i in target.fixed)
        outputs = [("OffsetCurves", f"Offset Curves {distance:g} mm{planes}", result.curves)]
        if result.skin is not None:
            kind = result.skin.ShapeType
            outputs.append(("OffsetSkin", f"Inner {kind} {distance:g} mm", result.skin))

    for _, _, geometry in outputs:
        if geometry.isNull() or not geometry.isValid():
            raise ValueError("Invalid geometry. No output created. Try curves only.")
        if detailed and geometry.Faces:
            # On FreeCAD 26.3 check(True) raises ValueError on BOP errors.
            if geometry.check(True) is False:
                raise ValueError("Detailed geometry check failed.")

    doc.openTransaction(TOOLS[mode][0])
    try:
        for name, label, geometry in outputs:
            obj = doc.addObject("Part::Feature", name)
            obj.Label = label
            obj.Shape = geometry
            if name == "OffsetCurves":
                obj.ViewObject.LineColor = (0.1, 0.85, 0.74)
                obj.ViewObject.LineWidth = 3.0
                obj.Visibility = len(outputs) == 1
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return ", ".join(label for _, label, _ in outputs), warnings


class ModelingCommand:
    def __init__(self, mode):
        self.mode = mode
        self.title, self.icon, self.tip = TOOLS[mode]

    def GetResources(self):
        return {"Pixmap": icon_path(self.icon), "MenuText": self.title, "ToolTip": self.tip}

    def IsActive(self):
        return App.ActiveDocument is not None and not Gui.Control.activeDialog()

    def Activated(self):
        doc = App.ActiveDocument
        panel = ModelingPanel(self.mode, self.title, lambda: resolve(doc, self.mode),
                              lambda *args: execute(doc, self.mode, *args))
        Gui.Control.showDialog(panel)
        Gui.Selection.addObserver(panel, Gui.Selection.ResolveMode.NoResolve)
        panel.refresh()
