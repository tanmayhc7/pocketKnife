<p align="center">
  <img src="assets/banner.svg" width="100%" alt="pocketKnife: small, sharp Mac tools for everyday chores">
</p>

<p align="center">
  <img alt="macOS 11 or later" src="https://img.shields.io/badge/macOS-11%2B-1e1b4b?style=for-the-badge">
  <img alt="Apple Silicon and Intel" src="https://img.shields.io/badge/Apple%20Silicon%20%7C%20Intel-6d28d9?style=for-the-badge">
  <img alt="Nine tools" src="https://img.shields.io/badge/tools-9-db2777?style=for-the-badge">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-0f766e?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="#-the-toolbox">Toolbox</a> ·
  <a href="#-a-look-inside">Screens</a> ·
  <a href="#-get-started">Get started</a> ·
  <a href="#%EF%B8%8F-under-the-hood">Under the hood</a>
</p>

## 🧰 The toolbox

<table>
<tr>
<td align="center" width="33%">
<a href="mediafetch/"><img src="assets/icons/mediafetch.svg" width="64" alt=""><br><b>MediaFetch</b></a><br>
<sub>Download video and audio with yt-dlp</sub>
</td>
<td align="center" width="33%">
<a href="shrink/"><img src="assets/icons/shrink.svg" width="64" alt=""><br><b>Shrink</b></a><br>
<sub>Convert and compress video, audio and images</sub>
</td>
<td align="center" width="33%">
<a href="scribe/"><img src="assets/icons/scribe.svg" width="64" alt=""><br><b>Scribe</b></a><br>
<sub>Transcribe recordings offline</sub>
</td>
</tr>
<tr>
<td align="center" width="33%">
<a href="sweep/"><img src="assets/icons/sweep.svg" width="64" alt=""><br><b>Sweep</b></a><br>
<sub>Clear out build folders and caches</sub>
</td>
<td align="center" width="33%">
<a href="ports/"><img src="assets/icons/ports.svg" width="64" alt=""><br><b>Ports</b></a><br>
<sub>See what is on each port and stop it</sub>
</td>
<td align="center" width="33%">
<a href="reporadar/"><img src="assets/icons/reporadar.svg" width="64" alt=""><br><b>Repo Radar</b></a><br>
<sub>Find uncommitted or unpushed Git work</sub>
</td>
</tr>
<tr>
<td align="center" width="33%">
<a href="photoprep/"><img src="assets/icons/photoprep.svg" width="64" alt=""><br><b>Photo Prep</b></a><br>
<sub>Resize, rename and remove location</sub>
</td>
<td align="center" width="33%">
<a href="pdfkit/"><img src="assets/icons/pdfkit.svg" width="64" alt=""><br><b>PDF Kit</b></a><br>
<sub>Merge, split, reorder and compress PDFs</sub>
</td>
<td align="center" width="33%">
<a href="stems/"><img src="assets/icons/stems.svg" width="64" alt=""><br><b>Stem Splitter</b></a><br>
<sub>Separate vocals and instruments</sub>
</td>
</tr>
</table>

## 👀 A look inside

<sub>The app screens filled with made-up sample data, captured in a browser rather than in the Mac window.</sub>

<table>
<tr>
<td align="center" valign="top" width="50%">
<a href="shrink/"><img src="assets/screenshots/shrink.png" alt="Shrink screen"></a><br>
<b>Shrink</b>
</td>
<td align="center" valign="top" width="50%">
<a href="scribe/"><img src="assets/screenshots/scribe.png" alt="Scribe screen"></a><br>
<b>Scribe</b>
</td>
</tr>
<tr>
<td align="center" valign="top" width="50%">
<a href="sweep/"><img src="assets/screenshots/sweep.png" alt="Sweep screen"></a><br>
<b>Sweep</b>
</td>
<td align="center" valign="top" width="50%">
<a href="ports/"><img src="assets/screenshots/ports.png" alt="Ports screen"></a><br>
<b>Ports</b>
</td>
</tr>
<tr>
<td align="center" valign="top" width="50%">
<a href="reporadar/"><img src="assets/screenshots/reporadar.png" alt="Repo Radar screen"></a><br>
<b>Repo Radar</b>
</td>
<td align="center" valign="top" width="50%">
<a href="photoprep/"><img src="assets/screenshots/photoprep.png" alt="Photo Prep screen"></a><br>
<b>Photo Prep</b>
</td>
</tr>
<tr>
<td align="center" valign="top" width="50%">
<a href="pdfkit/"><img src="assets/screenshots/pdfkit.png" alt="PDF Kit screen"></a><br>
<b>PDF Kit</b>
</td>
<td align="center" valign="top" width="50%">
<a href="stems/"><img src="assets/screenshots/stems.png" alt="Stem Splitter screen"></a><br>
<b>Stem Splitter</b>
</td>
</tr>
</table>

<p align="center">
  <a href="mediafetch/"><img src="assets/screenshots/mediafetch.png" width="60%" alt="MediaFetch screen"></a><br>
  <b>MediaFetch</b>
</p>

## 🚀 Get started

You need a Mac with macOS 11 or later. Steps 1 and 2 happen in **Terminal** (press <kbd>⌘</kbd> <kbd>Space</kbd>, type `Terminal`, press <kbd>Return</kbd>).

### 1. Install Homebrew

Skip this if `brew --version` already works. This is the command from [brew.sh](https://brew.sh):

```sh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

It asks for your Mac password. When it finishes, run any "Next steps" commands it prints.

### 2. Install what the apps need

One script covers every tool and skips what you already have:

```sh
curl -fsSLO https://raw.githubusercontent.com/tanmayhc7/pocketKnife/main/setup.sh
bash setup.sh
```

| I want to… | Run |
| --- | --- |
| Set up only some tools | `bash setup.sh shrink pdfkit` |
| See what is missing, install nothing | `bash setup.sh --check` |
| List the tool names | `bash setup.sh --help` |

<details>
<summary><b>Prefer to install by hand?</b></summary>
<br>

| Tool | Command |
| --- | --- |
| **MediaFetch** | `brew install yt-dlp ffmpeg deno` |
| **Shrink** | `brew install python ffmpeg` |
| **Scribe** | `brew install python ffmpeg whisper-cpp` |
| **Sweep** | `brew install python` |
| **Ports** | `brew install python` |
| **Repo Radar** | `brew install python` |
| **Photo Prep** | `brew install python exiftool imagemagick` |
| **PDF Kit** | `brew install python qpdf ghostscript` |
| **Stem Splitter** | `brew install python python@3.12 pipx ffmpeg` then `pipx install --python "$(brew --prefix)/opt/python@3.12/bin/python3.12" demucs` |

</details>

### 3. Install an app

Download the ones you want, or see them all on the [release page](https://github.com/tanmayhc7/pocketKnife/releases/tag/tools-v1.0).

| App | Download |
| --- | --- |
| <img src="assets/icons/mediafetch.svg" width="20" alt=""> **MediaFetch** | [MediaFetch.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/MediaFetch.dmg) |
| <img src="assets/icons/shrink.svg" width="20" alt=""> **Shrink** | [Shrink.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/Shrink.dmg) |
| <img src="assets/icons/scribe.svg" width="20" alt=""> **Scribe** | [Scribe.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/Scribe.dmg) |
| <img src="assets/icons/sweep.svg" width="20" alt=""> **Sweep** | [Sweep.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/Sweep.dmg) |
| <img src="assets/icons/ports.svg" width="20" alt=""> **Ports** | [Ports.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/Ports.dmg) |
| <img src="assets/icons/reporadar.svg" width="20" alt=""> **Repo Radar** | [RepoRadar.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/RepoRadar.dmg) |
| <img src="assets/icons/photoprep.svg" width="20" alt=""> **Photo Prep** | [PhotoPrep.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/PhotoPrep.dmg) |
| <img src="assets/icons/pdfkit.svg" width="20" alt=""> **PDF Kit** | [PDFKit.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/PDFKit.dmg) |
| <img src="assets/icons/stems.svg" width="20" alt=""> **Stem Splitter** | [StemSplitter.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/StemSplitter.dmg) |

Open the DMG and drag the app to **Applications**.

### 4. Open it

The apps are signed ad hoc and not notarized, so macOS may block one the first time.
Go to **System Settings → Privacy & Security** and click **Open Anyway**.

### Good to know

- **Models:** in Scribe, click **Download model** before your first transcript. Stem Splitter downloads its model on the first split. Both need the internet that once.
- **"… is not installed":** run `bash setup.sh --check`, then `bash setup.sh`.
- **Updates:** `brew upgrade` updates what Homebrew installed, and `pipx upgrade demucs` updates Demucs.
- **Intel Macs:** current Demucs may not install, so Stem Splitter is only expected to work on Apple Silicon.
- **Removing an app:** drag it from Applications to the Trash.

## ⚙️ Under the hood

Apart from MediaFetch, each tool is one web page and one Python script inside the same small native window from [`shared/`](shared/).

```mermaid
flowchart LR
    A["index.html<br>the screen"] <--> B["shared/main.c<br>native Mac window"]
    B <--> C["backend.py<br>the work"]
    C --> D["ffmpeg · git · qpdf<br>and friends"]
```

<details>
<summary><b>Build a DMG yourself</b></summary>
<br>

The DMGs are cross-built on Linux. You need Python 3 with `ziglang`, `Pillow` and `cairosvg`,
`mkfs.hfsplus` (the `hfsprogs` package), [`rcodesign`](https://github.com/indygreg/apple-platform-rs),
`hfsplus` from [libdmg-hfsplus](https://github.com/planetbeing/libdmg-hfsplus) and
`dmg` from [fanquake/libdmg-hfsplus](https://github.com/fanquake/libdmg-hfsplus).

```sh
RCODESIGN=/path/to/rcodesign HFSPLUS=/path/to/hfsplus DMG=/path/to/dmg python3 shared/build.py shrink
```

The output is `shrink/build/Shrink.dmg`. MediaFetch has [its own build script](mediafetch/#build).
Each tool's `test.py` needs Playwright and the tool's own programs.

</details>
