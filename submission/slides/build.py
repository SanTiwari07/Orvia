"""Builds the slide decks as PowerPoint files with real, editable text, tables and charts.

    python submission/slides/build.py                  builds both .pptx files
    python submission/slides/build.py --pdf            also prints them to PDF with PowerPoint (Windows)
    python submission/slides/build.py idea --pdf       only the deck with this word in its name
"""
import ctypes
import subprocess
import sys

from pptx import Presentation

from kit import OUT
from pitch import pitch
from submission import submission

DECKS = {"Orvia-pitch-deck": pitch, "Orvia-idea-submission": submission}


def print_pdf(name: str) -> None:
    """For a deck in Arial, which every computer has. The .pptx stays as we built it."""
    subprocess.run(["powershell", "-NoProfile", "-Command", f"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open('{OUT / f"{name}.pptx"}', -1, 0, 0)
$deck.SaveAs('{OUT / f"{name}.pdf"}', 32)
$deck.Close(); if ($app.Presentations.Count -eq 0) {{ $app.Quit() }}"""], check=True)


def print_with_fonts(name: str) -> None:
    """For a deck in our own fonts. PowerPoint prints it and saves it with the fonts inside."""
    source, inside, pdf = OUT / f"{name}.pptx", OUT / f"{name}.new.pptx", OUT / f"{name}.pdf"
    subprocess.run(["powershell", "-NoProfile", "-Command", f"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open('{source}', 0, 0, 0)
$deck.SaveAs('{pdf}', 32)
$deck.SaveAs('{inside}', 24, -1)
$deck.Close(); if ($app.Presentations.Count -eq 0) {{ $app.Quit() }}"""], check=True)
    done = Presentation(inside)  # PowerPoint writes in the name of the person at the computer
    done.core_properties.author = done.core_properties.last_modified_by = "Orvia"
    done.save(source)
    inside.unlink()


def main() -> None:
    words = [word for word in sys.argv[1:] if not word.startswith("--")]
    decks = {name: make for name, make in DECKS.items() if all(word in name for word in words)}
    for name, make in decks.items():
        make().save(OUT / f"{name}.pptx")
        print(name, "built")
    if "--pdf" in sys.argv:
        for font in (OUT / "fonts").glob("*.ttf"):  # only until the computer restarts, nothing is installed
            ctypes.windll.gdi32.AddFontResourceW(str(font))
        for name in decks:
            (print_with_fonts if name == "Orvia-pitch-deck" else print_pdf)(name)
            print(name, "printed")


if __name__ == "__main__":
    main()
