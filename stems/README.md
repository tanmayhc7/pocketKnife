<p align="center"><img src="../assets/icons/stems.svg" width="96" alt=""></p>

<h1 align="center">Stem Splitter</h1>

Separates a song into vocals and a backing track, or vocals, drums, bass and other, using [Demucs](https://github.com/adefossez/demucs) on your Mac.

```sh
brew install python python@3.12 pipx ffmpeg
pipx install --python "$(brew --prefix)/opt/python@3.12/bin/python3.12" demucs
```

Demucs is given Python 3.12 because newer versions cannot build it yet.

The first run downloads the model. The app was tested with a stand-in that follows Demucs 4.1's command line and output layout, not with a real model.

**Download:** [StemSplitter.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/StemSplitter.dmg)

Build: `python3 shared/build.py stems`. Test: `python3 stems/test.py`.
