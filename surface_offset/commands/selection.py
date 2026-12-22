"""Resolve the current selection at Apply time in document coordinates."""

import re
from dataclasses import dataclass

import FreeCAD as App
import FreeCADGui as Gui
import Part

from surface_offset.core.sewing import stitch
from surface_offset.core.topology import collect_faces


@dataclass(frozen=True)
class Target:
    shape: object
    label: str
    edges: tuple = ()
    fixed: tuple = ()
    exterior: object = None


def resolve(doc, mode):
    if App.ActiveDocument != doc:
        raise ValueError("Return to the original document.")
    refs = [(entry.Object, name) for entry in Gui.Selection.getSelectionEx(doc.Name, 0)
            for name in (entry.SubElementNames or [""])]
    if not refs:
        raise ValueError("Select geometry in the tree or 3D view.")
    if mode == "caps":
        faces = collect_faces(refs)
        if len(faces) != 1:
            raise ValueError("Select only the lateral face of the loft.")
        root, name = refs[0]
        prefix, dot, _ = name.rpartition(".")
        parent = Part.getShape(root, prefix + dot, transform=True)
        exterior = parent if parent.ShapeType == "Solid" else None
        return Target(faces[0], "1 lateral face", exterior=exterior)
    if mode == "native" and (len(refs) > 1 or refs[0][1].split(".")[-1]):
        faces = collect_faces(refs)
        if len(faces) == 1:
            return Target(faces[0], "1 face")
        shell, report = stitch(faces)
        if shell is None:
            raise ValueError("Select connected faces forming one valid shell.")
        return Target(shell, f"{report.inputs} faces · temporary shell")

    root, first = refs[0]
    path = first.rpartition(".")[0]
    elements = set()
    for obj, name in refs:
        prefix, _, item = name.rpartition(".")
        if obj.Name != root.Name or prefix != path:
            raise ValueError("Select a single object.")
        if item:
            elements.add(item)
    shape = Part.getShape(root, path + "." if path else "", transform=True)
    if shape.isNull():
        raise ValueError("The object has no shape.")
    label = f"{root.Label} · {shape.ShapeType}"
    if mode == "solid":
        if elements or shape.ShapeType != "Shell" or not shape.isClosed():
            raise ValueError("Select a closed shell in the tree.")
    elif mode == "normals":
        if shape.ShapeType not in ("Solid", "Shell") or (
            shape.ShapeType == "Shell" and not shape.isClosed()
        ):
            raise ValueError("Select a solid or closed shell. For open faces use Native Offset.")
        if elements:
            for kind, size in (("Face", len(shape.Faces)), ("Edge", len(shape.Edges))):
                if all(re.fullmatch(kind + r"[1-9][0-9]*", e) for e in elements):
                    ids = tuple(sorted(int(e[len(kind):]) for e in elements))
                    if ids[-1] > size:
                        raise ValueError("Selection changed. Select again.")
                    if kind == "Edge":
                        return Target(shape, f"{label} · {len(ids)} edges", edges=ids)
                    return Target(shape, label + " · " + ", ".join(sorted(elements)), fixed=ids)
            raise ValueError("Select either planar faces or edges of one object.")
    elif shape.ShapeType not in ("Face", "Shell", "Solid"):
        raise ValueError("Select a face, shell or solid.")
    return Target(shape, label)
