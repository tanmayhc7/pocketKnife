<p align="center"><img src="../assets/icons/mediafetch.svg" width="96" alt=""></p>

<h1 align="center">MediaFetch</h1>

A small Mac app for downloading video and audio with [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Features

- Preview a link: title, length, thumbnail, available qualities and estimated sizes
- Clip a section by start and end time
- Download queue with cancel and retry
- Subtitles (optionally embedded) and saved presets
- History, with Show in Finder and Download again
- **Advanced Settings:** yt-dlp's command line options, grouped and searchable, with a live command preview
- Update yt-dlp from the app, and a notification when the queue finishes

## Install

1. Download `MediaFetch.dmg` from the [releases page](https://github.com/tanmayhc7/pocketKnife/releases).
2. Open it and drag **MediaFetch** to Applications.
3. Install the tools it drives:

   ```sh
   brew install yt-dlp ffmpeg deno
   ```

4. Open MediaFetch. The app is signed ad hoc and not notarized, so macOS may block it the first time:
   go to **System Settings → Privacy & Security** and click **Open Anyway**.

Requires macOS 11 or later (Apple Silicon or Intel).

## Layout

| Path | What it is |
| --- | --- |
| `src/main.c` | Native wrapper: a WKWebView window that runs yt-dlp |
| `src/index.html`, `src/app.js` | Interface |
| `src/options.js` | Generated from yt-dlp's option parser |
| `gen_options.py` | Regenerates `options.js` |
| `package.py` | Builds the universal app and the DMG |
| `tests/e2e.py` | Drives the interface against real yt-dlp with a local test video |

## Build

The DMG is cross-built on Linux. You need Python 3 with `ziglang` and `Pillow`,
`mkfs.hfsplus` (the `hfsprogs` package), [`rcodesign`](https://github.com/indygreg/apple-platform-rs),
`hfsplus` from [libdmg-hfsplus](https://github.com/planetbeing/libdmg-hfsplus) and
`dmg` from [fanquake/libdmg-hfsplus](https://github.com/fanquake/libdmg-hfsplus).

```sh
RCODESIGN=/path/to/rcodesign HFSPLUS=/path/to/hfsplus DMG=/path/to/dmg python3 package.py
```

The output is `build/MediaFetch.dmg`.

To refresh the options after a yt-dlp release: `pip install -U yt-dlp && python3 gen_options.py`.

## Test

Needs `yt-dlp`, `ffmpeg` and Playwright with Chromium.

```sh
python3 tests/e2e.py
```

The native wrapper is simulated in the test, so it does not cover the Mac-only parts.

Download only what you have the right to download.
