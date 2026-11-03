<p align="center">
  <a href="https://github.com/brunonlinespace/beespector">
    <img
      src="beespector/assets/icons/beespector.png"
      alt="Beespector"
      width="256"
    >
  </a>
</p>

# Beespector

**Friendly. Fast. Focused.**

Beespector is a strictly read-only binary, hexadecimal, metadata, and file-comparison inspector built for direct examination of ordinary files. It combines a virtualized Hex/ASCII viewer, bounded analysis tools, file-signature knowledge, metadata inspection, and exact two-file comparison without exposing the inspected files through an editing or write-back path.

Current release: **0.0.4**

Repository: <https://github.com/brunonlinespace/beespector>

## What Beespector is

Beespector is designed for people who need to inspect what a file contains without turning the inspection tool into an editor. Regular files are opened through a read-only byte source, displayed as offsets, hexadecimal bytes, and optional ASCII, and can be searched, analysed, identified, compared, and exported from without modifying the original source.

Mainline Beespector also provides a deliberate two-file comparison workflow. Primary and Compared files remain separate read-only sources with their own controls, searches, dialogs, selections, and navigation state. Comparison is exact-offset based and never becomes a merge or write-back operation.

## Highlights

- Strictly **read-only inspection** of regular files through an `O_RDONLY` byte source.
- Virtualized **Offset + Hex + ASCII** viewer designed to navigate large files without loading the whole source into an editor buffer.
- 8 / 16 / 32-byte row presets plus custom **1–64 bytes per row**.
- Hexadecimal, Decimal, and **Hex + Decimal** offset displays.
- Dark and Light canvas modes, configurable fixed-width display font, and multiple text-colour modes.
- Byte/Text **Find**, Find Next/Previous, Find All, and Go to Offset.
- **Selection Inspector** with endian-aware interpretations.
- Selected-range **SHA-256, MD5, and CRC32** checksums.
- **Strings Finder**, Shannon entropy inspection, and repeated-byte-run analysis.
- Privacy-preserving **Bookmarks** keyed by content fingerprints rather than stored source paths.
- **Byte Library** with 257 curated file-signature/reference entries and bounded source-aware identification.
- Read-only **File Information / Metadata** covering filesystem, embedded metadata, and integrity information.
- Exact two-file **Compare** workflow with different-byte counts, difference ranges, highlighting, navigation, and summary reporting.
- Side-by-side or stacked comparison layouts with independent physical position and semantic Primary/Compared roles.
- Separate pane-owned File / Edit / Inspect controls and separate Find bars for Primary and Compared files.
- Configurable application-wide Global Toolbar, Shortcuts Bar, Action Toolbars, and Find Bars.
- Configurable drag-and-drop behavior for the active window or a new Beespector window, with Ctrl+Drop reserved for comparison loading.
- Searchable **Keyboard Shortcuts** reference, bundled documentation, GitHub and issue links.

## Interface

### AppMenu

Beespector exposes a native application menu in this order:

**File · Edit · Inspect · Tools · View · Help**

File, Edit, and Inspect operate on Primary by default and provide explicit Compared-file submenus while a second file is loaded, so the destination of a command remains visible and predictable.

### Global Toolbar and Shortcuts Bar

The application-wide **Global Toolbar** sits at the top of the file workspace and presents the genuinely global menus as left-aligned raised controls:

**Tools · View · Help**

The optional **Shortcuts Bar** follows the global controls and can contain user-selected global Tools, View, and Help commands. **View → Toolbars → Add Shortcuts to Toolbar…** controls that inventory; pane-specific File, Edit, Inspect, and Find commands remain with their file pane instead of being duplicated into the global strip.

The Global Toolbar and Shortcuts Bar can be shown or hidden independently. Hiding the Global Toolbar leaves Beespector fully usable through the native AppMenu.

### Action Toolbars and Find Bars

Each open file pane owns its own fixed command stack:

- a horizontally scrollable **Action Toolbar** with **File · Edit · Inspect** tabs;
- a compact path header;
- the Hex/ASCII viewer;
- an independent **Find Bar** below the viewer.

When comparison is active, both Primary and Compared have their own Action Toolbar and Find Bar. Commands invoked from a pane target that pane, and pane-owned dialogs remain tied to the file that opened them.

`Ctrl+Tab` and `Ctrl+Shift+Tab` move between File, Edit, and Inspect on the active pane. The Action rows use fixed-size controls and scroll horizontally instead of shrinking or wrapping.

## Inspection

Beespector's normal inspection workflow remains centred on the currently active file pane.

The viewer supports:

- Offset, hexadecimal bytes, and optional ASCII;
- optional hexadecimal column identifiers;
- 8 / 16 / 32-byte presets and custom 1–64-byte rows;
- Hexadecimal, Decimal, or Hex + Decimal offsets;
- selection and copy operations;
- configurable fixed-width font and font size;
- Dark / Light canvas presentation;
- character-class or detected-string colour modes;
- Go to Offset and bookmark navigation.

Copy operations include normal Hex, Compact Hex, Escaped Bytes, ASCII, Offset, and Offset + Bytes. **Export Selection…** writes selected bytes to a separate user-selected destination and never writes back into the inspected source.

## Comparison

`F3` shows or hides the Compare pane. **Open File to Compare…** (`Ctrl+N`) loads a second file without immediately scanning the whole file; **Compare Now** (`F5`) starts the explicit comparison.

The comparison engine provides:

- bounded two-way exact-offset scanning;
- exact whole-file different-byte and range counts;
- exact visible-range highlighting;
- Previous / Next Difference navigation;
- Differences and Comparison Summary views;
- changed-on-disk checks before and after comparison;
- visible block and string-mask caching;
- a configurable Difference Index Limit for retained detailed ranges.

The Difference Index Limit controls only how many detailed ranges are retained in memory. It does not cap comparison truth: total counts, visible highlighting, first/last difference information, and exact navigation remain accurate beyond the retained pre-index.

**Tools → Compare Settings** provides Side by Side or Stacked presentation and lets the physical pane positions be swapped independently from the semantic Primary/Compared roles. **Make Primary** changes the semantic role of the Compared file without moving its pane. **Detach File** can move either loaded file into its own normal Beespector window while leaving the remaining file as Primary.

## Find

Find is pane-local and never becomes a floating window.

Each file pane has its own Find Bar below the Hex/ASCII view with:

- Text / Hex search mode;
- query field;
- Find;
- Previous;
- Next;
- Find All.

`Enter` performs Find Next and `Shift+Enter` performs Find Previous. In comparison mode, Primary and Compared searches remain independent.

## Byte Library and file knowledge

**Tools → Byte Library** (`Ctrl+Shift+L`) opens Beespector's file-signature reference and identification facility.

The current library contains **257 curated signature/reference entries**. Recognition uses bounded reads at the actual known signature locations rather than assuming every marker begins at byte zero. Fixed non-zero offsets, selected alternate offsets, conservative guards, extension-aware refinement, and Library-only ambiguous signatures are supported so useful reference material does not automatically become unsafe file identification.

**Tools → Library Settings** provides exclusive placement choices for:

- **Left Sidebar**;
- **Right Sidebar**;
- **Floating Only**.

The selected placement is remembered independently from visibility. Docked Library width is constrained to a compact 240–420 px range and remains stable when the Compare pane is added or removed.

## File Information / Metadata

**File Information / Metadata…** (`Alt+Return`) is read-only and presents four main areas:

- **Summary**;
- **Filesystem**;
- **Embedded Metadata**;
- **Integrity**.

Universal filesystem and signature information remains available even for unknown file types. Bounded embedded readers cover formats including PNG, JPEG, GIF, ZIP-family containers, PDF, ELF, Windows PE, SQLite, and RIFF/WAVE without extracting or modifying the inspected file.

## Drag and drop

**View → App Drag and Drop** chooses the ordinary default:

- **Opens on Active Window**; or
- **Opens on New Window**.

Holding **Shift** uses the opposite ordinary Active/New behavior for that drop.

Comparison has a separate invariant gesture:

- **Ctrl+Drop** loads the file as Compared in the receiving window;
- **Ctrl+Shift+Drop** is equivalent to Ctrl+Drop.

Ctrl+Drop loads only. **Compare Now** remains an explicit action.

## Privacy and read-only safety

Beespector is intentionally an inspector rather than a hex editor.

- Inspected and Compared sources must be regular files.
- Source files are opened through `ByteSource` with `O_RDONLY` and no source-write API.
- There is no Save, Save As, byte overwrite, insertion, deletion, truncation, raw-device editing, or process-memory editing path.
- Comparison never modifies or merges either source file.
- Metadata inspection is read-only.
- Export Selection and metadata exports target separate user-selected files.
- Open Recent is deliberately absent.
- Bookmark persistence stores content fingerprints and offsets rather than inspected source paths.
- External-change detection is advisory; Beespector does not claim to stop another process from changing a file while it is open.

## Useful keyboard shortcuts

| Command | Shortcut |
| --- | --- |
| Open | `Ctrl+O` |
| Reload | `Shift+F5` |
| File Information / Metadata | `Alt+Return` |
| Open Containing Folder | `Ctrl+Shift+O` |
| Detach File | `Shift+F3` |
| Find | `Ctrl+F` |
| Strings Finder | `Ctrl+S` |
| Selection Inspector | `Ctrl+I` |
| Selected Range Checksums | `Ctrl+X` |
| Entropy | `Ctrl+E` |
| Repeated Byte Runs | `Ctrl+R` |
| Byte Library | `Ctrl+Shift+L` |
| Compare Panel | `F3` |
| Open File to Compare | `Ctrl+N` |
| Compare Now | `F5` |
| Differences | `Ctrl+Shift+D` |
| Comparison Summary | `Ctrl+Shift+S` |
| End Comparison | `Ctrl+Shift+W` |
| Make Primary | `Ctrl+Shift+P` |
| Global Toolbar | `Ctrl+Alt+Shift+G` |
| Shortcuts Bar | `Ctrl+Alt+Shift+S` |
| Action Toolbars | `Ctrl+Alt+Shift+T` |
| Find Bars | `Ctrl+Alt+Shift+F` |
| Keyboard Shortcuts | `Ctrl+Shift+/` |

The searchable **Help → Keyboard Shortcuts** dialog is the authoritative in-application reference for the complete current shortcut set.

## Running from source

Beespector uses the common source-portable layout:

```text
main.py
suite-pythoine-component.json
beespector/
```

The current runtime requirement is Python 3 with PyQt6 6.7 or later, below Qt/PyQt 7.

From the extracted source root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r beespector/requirements.txt
python3 main.py
```

`main.py` is the canonical source-portable entrypoint.

## Building the AppImage

The Fedora AppImage builder is:

```bash
bash beespector/packaging/fedora/build-appimage.sh
```

The current builder is validated for **Fedora 43/44** on native **x86_64** and **aarch64**. It is intentionally non-privileged, creates an isolated build environment, runs Beespector QA, freezes the application with PyInstaller, assembles the AppDir, validates Desktop/AppStream metadata, smoke-tests the packaged runtime, and emits release provenance alongside the AppImage.

Expected outputs are written beneath `beespector/dist/` and include:

```text
Beespector-0.0.4-<arch>.AppImage
Beespector-0.0.4-<arch>.AppImage.sha256
Beespector-0.0.4-<arch>.build-info.txt
Beespector-0.0.4-<arch>.build-python-lock.txt
```

Do not normally run the builder with `sudo` or as root.

## Validation

Run the source QA and release gate with:

```bash
bash beespector/qa/run-qa.sh
```

The retained QA covers application identity, read-only source contracts, viewer and analysis behavior, comparison accuracy and lifecycle, menu/toolbar/shortcut contracts, metadata and signatures, settings, packaged assets, AppImage metadata, and source-manifest integrity.

## Configuration

Beespector stores per-user application preferences outside inspected files.

Linux:

```text
~/.config/brunonlinespace/beespector/beespector.json
```

Windows:

```text
%APPDATA%\brunonlinespace\beespector\beespector.json
```

Bookmarks are stored separately beside the application preferences and use content fingerprints rather than persisted source paths.

## Scope

Beespector is a **read-only file inspector and exact two-file comparison tool**. It deliberately does not become a hex editor, binary patcher, raw-device editor, process-memory editor, forensic disk imager, or file-merging application.

Its goal is to make bytes, structure, signatures, metadata, integrity information, and exact file differences easier to inspect while keeping the source-file boundary clear and conservative.

## License

Beespector is licensed under the **GNU General Public License v3.0 or later**.

See `beespector/LICENSE` for the complete license text.

## Links

- Beespector: <https://github.com/brunonlinespace/beespector>
- Issues: <https://github.com/brunonlinespace/beespector/issues>
- GitHub profile: <https://github.com/brunonlinespace/>

Copyright © 2026 Bruno Machado.
