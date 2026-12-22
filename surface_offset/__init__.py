from pathlib import Path


def icon_path(name):
    return str(Path(__file__).parent / "resources" / "icons" / (name + ".svg"))
