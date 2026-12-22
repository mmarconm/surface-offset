import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtWidgets

from surface_offset.core.sewing import DEFAULT_TOLERANCE


def summary(report):
    if not report.valid:
        status = "Invalid result"
    elif report.inputs != report.outputs:
        status = "Face count changed"
    elif not report.single_shell:
        status = "Disconnected faces"
    else:
        status = "Closed shell" if report.closed else "Open shell"
    closed = ("yes" if report.closed else "no") if report.single_shell else "n/a"
    return (
        f"{status} · Faces {report.inputs} → {report.outputs} · Shells {report.shells}"
        f" · Free edges {report.free_edges} · Valid {'yes' if report.valid else 'no'}"
        f" · Closed {closed}"
    )


class StitchPanel:
    def __init__(self, selection, run):
        self.selection = selection
        self.run = run
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle("Stitch Surfaces")
        layout = QtWidgets.QFormLayout(self.form)
        self.info = QtWidgets.QLabel()
        self.info.setTextFormat(QtCore.Qt.PlainText)
        self.info.setWordWrap(True)
        layout.addRow(self.info)
        self.tolerance = QtWidgets.QDoubleSpinBox()
        self.tolerance.setDecimals(8)
        self.tolerance.setRange(1e-8, 1e6)
        self.tolerance.setSingleStep(DEFAULT_TOLERANCE)
        self.tolerance.setValue(DEFAULT_TOLERANCE)
        self.tolerance.setSuffix(" mm")
        self.tolerance.setToolTip("Maximum gap to consider when joining edges, in millimeters.")
        layout.addRow("Tolerance", self.tolerance)
        self.apply_button = QtWidgets.QPushButton("Apply")
        self.apply_button.clicked.connect(self.apply)
        layout.addRow(self.apply_button)

    def getStandardButtons(self):
        return QtWidgets.QDialogButtonBox.Cancel

    def isAllowedAlterSelection(self):
        return True

    def refresh(self, *args):
        try:
            count = len(self.selection())
            self.info.setText(
                f"{count} faces selected" if count >= 2
                else "Select at least two faces or objects with faces (Ctrl)."
            )
            self.apply_button.setEnabled(count >= 2)
        except Exception as error:
            self.info.setText(str(error))
            self.apply_button.setEnabled(False)

    addSelection = removeSelection = clearSelection = setSelection = refresh

    def apply(self):
        try:
            report = self.run(self.tolerance.value())
        except Exception as error:
            self.info.setText(str(error) or repr(error))
            return
        message = summary(report)
        if not report.usable:
            self.info.setText(message + "\nNo object created.")
            return
        App.Console.PrintMessage("Stitch Surfaces — " + message + "\n")
        Gui.getMainWindow().statusBar().showMessage(message, 12000)
        self.reject()

    def reject(self):
        Gui.Selection.removeObserver(self)
        Gui.Control.closeDialog()
        return True
