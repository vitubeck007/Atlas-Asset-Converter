"""Check the private interpreter and native extensions before committing files."""
import sqlite3
import sys
import tkinter

import numpy
from PIL import Image, features, __version__ as pillow_version

if sys.version_info[:3] != (3, 14, 11) or numpy.__version__ != "2.3.5" or pillow_version != "13.0.0":
    raise RuntimeError("Unexpected dependency version")
if not features.check("webp") or not features.check("jpg"):
    raise RuntimeError("Missing image codec")
tkinter.Tcl().eval("info patchlevel")
with sqlite3.connect(":memory:") as connection:
    connection.execute("SELECT 1")
numpy.asarray(Image.new("RGBA", (8, 8))).sum()
