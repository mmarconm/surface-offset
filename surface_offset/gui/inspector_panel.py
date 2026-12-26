"""Read-only topology and gap inspection."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtWidgets

from surface_offset.core.inspection import inspect, SAMPLES
from surface_offset.core.sewing import DEFAULT_TOLERANCE
from .stitch_preview import EdgeOverlay


FREE = (1.0, 0.18, 0.15)
SHARED = (0.12, 0.95, 0.70)
PAIR = (1.0, 0.66, 0.06)
MULTIPLE = (0.98, 0.3, 0.88)


def distance_box(value):
    field = QtWidgets.QDoubleSpinBox()
    field.setDecimals(8)
    field.setRange(1e-8, 1e6)
    field.setSuffix(" mm")
    field.setValue(value)
    field.setSingleStep(value)
    return field


def describe(result):
    lines = [
        f"{result.face_count} faces · {result.groups} connected group(s)",
        f"{len(result.shared)} shared · {len(result.free)} free · {len(result.pairs)} near pairs",
    ]
    if result.invalid:
        lines.append("Invalid faces: " + ", ".join(f"F{i}" for i in result.invalid))
    if result.multiple:
        lines.append(f"{len(result.multiple)} edges with more than two faces.")
    if result.sewing is not None:
        report = result.sewing
        if not report.valid:
            status = "Invalid result"
        elif report.inputs != report.outputs:
            status = "Face count changed"
        elif not report.single_shell:
            status = "Disconnected faces"
        else:
            status = "Closed shell" if report.closed else "Open shell"
        lines.append(f"Sewing preview · {status}")
    lines.extend(result.warnings)
    return "\n".join(lines)


def entries(result):
    paired = {item.index for p in result.pairs for item in (p.first, p.second)}
    for pair in result.pairs:
        a, b = pair.first, pair.second
        label = (f"Near · F{a.faces[0]}/E{a.index} ↔ F{b.faces[0]}/E{b.index}"
                 f" · ≈ {pair.deviation:.8f} mm")
        yield label, [(a.edge, PAIR), (b.edge, PAIR)]
    for items, name, color in ((result.multiple, "Multiple", MULTIPLE),
                               (result.free, "Free", FREE), (result.shared, "Shared", SHARED)):
        for item in items:
            if color == FREE and item.index in paired:
                continue
            owners = " / ".join(f"F{i}" for i in item.faces)
            yield f"{name} · E{item.index} · {owners}", [(item.edge, color)]


class InspectorPanel:
    def __init__(self, selection):
        self.selection = selection
        self.overlay = EdgeOverlay()
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle("Surface Inspector")
        self.form.destroyed.connect(self.overlay.clear)
        layout = QtWidgets.QVBoxLayout(self.form)
        self.info = QtWidgets.QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        fields = QtWidgets.QFormLayout()
        self.search = distance_box(0.01)
        self.search.setToolTip("Search for nearby free edges. Does not change geometry.")
        fields.addRow("Pair search", self.search)
        self.simulate = QtWidgets.QCheckBox("Simulate sewing")
        self.tolerance = distance_box(DEFAULT_TOLERANCE)
        self.tolerance.setEnabled(False)
        fields.addRow(self.simulate, self.tolerance)
        layout.addLayout(fields)
        self.button = QtWidgets.QPushButton("Inspect")
        layout.addWidget(self.button)
        self.status = QtWidgets.QLabel()
        self.status.setTextFormat(QtCore.Qt.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.rows = QtWidgets.QListWidget()
        self.rows.setMaximumHeight(200)
        self.rows.setWordWrap(True)
        layout.addWidget(self.rows)
        legend = QtWidgets.QLabel(
            "Mint · shared   Red · free   Amber · near pair   Pink · multiple\n"
            "Free edges can be intentional openings. F/E numbers belong to this inspection.\n"
            f"Near pairs show the largest sampled distance ({SAMPLES} points each way).")
        legend.setWordWrap(True)
        layout.addWidget(legend)
        self.simulate.toggled.connect(self.tolerance.setEnabled)
        self.simulate.toggled.connect(self.refresh)
        self.tolerance.valueChanged.connect(self.refresh)
        self.search.valueChanged.connect(self.refresh)
        self.button.clicked.connect(self.run)
        self.rows.currentRowChanged.connect(self.highlight)
        self.lines = []

    def getStandardButtons(self):
        return QtWidgets.QDialogButtonBox.Close

    def isAllowedAlterSelection(self):
        return True

    def refresh(self, *_):
        self.overlay.clear()
        self.rows.clear()
        self.lines = []
        self.status.clear()
        try:
            count = len(self.selection())
            self.info.setText(f"{count} faces selected" if count else
                              "Select surfaces with Ctrl or pick a whole object.")
            self.button.setEnabled(count >= (2 if self.simulate.isChecked() else 1))
            if count == 1 and self.simulate.isChecked():
                self.status.setText("Sewing requires at least two faces.")
        except Exception as error:
            self.info.setText(str(error))
            self.button.setEnabled(False)

    addSelection = removeSelection = clearSelection = setSelection = refresh

    def run(self):
        self.refresh()
        if not self.button.isEnabled():
            return
        try:
            mm = self.tolerance.value() if self.simulate.isChecked() else None
            result = inspect(self.selection(), self.search.value(), mm)
            self.status.setText(describe(result))
            items = list(entries(result))
            self.lines = [[line for _, lines in items for line in lines]]
            self.lines.extend(lines for _, lines in items)
            self.rows.addItem("Show all edges")
            for label, _ in items:
                self.rows.addItem(label)
            self.rows.setCurrentRow(0)
        except Exception as error:
            self.status.setText(str(error) or repr(error))

    def highlight(self, row):
        if 0 <= row < len(self.lines):
            try:
                self.selection()  # Guard against switching documents.
                skipped = self.overlay.show_lines(self.lines[row])
                if skipped:
                    App.Console.PrintWarning(f"Surface Inspector · {skipped} edges not drawn.\n")
            except Exception as error:
                self.status.setText(f"Overlay unavailable. {error}")

    def reject(self):
        Gui.Selection.removeObserver(self)
        self.overlay.clear()
        Gui.Control.closeDialog()
        return True
