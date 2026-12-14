# PDF Kit

Merge, split, reorder, rotate and compress PDFs locally. Originals are never changed.

```sh
brew install python qpdf ghostscript
```

Compressing rewrites the file with Ghostscript, which can drop form fields, bookmarks or signatures. Keep the original if those matter.

Build: `python3 shared/build.py pdfkit`. Test: `python3 pdfkit/test.py`.
