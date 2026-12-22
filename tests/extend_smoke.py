"""Run with FreeCAD Python from the project root."""

import os
import sys

import FreeCAD as App
import Part

sys.path.insert(0, os.getcwd())
from surface_offset.core.extend import extend_to_open, measure


def check_opening():
    outer = Part.makeBox(50, 40, 20)
    inner = Part.makeBox(46, 36, 16, App.Vector(2, 2, 2))
    for shape in (inner, outer):
        shape.rotate(App.Vector(), App.Vector(1, 1, 0), 32)
        shape.translate(App.Vector(13, 8, -10))
    base, target = inner.Faces[4], outer.Faces[4]
    assert abs(measure(inner, base, target).gap - 2) < 1e-6
    cutter = extend_to_open(inner, base, target, 1, True)
    assert abs(cutter.Volume - 46 * 36 * 19) < 1e-5
    cut = outer.cut(cutter)
    assert cut.isValid() and len(cut.Solids) == len(cut.Shells) == 1
    assert abs(cut.Volume - (50 * 40 * 20 - 46 * 36 * 18)) < 1e-5
    assert cut.check(True) is not False
    assert abs(inner.Volume - 46 * 36 * 16) < 1e-5
    for args in [(outer, target, base), (inner, base, outer.Faces[0])]:
        try:
            measure(*args)
        except ValueError:
            continue
        raise AssertionError("Invalid selection accepted")
    print("Extend to Open OK", cutter.Volume, cut.Volume)


if __name__ == "__main__":
    check_opening()
