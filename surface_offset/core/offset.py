"""Offset Normals V4.2 orchestration without document or UI side effects."""

from dataclasses import dataclass
from math import isfinite

import Part

from .filling import superficies
from .normals import deslocar
from .solid import conter, solidificar


@dataclass(frozen=True)
class OffsetResult:
    curves: object
    skin: object
    warnings: tuple


def offset_normals(shape, distance, edges=(), fixed=(), rebuild=True):
    """Use one-based subelement numbers from the selected object."""
    if not isfinite(distance) or distance <= 0:
        raise ValueError("Offset must be positive.")
    if edges and fixed:
        raise ValueError("Select edges or planar faces separately.")
    # Keep the source face/edge order when orienting the temporary solid.
    if shape.ShapeType == "Shell":
        shape = solidificar(shape)
    elif shape.ShapeType == "Solid" and shape.isValid() and abs(shape.Volume) > 1e-8:
        shape = shape.copy()
        if shape.Volume < 0:
            shape.reverse()
    else:
        raise ValueError("Select one valid solid or closed shell.")

    original = shape.Edges
    all_edges = [e for e in original if not e.Degenerated]
    selected = [original[i - 1] for i in edges] if edges else all_edges
    if any(e.Degenerated for e in selected):
        raise ValueError("A selected edge is degenerate. Select a 3D curve.")
    warnings = []
    curves = deslocar(shape, selected, distance, warnings, {i - 1 for i in fixed})
    if not curves:
        raise ValueError("\n".join(warnings) or "No offset curves generated.")

    skin = None
    if rebuild and not edges and len(curves) == len(all_edges):
        skin = superficies(shape, curves, distance, warnings, fixed)
        if skin is not None and skin.ShapeType == "Shell":
            if abs(skin.Volume) >= shape.Volume:
                raise ValueError("Rebuilt shell exceeds the exterior volume. Try curves only.")
            try:
                skin = conter(shape, solidificar(skin))
            except Exception as error:
                warnings.append(f"Shell only. Do not use for Cut. {error}")
    elif rebuild and not edges:
        warnings.append("Missing curves. Surface reconstruction skipped.")
    return OffsetResult(Part.makeCompound(curves), skin, tuple(warnings))
