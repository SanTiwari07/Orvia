"""Builds both slide decks as PowerPoint files with real, editable text, tables and charts.

    python submission/slides/build.py            builds the .pptx files
    python submission/slides/build.py --pdf      also puts the fonts inside them and prints them to PDF with PowerPoint (Windows)
"""
import ctypes
import subprocess
import sys

from pptx import Presentation

from kit import OUT
from pitch import pitch
from submission import submission

DECKS = {"Orvia-pitch-deck": pitch, "Orvia-idea-submission": submission}


def with_powerpoint(name: str) -> None:
    """PowerPoint opens the file, prints it, and saves it with its fonts inside."""
    source, inside, pdf = OUT / f"{name}.pptx", OUT / f"{name}.new.pptx", OUT / f"{name}.pdf"
    subprocess.run(["powershell", "-NoProfile", "-Command", f"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open('{source}', 0, 0, 0)
$deck.SaveAs('{pdf}', 32)
$deck.SaveAs('{inside}', 24, -1)
$deck.Close(); $app.Quit()"""], check=True)
    done = Presentation(inside)  # PowerPoint writes in the name of the person at the computer
    done.core_properties.author = done.core_properties.last_modified_by = "Orvia"
    done.save(source)
    inside.unlink()


def main() -> None:
    for name, make in DECKS.items():
        make().save(OUT / f"{name}.pptx")
        print(name, "built")
    if "--pdf" in sys.argv:
        for font in (OUT / "fonts").glob("*.ttf"):  # only until the computer restarts, nothing is installed
            ctypes.windll.gdi32.AddFontResourceW(str(font))
        for name in DECKS:
            with_powerpoint(name)
            print(name, "printed")


if __name__ == "__main__":
    main()
