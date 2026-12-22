import FreeCADGui as Gui
from surface_offset import icon_path


class SurfaceOffsetWorkbench(Workbench):
    MenuText = "Surface Offset"
    ToolTip = "Tools for surface modeling"

    def Initialize(self):
        import FreeCADGui as Gui
        from surface_offset.commands.stitch import COMMAND, StitchCommand
        from surface_offset.commands.modeling import ModelingCommand

        Gui.addCommand(COMMAND, StitchCommand())
        Gui.addCommand("SurfaceOffset_Offset", ModelingCommand())
        Gui.addCommand("SurfaceOffset_MakeSolid", ModelingCommand(solid=True))
        self.appendToolbar("Surface Offset", [
            "SurfaceOffset_Offset", COMMAND, "SurfaceOffset_MakeSolid"
        ])

    def GetClassName(self):
        return "Gui::PythonWorkbench"


# FreeCAD executes InitGui.py with separate local and global namespaces.
SurfaceOffsetWorkbench.Icon = icon_path("workbench")
Gui.addWorkbench(SurfaceOffsetWorkbench())
