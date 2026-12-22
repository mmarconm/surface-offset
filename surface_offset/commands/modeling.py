"""Workbench commands and atomic publication of static geometry."""

import FreeCAD as App
import FreeCADGui as Gui

from surface_offset import icon_path
from surface_offset.core.native import native_offset, offset_with_caps
from surface_offset.core.solid import conter, solidificar
from surface_offset.gui.modeling_panel import ModelingPanel
from .selection import resolve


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
        outputs = [("OffsetCurves", f"Curves V4.2 {distance:g} mm{planes}", result.curves)]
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

    doc.openTransaction("Make Solid" if mode == "solid" else "Offset")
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
    def __init__(self, solid=False):
        self.solid = solid

    def GetResources(self):
        if self.solid:
            return {"Pixmap": icon_path("solid"), "MenuText": "Make Solid",
                    "ToolTip": "Convert a closed shell into a positive-volume solid"}
        return {"Pixmap": icon_path("offset"), "MenuText": "Offset",
                "ToolTip": "Offset faces, shells or solids with OpenCASCADE or Normals V4.2"}

    def IsActive(self):
        return App.ActiveDocument is not None and not Gui.Control.activeDialog()

    def Activated(self):
        doc = App.ActiveDocument
        panel = ModelingPanel(self.solid, lambda mode: resolve(doc, mode),
                              lambda *args: execute(doc, *args))
        Gui.Control.showDialog(panel)
        Gui.Selection.addObserver(panel, Gui.Selection.ResolveMode.NoResolve)
        panel.refresh()
