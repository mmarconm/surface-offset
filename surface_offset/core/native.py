"""Signed parallel offset via FreeCAD's OpenCASCADE binding."""

from math import isfinite

import Part

from .sewing import stitch
from .solid import solidificar

TOLERANCE = 0.0001  # mm, approximation precision for this operation


def native_offset(source, distance, join=0):
    if not isfinite(distance) or distance == 0:
        raise ValueError("Choose a non-zero distance.")
    if source.ShapeType not in ("Face", "Shell", "Solid") or not source.isValid():
        raise ValueError("Select a valid face, shell or solid.")
    base = source.copy()
    closed_shell = base.ShapeType == "Shell" and base.isClosed()
    if closed_shell:
        base = solidificar(base).Shells[0]
    if base.ShapeType == "Solid" and base.Volume < 0:
        base.reverse()

    result = base.makeOffsetShape(distance, TOLERANCE, join=join, fill=False)
    if result.isNull() or not result.Faces or not result.isValid():
        raise ValueError("Invalid offset. Try less distance or a different join.")
    if base.ShapeType == "Solid":
        if result.ShapeType != "Solid" or result.Volume <= 1e-8:
            raise ValueError("Offset did not produce a single positive solid.")
        if (result.Volume - base.Volume) * distance <= 0:
            raise ValueError("Volume change contradicts the offset direction.")
    elif closed_shell and (len(result.Shells) != 1 or not result.Shells[0].isClosed()):
        raise ValueError("The offset shell lost closure.")
    return result


def offset_with_caps(face, distance):
    """Approximate end closures for a single lateral face with two closed rims."""
    if face.ShapeType != "Face":
        raise ValueError("Select just the lateral face, excluding the end caps.")
    skin = native_offset(face, distance)
    if len(skin.Faces) != 1:
        raise ValueError("Offset split the lateral face.")
    side = skin.Faces[0]
    rims = [e for e in side.Edges if not e.Degenerated and not e.isSeam(side)]
    if len(rims) != 2 or not all(e.isClosed() for e in rims):
        raise ValueError("Expected two separate closed, single-edge rims.")
    caps = [Part.makeFilledFace([edge]) for edge in rims]
    shell, report = stitch([side, *caps])
    if shell is None or not report.closed:
        raise ValueError("The rebuilt caps did not form a closed shell.")
    return solidificar(shell)
