"""Transient, unpickable boundary lines in the active FreeCAD view."""
import FreeCADGui as Gui
from pivy import coin


class EdgeOverlay:
    def __init__(self):
        self.root = self.node = None

    def clear(self, *_):
        if self.root is not None:
            try:
                if self.root.findChild(self.node) >= 0:
                    self.root.removeChild(self.node)
            finally:
                self.root = self.node = None

    def show(self, preview, rebuilt):
        lines = [(edge, (1.0, 0.12, 0.10)) for _, edge in preview.edges]
        if rebuilt:
            lines.extend((edge, (0.1, 0.95, 0.8)) for edge in preview.rim)
        if preview.repair:
            index, _, _, candidate = preview.repair
            lines.append((candidate.Edges[index - 1], (1.0, 0.65, 0.1)))
        if not lines and preview.output is not None:
            lines.extend((e, (0.1, 0.95, 0.8)) for e in preview.output.Edges
                         if not e.Degenerated)
        return self.show_lines(lines)

    def show_lines(self, lines):
        self.clear()
        if not lines:
            return
        group = coin.SoSeparator()
        pick = coin.SoPickStyle()
        pick.style = coin.SoPickStyle.UNPICKABLE
        group.addChild(pick)
        depth = coin.SoDepthBuffer()
        depth.function = coin.SoDepthBuffer.ALWAYS
        depth.getField("write").setValue(False)
        group.addChild(depth)
        style = coin.SoDrawStyle()
        style.lineWidth = 4
        group.addChild(style)
        skipped = 0
        for edge, color in lines:
            try:
                points = edge.discretize(Number=65)
                coords = coin.SoCoordinate3()
                coords.point.setValues(0, len(points), [(p.x, p.y, p.z) for p in points])
            except Exception:
                skipped += 1
                continue
            paint = coin.SoBaseColor()
            paint.rgb.setValue(*color)
            line = coin.SoLineSet()
            line.numVertices.setValue(len(points))
            for node in (paint, coords, line):
                group.addChild(node)
        self.root = Gui.activeDocument().activeView().getSceneGraph()
        self.node = group
        self.root.addChild(group)
        return skipped
