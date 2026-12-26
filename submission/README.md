# Submission pack

The documents that present the idea. Every number in them comes from the sources listed at the end of the idea document or from the project's own records in [docs/product/status.md](../docs/product/status.md).

| File | What it is | Use it when |
| --- | --- | --- |
| [Orvia-idea-document.pdf](Orvia-idea-document.pdf) | The full written idea, 16 pages | A form asks for a document |
| [Orvia-idea-submission.pptx](Orvia-idea-submission.pptx) and [PDF](Orvia-idea-submission.pdf) | 14 slides with tables, diagrams and speaker notes | A form asks for an idea presentation |
| [Orvia-pitch-deck.pptx](Orvia-pitch-deck.pptx) and [PDF](Orvia-pitch-deck.pdf) | 11 slides with speaker notes | Presenting to people |

## Rebuild

```
python submission/idea/build.py          the idea document
python submission/slides/build.py --pdf  both slide decks
```

The builds need Python with `python-pptx`, `lxml` and `playwright`, Google Chrome, and `npm install` run once in `web/` for the font. Printing the slides to PDF needs PowerPoint on Windows. The slide backgrounds are drawn with Blender by the scripts in `art/`.

## Before sending

- Push the repository first. The documents link to files in it, including the record of test results.
- Add team names to a copy if the form asks for them. They are left out of the files here.
- Check any page or slide limit and file size limit on the form.
- Run `python run.py test` again and update the test counts if they changed.
- The market figures, prices and the Indian phone route are estimates and plans, and are labelled that way. Keep the labels.
