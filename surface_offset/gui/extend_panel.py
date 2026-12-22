"""Capture the two faces independently, even when one hides the other."""

from PySide import QtCore, QtWidgets
import FreeCADGui as Gui


class ExtendPanel:
    def __init__(self, selection, measure, run):
        self.selection = selection
        self.measure = measure
        self.run = run
        self.refs = [None, None]
        self.gap = None
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle("Extend to Open")
        layout = QtWidgets.QVBoxLayout(self.form)
        self.label(layout, "Select a planar face, then click its button below. "
                           "You can hide or show objects between picks.")
        self.names = []
        for i, title in enumerate(("1   Set inner face", "2   Set outer face")):
            button = QtWidgets.QPushButton(title)
            button.clicked.connect(lambda checked=False, slot=i: self.capture(slot))
            layout.addWidget(button)
            self.names.append(self.label(layout, "No face selected"))

        self.overrun = QtWidgets.QDoubleSpinBox()
        self.overrun.setDecimals(3)
        self.overrun.setRange(0.001, 1000.0)
        self.overrun.setSingleStep(0.1)
        self.overrun.setValue(1.0)
        self.overrun.setPrefix("Overrun   ")
        self.overrun.setSuffix(" mm")
        self.overrun.setToolTip("Extra length beyond the outer face, not the wall thickness.")
        layout.addWidget(self.overrun)
        self.summary = self.label(layout, "")
        self.detailed = QtWidgets.QCheckBox("Check geometry (BOP · slower)")
        self.detailed.setToolTip("Check the extended cutter for boolean errors.")
        layout.addWidget(self.detailed)
        self.label(layout, "Creates an Extended Cutter. Finish with Part → Cut.")
        self.apply_button = QtWidgets.QPushButton("Apply")
        layout.addWidget(self.apply_button)
        self.apply_button.clicked.connect(self.apply)
        self.overrun.valueChanged.connect(self.update_distance)
        self.apply_button.setEnabled(False)
        try:
            selected = selection()
            if len(selected) > 2:
                raise ValueError("Select at most two faces.")
            self.refs[:len(selected)] = selected
            self.refresh()
        except Exception as error:
            self.summary.setText(str(error))

    @staticmethod
    def label(layout, text):
        label = QtWidgets.QLabel(text)
        label.setTextFormat(QtCore.Qt.PlainText)
        label.setWordWrap(True)
        layout.addWidget(label)
        return label

    def capture(self, slot):
        try:
            selected = self.selection()
            if len(selected) != 1:
                raise ValueError("Select just one face for this button.")
            self.refs[slot] = selected[0]
            self.refresh()
        except Exception as error:
            self.gap = None
            self.apply_button.setEnabled(False)
            self.summary.setText(str(error))

    def refresh(self):
        self.gap = None
        self.apply_button.setEnabled(False)
        for label, ref in zip(self.names, self.refs):
            label.setText(ref.label if ref else "No face selected")
        if all(self.refs):
            self.gap = self.measure(*self.refs)
            self.apply_button.setEnabled(True)
        self.update_distance()

    def update_distance(self, *args):
        if self.gap is None:
            self.summary.setText("Choose the two parallel faces.")
        else:
            total = self.gap + self.overrun.value()
            self.summary.setText(f"Gap {self.gap:.3f} mm · Total extension {total:.3f} mm")

    def apply(self):
        self.apply_button.setEnabled(False)
        try:
            self.run(*self.refs, self.overrun.value(), self.detailed.isChecked())
        except Exception as error:
            self.summary.setText(str(error) or repr(error))
            self.apply_button.setEnabled(True)
            return
        Gui.getMainWindow().statusBar().showMessage(
            "Extended Cutter created. For Part Cut, select the exterior first, then the cutter.", 12000)
        self.reject()

    def getStandardButtons(self):
        return QtWidgets.QDialogButtonBox.Cancel

    def isAllowedAlterSelection(self):
        return True

    def reject(self):
        Gui.Control.closeDialog()
        return True
