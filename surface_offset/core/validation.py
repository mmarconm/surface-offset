from dataclasses import dataclass

import Part


@dataclass(frozen=True)
class Report:
    inputs: int
    outputs: int
    shells: int
    free_edges: int
    valid: bool
    single_shell: bool
    closed: bool

    @property
    def usable(self):
        return self.valid and self.single_shell and self.outputs == self.inputs


def boundaries(shape):
    for index, edge in enumerate(shape.Edges, 1):
        if edge.Degenerated:
            continue
        adjacent = shape.ancestorsOfType(edge, Part.Face)
        if len(adjacent) == 1 and not edge.isSeam(adjacent[0]):
            yield index, edge


def inspect_result(shape, inputs):
    shells = shape.Shells
    outputs = len(shape.Faces)
    single = len(shells) == 1 and len(shells[0].Faces) == outputs
    free_edges = sum(1 for _ in boundaries(shape))
    return Report(
        inputs, outputs, len(shells), free_edges,
        shape.isValid() and all(shell.isValid() for shell in shells),
        single, single and not free_edges and shells[0].isClosed(),
    )
