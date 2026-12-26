# Submission pack

The documents that present the idea. Every number in them comes from the sources listed at the end of the idea document or from the project's own records in [docs/product/status.md](../docs/product/status.md).

| File | What it is | Use it when |
| --- | --- | --- |
| [Orvia-idea-document.pdf](Orvia-idea-document.pdf) | The full written idea, 15 pages | A form asks for a document |
| [Orvia-idea-submission.pptx](Orvia-idea-submission.pptx) and [PDF](Orvia-idea-submission.pdf) | 15 slides that explain themselves, with sources and speaker notes | A form asks for an idea presentation |
| [Orvia-pitch-deck.pptx](Orvia-pitch-deck.pptx) and [PDF](Orvia-pitch-deck.pdf) | 11 slides with speaker notes | Presenting to people |
| [project-page.md](project-page.md) and [project-story.md](project-story.md) | The name, pitch, story, tags and picture captions | Filling in an online project page |
| [architecture.png](architecture.png) | How a call moves through Twilio and Orvia | A form asks for a diagram |

## Rebuild

```
python submission/idea/build.py          the idea document
python submission/slides/build.py --pdf  both slide decks
```

The builds need Python with `python-pptx`, `lxml`, `pillow`, `pymupdf` and `playwright`, and Google Chrome. Printing the slides needs PowerPoint on Windows, which also puts the fonts inside the files.

The words of the document are in `idea/content.py`, and those of the slides in `slides/pitch.py` and `slides/submission.py`. The fonts are in `fonts/`. The photographs are in `photos/`, and [their credits](photos/CREDITS.md) must stay next to them.

## Before sending

- Push the repository first. The documents link to files in it, including the record of test results.
- Add team names to a copy if the form asks for them. They are left out of the files here.
- Check any page or slide limit and file size limit on the form.
- Run `python run.py test` again and update the test counts if they changed.
- The market figures, prices and the Indian phone route are estimates and plans, and are labelled that way. Keep the labels.
