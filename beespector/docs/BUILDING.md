# Building

Portable source requires Python 3 and PyQt6. Install `beespector/requirements.txt` in your preferred environment and run `python3 main.py`.

The Fedora AppImage helper is intentionally non-privileged. It never installs host packages or invokes elevation. It validates Fedora 43/44 and native x86_64/aarch64, creates an isolated venv, runs Beespector QA, freezes with the pinned requirements in `beespector/packaging/pyinstaller/build-requirements.txt`, validates Desktop/AppStream metadata, and smoke-tests the frozen/AppDir/final AppImage version.

`appimagetool` may be supplied through `APPIMAGETOOL_PATH`/`APPIMAGETOOL` or `PATH`; otherwise the builder uses a private user cache and downloads the official architecture-matched AppImage. Release builds may require a pinned `APPIMAGETOOL_SHA256`. Run `bash beespector/packaging/fedora/build-appimage.sh`.
