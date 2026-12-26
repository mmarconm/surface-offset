import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtWidgets

from surface_offset.core.sewing import DEFAULT_TOLERANCE
from surface_offset.core.smart_stitch import analyze
from .stitch_preview import EdgeOverlay


def summary(report):
    if not report.valid:
        status = "Invalid result"
    elif report.inputs != report.outputs:
        status = "Face count changed"
    elif not report.single_shell:
        status = "Disconnected faces"
    else:
        status = "Closed shell" if report.closed else "Open shell"
    return (f"{status} · {report.outputs} faces · {report.shells} shell(s)"
            f"\n{report.free_edges} free edges")


class StitchPanel:
    def __init__(self, selection, run):
        self.selection = selection
        self.run = run
        self.overlay = EdgeOverlay()
        self.form = QtWidgets.QWidget()
        self.form.destroyed.connect(self.overlay.clear)
        self.form.setWindowTitle("Smart Stitch")
        layout = QtWidgets.QVBoxLayout(self.form)
        self.info = QtWidgets.QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.tolerance = QtWidgets.QDoubleSpinBox()
        self.tolerance.setDecimals(8)
        self.tolerance.setRange(1e-8, 1e6)
        self.tolerance.setSingleStep(DEFAULT_TOLERANCE)
        self.tolerance.setValue(DEFAULT_TOLERANCE)
        self.tolerance.setPrefix("Sewing  ")
        self.tolerance.setSuffix(" mm")
        layout.addWidget(self.tolerance)
        self.solid = QtWidgets.QCheckBox("Create solid")
        layout.addWidget(self.solid)
        self.cap = QtWidgets.QCheckBox()
        layout.addWidget(self.cap)
        self.preview_button = QtWidgets.QPushButton("Preview")
        layout.addWidget(self.preview_button)
        self.details = QtWidgets.QLabel()
        self.details.setWordWrap(True)
        self.details.setTextFormat(QtCore.Qt.PlainText)
        layout.addWidget(self.details)
        self.local = QtWidgets.QCheckBox()
        layout.addWidget(self.local)
        self.apply_button = QtWidgets.QPushButton("Apply")
        layout.addWidget(self.apply_button)
        self.preview_button.clicked.connect(self.preview)
        self.apply_button.clicked.connect(self.apply)
        self.tolerance.valueChanged.connect(self.refresh)
        self.solid.toggled.connect(self.invalidate)
        self.cap.toggled.connect(self.invalidate)
        self.local.toggled.connect(self.enable_apply)
        self.invalidate()

    def getStandardButtons(self):
        return QtWidgets.QDialogButtonBox.Cancel

    def isAllowedAlterSelection(self):
        return True

    def invalidate(self, *_):
        self.overlay.clear()
        self.result = None
        self.sources = ()
        self.local.setChecked(False)
        self.local.hide()
        self.apply_button.setEnabled(False)
        self.details.setText("Preview to check geometry and highlight free edges.")

    def refresh(self, *_):
        self.cap.setChecked(False)
        self.cap.hide()
        self.invalidate()
        try:
            count = len(self.selection())
            self.info.setText(f"{count} faces selected" if count >= 2 else
                              "Select 2 or more faces with Ctrl, or one object with multiple faces.")
            self.preview_button.setEnabled(count >= 2)
        except Exception as error:
            self.info.setText(str(error))
            self.preview_button.setEnabled(False)

    addSelection = removeSelection = clearSelection = setSelection = refresh

    def enable_apply(self, *_):
        ready = self.result is not None and (
            self.result.output is not None or (self.result.repair and self.local.isChecked()))
        self.apply_button.setEnabled(bool(ready))

    def preview(self):
        self.invalidate()
        try:
            self.sources = self.selection()
            rebuild = self.cap.isChecked()
            result = analyze(self.sources, self.tolerance.value(), rebuild, self.solid.isChecked())
            notes = [summary(result.report)]
            if result.edges:
                notes.append("Red · free edges in preview")
                ids = ", ".join(f"E{i}" for i, _ in result.edges[:12])
                notes.append(ids + (" …" if len(result.edges) > 12 else ""))
            if result.pairs:
                notes.append("Possible pairs · sampled deviation (mm)")
                notes.extend(f"E{i} / E{j}   ≈ {gap:.7g}" for i, j, gap in result.pairs)
            if len(result.edges) > 64:
                notes.append("Pair search limited to the first 64 edges.")
            if result.cap:
                self.cap.setText(result.cap)
                self.cap.show()
                notes.append("Mint · rebuilt rim" if rebuild else "Select the cap option and preview again.")
            if result.repair:
                i, old, new, _ = result.repair
                notes.append(f"Amber · Edge{i} has a curve-on-surface error.\n"
                             "Local adjustment passed BOP on a copy.")
                self.local.setText(f"Edge{i} · {old:.6g} → {new:.6g} mm")
                self.local.show()
            elif result.error:
                notes.append(result.error[:260])
            else:
                notes.append("Geometry check passed.")
            try:
                if self.overlay.show(result, rebuild):
                    notes.append("Some edges could not be drawn.")
            except Exception as error:
                notes.append(f"Overlay unavailable. {error}")
            self.details.setText("\n".join(notes))
            self.result = result
            self.enable_apply()
        except Exception as error:
            self.details.setText(str(error) or repr(error))

    def apply(self):
        if self.result is None:
            return
        try:
            shape = self.result.output
            if self.result.repair and self.local.isChecked():
                shape = self.result.repair[-1]
            if shape is None:
                return
            label = self.run(self.sources, shape, self.solid.isChecked())
        except Exception as error:
            self.invalidate()
            self.details.setText(str(error) or repr(error))
            return
        message = f"Smart Stitch — {label}"
        App.Console.PrintMessage(message + "\n")
        Gui.getMainWindow().statusBar().showMessage(message, 12000)
        self.reject()

    def reject(self):
        self.overlay.clear()
        Gui.Selection.removeObserver(self)
        Gui.Control.closeDialog()
        return True
