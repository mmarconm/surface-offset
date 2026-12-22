"""Resolve selection paths from their root so parent placements are included."""

import re

import Part


def collect_faces(references):
    """Resolve (root object, subname) pairs, sharing topology per object path."""
    sources = {}
    faces = []
    for root, name in references:
        prefix, dot, element = name.rpartition(".")
        path = prefix + dot
        if element and not re.fullmatch(r"Face[1-9][0-9]*", element):
            raise ValueError("Select faces or whole objects only.")

        key = (root.Name, path)
        if key not in sources:
            shape = Part.getShape(root, path, transform=True)
            if shape.isNull() or not shape.Faces:
                raise ValueError(f"{root.Label} has no faces.")
            sources[key] = shape.Faces

        source = sources[key]
        if element:
            index = int(element[4:]) - 1
            if index >= len(source):
                raise ValueError(f"Missing {name}. Select the faces again.")
            selected = [source[index]]
        else:
            selected = source
        for face in selected:
            if not any(face.isSame(other) for other in faces):
                faces.append(face)
    return faces
