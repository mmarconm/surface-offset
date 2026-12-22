"""Single-operation task panels for the modeling commands."""

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtWidgets


HINTS = {
    "solid": "Select a closed shell in the tree. Orientation is corrected automatically.",
    "native": "Select connected faces, a shell or a solid. Open faces follow their normals.",
    "caps": "Pick one side face with two closed rims, each made of one edge. "
            "The new caps are approximate.",
    "normals": "Select a solid or closed shell. Pick planar faces to keep their planes, "
               "or edges for curves only.",
}


class ModelingPanel:
    def __init__(self, mode, title, selection, run):
        self.selection = selection
        self.run = run
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle(title)
        layout = QtWidgets.QVBoxLayout(self.form)
        self.label(layout).setText(HINTS[mode])
        self.info = self.label(layout)
        self.distance = self.direction = self.join = self.rebuild = None

        if mode != "solid":
            self.distance = QtWidgets.QDoubleSpinBox()
            self.distance.setDecimals(3)
            self.distance.setRange(0.01, 100.0)
            self.distance.setSingleStep(0.1)
            self.distance.setValue(1.2)
            self.distance.setPrefix("Offset   ")
            self.distance.setSuffix(" mm")
            self.distance.setToolTip("Distance in millimeters at the current model scale.")
            layout.addWidget(self.distance)
        if mode in ("native", "caps"):
            self.direction = QtWidgets.QComboBox()
            self.direction.addItems(["Inward / − normal", "Outward / + normal"])
            self.direction.setToolTip("Choose the side of the surface to offset.")
            layout.addWidget(self.direction)
        if mode == "native":
            self.join = QtWidgets.QComboBox()
            self.join.addItems(["Join · Arc", "Join · Intersection"])
            self.join.setToolTip("Round the join or extend neighboring faces until they meet.")
            layout.addWidget(self.join)
        if mode == "normals":
            self.rebuild = QtWidgets.QCheckBox("Rebuild inner surfaces and try to form a solid")
            self.rebuild.setChecked(True)
            self.rebuild.setToolTip("Clear to generate only the inner boundary curves.")
            layout.addWidget(self.rebuild)
        self.detailed = QtWidgets.QCheckBox("Check geometry (BOP · slower)")
        self.detailed.setToolTip("Check output faces for boolean errors before creating objects.")
        self.detailed.setChecked(mode == "caps")
        layout.addWidget(self.detailed)
        self.button = QtWidgets.QPushButton("Apply")
        layout.addWidget(self.button)
        self.button.clicked.connect(self.apply)

    @staticmethod
    def label(layout):
        widget = QtWidgets.QLabel()
        widget.setWordWrap(True)
        widget.setTextFormat(QtCore.Qt.PlainText)
        layout.addWidget(widget)
        return widget

    def refresh(self, *args):
        try:
            target = self.selection()
            self.info.setText(target.label)
            if self.rebuild is not None:
                self.rebuild.setVisible(not target.edges)
            self.button.setEnabled(True)
        except Exception as error:
            self.info.setText(str(error) or repr(error))
            self.button.setEnabled(False)

    addSelection = removeSelection = clearSelection = setSelection = refresh

    def apply(self):
        distance = self.distance.value() if self.distance is not None else 0
        if self.direction is not None and self.direction.currentIndex() == 0:
            distance = -distance
        join = self.join.currentIndex() * 2 if self.join is not None else 0
        rebuild = self.rebuild is not None and self.rebuild.isChecked()
        self.button.setEnabled(False)
        try:
            message, warnings = self.run(distance, join, rebuild, self.detailed.isChecked())
        except Exception as error:
            text = str(error) or repr(error)
            self.info.setText(text[:400])
            App.Console.PrintError(self.form.windowTitle() + " — " + text + "\n")
            self.button.setEnabled(True)
            return
        if warnings:
            text = "\n".join(warnings)
            App.Console.PrintWarning(text + "\n")
            QtWidgets.QMessageBox.warning(self.form, self.form.windowTitle(), text[:1200])
        Gui.getMainWindow().statusBar().showMessage(message, 12000)
        self.reject()

    def getStandardButtons(self):
        return QtWidgets.QDialogButtonBox.Cancel

    def isAllowedAlterSelection(self):
        return True

    def reject(self):
        Gui.Selection.removeObserver(self)
        Gui.Control.closeDialog()
        return True
