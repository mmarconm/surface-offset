import FreeCADGui as Gui
from surface_offset import icon_path


class SurfaceOffsetWorkbench(Workbench):
    MenuText = "Surface Offset"
    ToolTip = "Tools for surface modeling"

    def Initialize(self):
        import FreeCADGui as Gui
        from surface_offset.commands.stitch import COMMAND, StitchCommand
        from surface_offset.commands.modeling import ModelingCommand
        from surface_offset.commands.extend import ExtendCommand
        from surface_offset.commands.inspector import InspectorCommand

        commands = {
            COMMAND: StitchCommand(),
            "SurfaceOffset_MakeSolid": ModelingCommand("solid"),
            "SurfaceOffset_Offset": ModelingCommand("native"),
            "SurfaceOffset_Normals": ModelingCommand("normals"),
            "SurfaceOffset_EndCaps": ModelingCommand("caps"),
            "SurfaceOffset_ExtendToOpen": ExtendCommand(),
            "SurfaceOffset_Inspector": InspectorCommand(),
        }
        for name, command in commands.items():
            Gui.addCommand(name, command)
        self.appendToolbar("Surface Offset", list(commands))

    def Activated(self):
        from PySide import QtCore
        from surface_offset.gui.hover_help import attach

        # Wait for FreeCAD to finish constructing the toolbar.
        QtCore.QTimer.singleShot(0, attach)

    def Deactivated(self):
        from surface_offset.gui.hover_help import detach

        detach()

    def GetClassName(self):
        return "Gui::PythonWorkbench"


# FreeCAD executes InitGui.py with separate local and global namespaces.
SurfaceOffsetWorkbench.Icon = icon_path("workbench")
Gui.addWorkbench(SurfaceOffsetWorkbench())
