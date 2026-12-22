"""Shared task panel for Offset and Make Solid."""

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtWidgets


class ModelingPanel:
    def __init__(self, solid, selection, run):
        self.selection = selection
        self.run = run
        self.solid = solid
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle("Make Solid" if solid else "Offset")
        layout = QtWidgets.QVBoxLayout(self.form)
        self.method = QtWidgets.QComboBox()
        self.method.addItems(["Native · OpenCASCADE", "Native · Rebuild end caps",
                              "Normals · V4.2"])
        self.method.setVisible(not solid)
        layout.addWidget(self.method)
        self.hint = self.label(layout)
        self.info = self.label(layout)
        self.distance = QtWidgets.QDoubleSpinBox()
        self.distance.setDecimals(3)
        self.distance.setRange(0.01, 100.0)
        self.distance.setSingleStep(0.1)
        self.distance.setValue(1.2)
        self.distance.setPrefix("Offset   ")
        self.distance.setSuffix(" mm")
        self.distance.setVisible(not solid)
        layout.addWidget(self.distance)
        self.direction = QtWidgets.QComboBox()
        self.direction.addItems(["Inward / − normal", "Outward / + normal"])
        layout.addWidget(self.direction)
        self.join = QtWidgets.QComboBox()
        self.join.addItems(["Join · Arc", "Join · Intersection"])
        layout.addWidget(self.join)
        self.rebuild = QtWidgets.QCheckBox("Build inner surfaces and try solid")
        self.rebuild.setChecked(True)
        layout.addWidget(self.rebuild)
        self.detailed = QtWidgets.QCheckBox("Check geometry (BOP · slower)")
        self.detailed.setToolTip("Checks output faces for boolean errors before saving.")
        layout.addWidget(self.detailed)
        self.button = QtWidgets.QPushButton("Apply")
        layout.addWidget(self.button)
        self.button.clicked.connect(self.apply)
        self.method.currentIndexChanged.connect(self.change_method)
        self.change_method()

    @staticmethod
    def label(layout):
        widget = QtWidgets.QLabel()
        widget.setWordWrap(True)
        widget.setTextFormat(QtCore.Qt.PlainText)
        layout.addWidget(widget)
        return widget

    def change_method(self, *args):
        self.mode = "solid" if self.solid else ("native", "caps", "normals")[self.method.currentIndex()]
        self.hint.setText({
            "solid": "Select a closed shell. Inverted volume is corrected automatically.",
            "native": "Select faces, a shell or a solid. Open surfaces follow their normals.",
            "caps": "Select one lateral face with two closed rims. New caps are approximate. "
                    "Check clearance before Cut.",
            "normals": "Select a solid or closed shell. Select planar faces to keep their "
                       "planes, or edges for curves only.",
        }[self.mode])
        self.direction.setVisible(self.mode in ("native", "caps"))
        self.join.setVisible(self.mode == "native")
        self.rebuild.setVisible(self.mode == "normals")
        self.detailed.setChecked(self.mode == "caps")
        self.refresh()

    def refresh(self, *args):
        try:
            target = self.selection(self.mode)
            self.info.setText(target.label)
            self.rebuild.setEnabled(not target.edges)
            self.button.setEnabled(True)
        except Exception as error:
            self.info.setText(str(error) or repr(error))
            self.button.setEnabled(False)

    addSelection = removeSelection = clearSelection = setSelection = refresh

    def apply(self):
        distance = self.distance.value()
        if self.mode in ("native", "caps") and self.direction.currentIndex() == 0:
            distance = -distance
        self.button.setEnabled(False)
        try:
            message, warnings = self.run(self.mode, distance, self.join.currentIndex() * 2,
                                         self.rebuild.isChecked(), self.detailed.isChecked())
        except Exception as error:
            text = str(error) or repr(error)
            self.info.setText(text[:400])
            App.Console.PrintError("Surface Offset — " + text + "\n")
            self.button.setEnabled(True)
            return
        if warnings:
            text = "\n".join(warnings)
            App.Console.PrintWarning(text + "\n")
            QtWidgets.QMessageBox.warning(self.form, "Offset · Check result", text[:1200])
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
