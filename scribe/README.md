<p align="center"><img src="../assets/icons/scribe.svg" width="96" alt=""></p>

<h1 align="center">Scribe</h1>

Turns audio and video into a `.txt` transcript and `.srt` subtitles beside the original, offline, with
[whisper.cpp](https://github.com/ggml-org/whisper.cpp).

```sh
brew install python ffmpeg whisper-cpp
```

The first time you use a model, the app downloads it from Hugging Face into
`~/Library/Application Support/Scribe` (about 75 MB for tiny up to 1.5 GB for medium). Your recordings stay on your Mac.

**Download:** [Scribe.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/Scribe.dmg)

Build: `python3 shared/build.py scribe`. Test: `PK_TEST_MODEL=/path/to/ggml-model.bin python3 scribe/test.py`.
