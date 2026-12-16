<p align="center"><img src="../assets/icons/sweep.svg" width="96" alt=""></p>

<h1 align="center">Sweep</h1>

Finds folders that can be recreated (`node_modules`, Python environments and caches, Rust and Next.js builds,
Xcode DerivedData) and moves the ones you pick to the Trash.

```sh
brew install python
```

Nothing is permanently deleted. Empty the Trash to free the space. Hidden folders, app bundles, and your Library
(apart from DerivedData) are not searched.

**Download:** [Sweep.dmg](https://github.com/tanmayhc7/pocketKnife/releases/download/tools-v1.0/Sweep.dmg)

Build: `python3 shared/build.py sweep`. Test: `python3 sweep/test.py`.
