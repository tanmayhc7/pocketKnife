# pocketKnife

Small, useful personal tools for the Mac. Each one lives in its own folder with its own README.

| Tool | What it does | Needs (`brew install …`) |
| --- | --- | --- |
| [MediaFetch](mediafetch/) | Download video and audio with yt-dlp | `yt-dlp ffmpeg deno` |
| [Shrink](shrink/) | Convert and compress video, audio and images | `python ffmpeg` |
| [Scribe](scribe/) | Transcribe audio and video offline | `python ffmpeg whisper-cpp` |
| [Sweep](sweep/) | Find build folders and caches, move them to the Trash | `python` |
| [Ports](ports/) | See what is listening on each port and stop it | `python` |
| [Repo Radar](reporadar/) | Find uncommitted or unpushed Git work | `python` |
| [Photo Prep](photoprep/) | Resize, rename and remove location from photos | `python exiftool imagemagick` |
| [PDF Kit](pdfkit/) | Merge, split, reorder, rotate and compress PDFs | `python qpdf ghostscript` |
| [Stem Splitter](stems/) | Separate vocals and instruments | `python pipx ffmpeg`, then `pipx install demucs` |

The apps are signed ad hoc and not notarized, so macOS may block one the first time:
go to **System Settings → Privacy & Security** and click **Open Anyway**.

## How the tools are built

Apart from MediaFetch, each tool is a web page (`index.html`) and a Python script (`backend.py`)
inside the same small native window in [`shared/`](shared/).

The DMGs are cross-built on Linux. You need Python 3 with `ziglang` and `Pillow`,
`mkfs.hfsplus` (the `hfsprogs` package), [`rcodesign`](https://github.com/indygreg/apple-platform-rs),
`hfsplus` from [libdmg-hfsplus](https://github.com/planetbeing/libdmg-hfsplus) and
`dmg` from [fanquake/libdmg-hfsplus](https://github.com/fanquake/libdmg-hfsplus).

```sh
RCODESIGN=/path/to/rcodesign HFSPLUS=/path/to/hfsplus DMG=/path/to/dmg python3 shared/build.py shrink
```

The output is `shrink/build/Shrink.dmg`. Each tool's `test.py` needs Playwright and the tool's own programs.
