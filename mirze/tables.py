"""The word tables lie next to the model that was made with them: out/, or the folder of a model that is not installed yet."""
import json
import pathlib

FOLDER = pathlib.Path("out")


def use(folder):
    global FOLDER
    FOLDER = pathlib.Path(folder)


def table(name):
    return json.loads((FOLDER / name).read_text())
