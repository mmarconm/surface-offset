import math

import Part

from .validation import inspect_result

DEFAULT_TOLERANCE = 1e-6  # mm, FreeCAD 26.3


def stitch(faces, tolerance=DEFAULT_TOLERANCE):
    """Return a publishable shell or None, and the sewing diagnostics."""
    result, report = sew_copy(faces, tolerance)
    return (result.Shells[0] if report.usable else None), report


def sew_copy(faces, tolerance):
    """Keep partial geometry available for inspection only."""
    if len(faces) < 2:
        raise ValueError("Select at least two different faces.")
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Tolerance must be positive.")
    if any(face.ShapeType != "Face" or not face.isValid() for face in faces):
        raise ValueError("Selection contains an invalid face.")

    # sewShape mutates the compound. Isolate the document's BRep first.
    result = Part.makeCompound(faces).copy()
    result.sewShape(tolerance)
    if result.isNull():
        raise ValueError("Sewing returned an empty shape.")
    report = inspect_result(result, len(faces))
    return result, report
