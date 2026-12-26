"""Read-only edge incidence and sampled proximity within a face selection."""
from dataclasses import dataclass
from itertools import combinations
import math

import Part

from .sewing import sew_copy

SAMPLES = 17
MAX_FREE = 128
MAX_COMPARISONS = 256


@dataclass(frozen=True)
class Boundary:
    index: int
    edge: object
    faces: tuple


@dataclass(frozen=True)
class Pair:
    first: Boundary
    second: Boundary
    deviation: float


@dataclass(frozen=True)
class Inspection:
    face_count: int
    groups: int
    invalid: tuple
    shared: tuple
    free: tuple
    multiple: tuple
    pairs: tuple
    warnings: tuple
    sewing: object = None


def _proximity(free, limit):
    """Screen open edges by endpoints, then sample distance to the opposite curve."""
    warnings = []
    samples = []
    pairs = []
    if len(free) > MAX_FREE:
        warnings.append(f"Pair search limited to the first {MAX_FREE} free edges.")
    skipped = 0
    for item in free[:MAX_FREE]:
        try:
            points = item.edge.discretize(Number=SAMPLES)
            if len(points) != SAMPLES:
                skipped += 1
                continue
            samples.append((item, points, item.edge.isClosed()))
        except Exception:
            skipped += 1
    if skipped:
        warnings.append(f"{skipped} edges could not be sampled.")
    compared = failed = 0
    for (a, pa, closed_a), (b, pb, closed_b) in combinations(samples, 2):
        if a.faces == b.faces or closed_a != closed_b:
            continue
        if not closed_a and not any(
            (pa[0] - pb[i]).Length <= limit and (pa[-1] - pb[j]).Length <= limit
            for i, j in ((0, -1), (-1, 0))
        ):
            continue
        if compared >= MAX_COMPARISONS:
            warnings.append(f"Pair search stopped after {compared} comparisons.")
            break
        compared += 1
        worst = 0.0
        try:
            for points, target in ((pa, b.edge), (pb, a.edge)):
                for point in points:
                    distance = Part.Vertex(point).distToShape(target)[0]
                    if not math.isfinite(distance) or distance < 0:
                        raise ValueError("Undefined distance")
                    worst = max(worst, distance)
                    if worst > limit:
                        break
                if worst > limit:
                    break
        except Exception:
            failed += 1
            continue
        if worst <= limit:
            pairs.append(Pair(a, b, worst))
    if failed:
        warnings.append(f"{failed} pair measurements failed.")
    return tuple(sorted(pairs, key=lambda pair: pair.deviation, reverse=True)), tuple(warnings)


def inspect(faces, search_mm, sewing_mm=None):
    if not faces:
        raise ValueError("Select faces or surface objects.")
    if not math.isfinite(search_mm) or search_mm <= 0:
        raise ValueError("Search distance must be positive.")
    report = None
    if sewing_mm is None:
        shape = Part.makeCompound(faces)
    else:
        shape, report = sew_copy(faces, sewing_mm)
    surfaces = shape.Faces
    invalid = tuple(i for i, f in enumerate(surfaces, 1) if not f.isValid())
    shared, free, multiple = [], [], []
    neighbors = {i: set() for i in range(1, len(surfaces) + 1)}
    incidence = {}
    for i, face in enumerate(surfaces, 1):
        for edge in face.Edges:
            incidence.setdefault(edge.hashCode(), []).append((i, edge))
    for index, edge in enumerate(shape.Edges, 1):
        if edge.Degenerated:
            continue
        owners = tuple(sorted({i for i, other in incidence.get(edge.hashCode(), ())
                               if edge.isSame(other)}))
        if not owners:
            raise ValueError(f"Cannot identify the owner of E{index}.")
        item = Boundary(index, edge, owners)
        if len(owners) == 1:
            if not edge.isSeam(surfaces[owners[0] - 1]):
                free.append(item)
        else:
            (shared if len(owners) == 2 else multiple).append(item)
            for i in owners:
                neighbors[i].update(j for j in owners if j != i)
    groups = 0
    while neighbors:
        groups += 1
        pending = {next(iter(neighbors))}
        while pending:
            current = pending.pop()
            pending.update(j for j in neighbors.pop(current) if j in neighbors)
    pairs, warnings = _proximity(free, search_mm)
    return Inspection(len(surfaces), groups, invalid, tuple(shared), tuple(free),
                      tuple(multiple), pairs, warnings, report)
