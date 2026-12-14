# Building

Portable source requires Python 3 and PyQt6. Install `beespector/requirements.txt` in your preferred environment and run `python3 main.py`.

## Distribution builds

AppImage and Windows executable builds are handled by the centralised build infrastructure, separately from Beespector source. The application retains its runtime requirements, source entrypoint, identity, Suite Pythoine manifest, assets and source QA.

## Source validation

```bash
bash beespector/qa/run-qa.sh
```
