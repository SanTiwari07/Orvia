# Submission pack

The documents that present the idea. Every number in them comes from the sources listed at the end of the idea document or from the project's own records in [docs/product/status.md](../docs/product/status.md).

| File | What it is | Use it when |
| --- | --- | --- |
| [Orvia-idea-document.docx](Orvia-idea-document.docx) and [PDF](Orvia-idea-document.pdf) | The full written idea for every kind of service business, 12 pages | A form asks for a document |
| [Orvia-idea-submission.pptx](Orvia-idea-submission.pptx) and [PDF](Orvia-idea-submission.pdf) | The same idea on 17 slides, with tables, diagrams, charts, sources and speaker notes | A form asks for an idea presentation |
| [Orvia-pitch-deck.pptx](Orvia-pitch-deck.pptx) and [PDF](Orvia-pitch-deck.pdf) | 11 slides with speaker notes, told through one example, a salon | Presenting to people |
| [project-page.md](project-page.md) and [project-story.md](project-story.md) | The name, pitch, story, tags and picture captions | Filling in an online project page |
| [architecture.png](architecture.png) | How a call moves through Twilio and Orvia | A form asks for a diagram |

## Rebuild

```
python submission/idea/build.py          the idea document, as Word and PDF
python submission/slides/build.py --pdf  both slide decks (add "idea" or "pitch" for one)
```

The builds need Python with `python-docx`, `python-pptx`, `lxml`, `pillow`, `pymupdf` and `playwright`, and Google Chrome. The document needs Word on Windows and printing the slides needs PowerPoint. The document and the pitch deck have their fonts inside. The idea slides use Arial.

The words of the document are in `idea/content.py`, its drawings in `idea/figures.py`, and the words of the slides in `slides/pitch.py` and `slides/submission.py`. The panels, tables and arrows of the idea slides are in `slides/panels.py`, and their icons, from Lucide under the ISC licence, in `slides/icons.json`. The calls and check counts in the document come from `idea/trades.py`, which plays ten made-up businesses through the server code. Run it with the server's Python packages after changing the engine. The fonts are in `fonts/`. The photographs are in `photos/`, and [their credits](photos/CREDITS.md) must stay next to them.

## Before sending

- Push the repository first. The documents link to files in it, including the record of test results.
- Add team names to a copy if the form asks for them. They are left out of the files here.
- Check any page or slide limit and file size limit on the form.
- Run `python run.py test` again and update the test counts if they changed.
- The market figures, prices and the Indian phone route are estimates and plans, and are labelled that way. Keep the labels.
