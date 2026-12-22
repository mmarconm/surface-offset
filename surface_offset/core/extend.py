"""Extend a planar end of a cutter through an exterior reference plane."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Extension:
    direction: object
    gap: float


def measure(inner, face, reference):
    if inner.ShapeType != "Solid" or inner.Volume <= 0:
        raise ValueError("Select a face of a positive-volume inner solid.")
    if not any(face.isSame(candidate) for candidate in inner.Faces):
        raise ValueError("The start face must belong to the inner solid.")
    plane = face.findPlane()
    target = reference.findPlane()
    if plane is None or target is None:
        raise ValueError("Both faces must be planar. Avoid fillets.")
    u0, u1, v0, v1 = face.ParameterRange
    normal = face.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
    if normal.cross(target.Axis).Length > 1e-7:
        raise ValueError("Select parallel inner and outer faces.")
    gap = (target.Position - plane.Position).dot(normal)
    if gap < -1e-7:
        raise ValueError("The target is behind the start face. Check the selection order.")
    return Extension(normal, max(0.0, gap))


def extend_to_open(inner, face, reference, overrun=1.0, detailed=False):
    plan = measure(inner, face, reference)
    if not isfinite(overrun) or overrun <= 0:
        raise ValueError("Overrun must be positive.")
    if not inner.isValid() or not reference.isValid():
        raise ValueError("Invalid input. Check the original geometry.")

    # A parallel plane elsewhere in the document is not a usable opening.
    footprint = face.copy()
    footprint.translate(plan.direction * plan.gap)
    if footprint.common(reference.copy()).Area <= 1e-8:
        raise ValueError("The projected opening misses the reference face.")

    distance = plan.gap + overrun
    prism = face.copy().extrude(plan.direction * distance)
    joined = inner.copy().fuse(prism).removeSplitter()
    if joined.isNull() or len(joined.Solids) != 1:
        raise ValueError("The extension did not join into one solid.")
    cutter = joined.Solids[0]
    if not cutter.isValid() or cutter.Volume <= inner.Volume:
        raise ValueError("The extended cutter is invalid or has no added volume.")
    if detailed and cutter.check(True) is False:
        raise ValueError("Detailed geometry check failed.")
    return cutter
