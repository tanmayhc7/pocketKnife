<p align="center"><img src="../assets/icons/pdfkit.svg" width="96" alt=""></p>

<h1 align="center">PDF Kit</h1>

Merge, split, reorder, rotate and compress PDFs locally. Originals are never changed.

A preview shows the pages you will get before you run anything: the merged order, each split file, your
reordered pages or the rotation. Click a page to enlarge it.

When merging or reordering, drag pages in the preview to move them (with the keyboard, Tab to a page and press the arrow keys).
Merged pages can be mixed between files; when reordering, dragging changes only the file you drag in. The first 100 pages of each file have pictures.

```sh
brew install python qpdf ghostscript
```

Compressing rewrites the file with Ghostscript, which can drop form fields, bookmarks or signatures. Keep the original if those matter.

**Download:** [PDFKit.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/PDFKit.dmg)

Build: `python3 shared/build.py pdfkit`. Test: `python3 pdfkit/test.py`.
