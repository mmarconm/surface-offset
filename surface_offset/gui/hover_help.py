"""Offline hover demos scoped to the Surface Offset toolbar."""

from pathlib import Path

import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets


HELP_DIR = Path(__file__).resolve().parents[1] / "resources" / "help"
DEMOS = {
    "SurfaceOffset_Inspector": ("inspector", "Inspect shared and free edges. Nearby pairs are estimates. No objects are created."),
    "SurfaceOffset_Stitch": ("stitch", "Select two or more faces. Preview red boundaries and review repairs before Apply."),
    "SurfaceOffset_MakeSolid": ("solid", "Select one closed shell. Open shells cannot form solids."),
    "SurfaceOffset_Offset": ("offset", "Select faces, a shell or a solid. Direction follows the surface normals."),
    "SurfaceOffset_Normals": ("normals", "Choose planar faces on a solid or closed shell to preserve their planes. Select edges for curves only."),
    "SurfaceOffset_EndCaps": ("caps", "Each closed rim must be a single edge. The rebuilt caps are approximate."),
    "SurfaceOffset_ExtendToOpen": ("extend", "Creates an Extended Cutter. Run Part → Cut separately."),
}
DELAY_MS = 800
_active = {}


class HoverHelp(QtCore.QObject):
    def __init__(self, button, action, path, note):
        super().__init__(button)
        self.button = button
        self.title = action.text().replace("&", "")
        self.path = path
        self.note = note
        key = action.objectName()
        self.forget = lambda *_: _active.pop(key, None)
        button.destroyed.connect(self.forget)
        self.card = None
        self.timer = QtCore.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.show_card)
        button.installEventFilter(self)

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind == QtCore.QEvent.Enter and watched.isEnabled():
            self.timer.start(DELAY_MS)
        elif kind in (QtCore.QEvent.Leave, QtCore.QEvent.Hide,
                      QtCore.QEvent.MouseButtonPress, QtCore.QEvent.EnabledChange,
                      QtCore.QEvent.WindowDeactivate):
            self.dismiss()
        elif kind == QtCore.QEvent.ToolTip and self.card and self.card.isVisible():
            # Keep the normal FreeCAD tooltip if playback is unavailable.
            return True
        return False

    def create_card(self):
        card = QtWidgets.QFrame(self.button, QtCore.Qt.ToolTip)
        card.setObjectName("SurfaceOffsetHoverHelp")
        card.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
        card.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        card.setFocusPolicy(QtCore.Qt.NoFocus)
        card.setFrameShape(QtWidgets.QFrame.StyledPanel)
        layout = QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(9, 8, 9, 9)
        layout.setSpacing(6)
        title = QtWidgets.QLabel(self.title)
        font = title.font()
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        image = QtWidgets.QLabel()
        image.setFixedSize(360, 230)
        movie = QtGui.QMovie(str(self.path))
        movie.setParent(card)
        if not movie.isValid():
            card.deleteLater()
            return
        image.setMovie(movie)
        layout.addWidget(image)
        note = QtWidgets.QLabel(self.note)
        note.setFixedWidth(360)
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.setSizeConstraint(QtWidgets.QLayout.SetFixedSize)
        self.card = card
        self.movie = movie

    def show_card(self):
        if not self.button.isVisible() or not self.button.isEnabled():
            return
        if self.card is None:
            self.create_card()
        if self.card is None:
            return
        QtWidgets.QToolTip.hideText()
        self.card.adjustSize()
        screen = self.button.screen().availableGeometry()
        pos = self.button.mapToGlobal(QtCore.QPoint(0, 0))
        w, h = self.card.width(), self.card.height()
        x = max(screen.left(), min(pos.x(), screen.right() - w + 1))
        y = pos.y() + self.button.height() + 6
        if y + h > screen.bottom() + 1:
            y = pos.y() - h - 6
        self.card.move(x, max(screen.top(), y))
        self.movie.start()
        self.card.show()

    def dismiss(self):
        self.timer.stop()
        if self.card:
            self.movie.stop()
            self.card.hide()
            self.card.deleteLater()
            self.card = self.movie = None

    def disconnect_button(self):
        self.dismiss()
        self.button.removeEventFilter(self)
        self.button.destroyed.disconnect(self.forget)
        self.deleteLater()


def attach():
    if Gui.activeWorkbench().name() != "SurfaceOffsetWorkbench":
        return
    bar = Gui.getMainWindow().findChild(QtWidgets.QToolBar, "Surface Offset")
    if bar is None:
        return
    for action in bar.actions():
        key = action.objectName()
        if key not in DEMOS:
            continue
        stem, note = DEMOS[key]
        path = HELP_DIR / (stem + ".gif")
        button = bar.widgetForAction(action)
        if button is None or not path.is_file():
            continue
        previous = _active.get(key)
        if previous is not None:
            if previous.button == button:
                continue
            previous.disconnect_button()
        _active[key] = HoverHelp(button, action, path, note)


def detach():
    for handler in list(_active.values()):
        handler.disconnect_button()
    _active.clear()
