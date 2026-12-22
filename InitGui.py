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

        commands = {
            COMMAND: StitchCommand(),
            "SurfaceOffset_MakeSolid": ModelingCommand("solid"),
            "SurfaceOffset_Offset": ModelingCommand("native"),
            "SurfaceOffset_Normals": ModelingCommand("normals"),
            "SurfaceOffset_EndCaps": ModelingCommand("caps"),
            "SurfaceOffset_ExtendToOpen": ExtendCommand(),
        }
        for name, command in commands.items():
            Gui.addCommand(name, command)
        self.appendToolbar("Surface Offset", list(commands))

    def GetClassName(self):
        return "Gui::PythonWorkbench"


# FreeCAD executes InitGui.py with separate local and global namespaces.
SurfaceOffsetWorkbench.Icon = icon_path("workbench")
Gui.addWorkbench(SurfaceOffsetWorkbench())
