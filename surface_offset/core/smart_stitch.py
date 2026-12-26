"""Non-destructive stitch diagnostics and explicit, bounded repairs."""
from dataclasses import dataclass

import Part

from .sewing import sew_copy
from .solid import solidificar
from .validation import Report, boundaries, inspect_result


@dataclass
class Preview:
    report: Report
    edges: tuple
    pairs: tuple = ()
    cap: str = ""
    rim: tuple = ()
    repair: tuple = ()
    error: str = ""
    output: object = None


def near_pairs(edges):
    """Compare samples in both directions, without interpreting them as a tolerance."""
    samples = []
    for index, edge in edges[:64]:
        try:
            points = edge.discretize(Number=17)
        except Exception:
            continue
        if len(points) == 17:
            samples.append((index, points))
    pairs = []
    for pos, (i, a) in enumerate(samples):
        for j, b in samples[pos + 1:]:
            gap = min(max((p - q).Length for p, q in zip(a, seq))
                      for seq in (b, reversed(b)))
            if gap <= 0.01:
                pairs.append((i, j, gap))
    return tuple(sorted(pairs, key=lambda p: p[2])[:5])


def close_contours(first, second):
    for source, target in ((first, second), (second, first)):
        for edge in source.Edges:
            if edge.Degenerated:
                continue
            points = edge.discretize(Number=17)
            if len(points) != 17 or any(
                Part.Vertex(p).distToShape(target)[0] > 0.01 for p in points
            ):
                return False
    return True


def planar_cap(shape, report):
    """Allow a single simple opening or a detached cap on that opening."""
    if (report.shells != 1 or report.inputs != report.outputs
            or not report.valid or not report.free_edges):
        return None
    shell = shape.Shells[0]
    faces = shell.Faces
    extra = report.outputs - len(faces)
    if extra not in (0, 1) or shell.isClosed():
        return None
    edges = [edge for _, edge in boundaries(shell)]
    if not edges or len(edges) > 64:
        return None
    chains = Part.sortEdges(edges)
    if len(chains) != 1 or len(chains[0]) != len(edges):
        return None
    wire = Part.Wire(chains[0])
    if not wire.isClosed() or not wire.isValid():
        return None
    cap = Part.Face(wire)
    if not cap.isValid() or cap.Area <= 0 or cap.findPlane(1e-7) is None:
        return None
    label = "Add one planar cap"
    if extra:
        loose = [(i, f) for i, f in enumerate(shape.Faces, 1)
                 if not any(f.isSame(other) for other in faces)]
        if len(loose) != 1:
            return None
        i, face = loose[0]
        if (len(face.Wires) != 1 or face.findPlane(1e-6) is None
                or not close_contours(wire, face.Wires[0])):
            return None
        label = f"Replace detached Face{i} with a planar cap"
    return label, tuple(edges), faces + [cap]


def bop_error(shape):
    try:
        if shape.check(True) is False:
            return "Detailed geometry check failed."
    except ValueError as exc:
        return str(exc) or "Detailed geometry check failed."
    return ""


def suggest_edge(shape):
    """Only propose a single edge change that clears the full BOP check."""
    if len(shape.Faces) > 64:
        return ()
    for face in shape.Faces:
        if "InvalidCurveOnSurface" not in bop_error(face):
            continue
        if len(face.Edges) > 12:
            break
        for index, edge in enumerate(shape.Edges):
            if edge.Degenerated or not any(edge.isSame(e) for e in face.Edges):
                continue
            old = edge.getTolerance(1, Part.Edge)
            new = max(1e-5, round(old * 2, 10))
            if new > 1e-4 or old >= new:
                continue
            candidate = shape.copy()
            candidate.Edges[index].fixTolerance(new, Part.Edge)
            if candidate.isValid() and not bop_error(candidate):
                return index + 1, old, new, candidate
        break
    return ()


def analyze(faces, tolerance, rebuild, make_solid):
    shape, report = sew_copy(faces, tolerance)
    edges = tuple(boundaries(shape))
    preview = Preview(report, edges, near_pairs(edges))
    if edges:
        try:
            cap = planar_cap(shape, report)
        except Exception as exc:
            cap = None
            if rebuild:
                raise ValueError(f"Cannot rebuild the rim. {exc}") from exc
        if cap:
            preview.cap, preview.rim, repaired = cap
        if rebuild:
            if not cap:
                raise ValueError("No single matching planar rim. Review the selection.")
            shape, report = sew_copy(repaired, tolerance)
            preview.report = report
            preview.edges = tuple(boundaries(shape))
            preview.pairs = near_pairs(preview.edges)
            if not report.closed:
                preview.error = "The new cap did not close the shell."
                return preview
    if not report.usable or (make_solid and not report.closed):
        preview.error = "A solid needs one closed shell." if make_solid else "Check disconnected or invalid faces."
        return preview
    shell = shape.Shells[0]
    output = solidificar(shell) if make_solid else shell
    preview.error = bop_error(output)
    if not preview.error:
        preview.output = output
    elif "InvalidCurveOnSurface" in preview.error:
        preview.repair = suggest_edge(output)
    return preview


def validate_output(shape, solid):
    expected = "Solid" if solid else "Shell"
    if shape.ShapeType != expected or not shape.isValid():
        raise ValueError("Invalid output.")
    if solid and (shape.Volume <= 1e-8 or not inspect_result(shape, len(shape.Faces)).closed):
        raise ValueError("The solid is not closed or has no positive volume.")
    error = bop_error(shape)
    if error:
        raise ValueError(error)
