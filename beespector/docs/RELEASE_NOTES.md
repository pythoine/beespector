# Beespector 1.0.0 release notes

- Refresh host palette and font on each shell application and observe application-level palette/font changes through the existing lifecycle-owned observer. Reinforce Keyboard Shortcuts alternating-row colours using the existing QSS values and preserve disabled combo entry contrast. Explicitly define shell placeholder colours from the existing disabled text palette. Retain separate Chicago95 and Raleigh stylesheets, original artwork and licence provenance; document intentional shared Chicago95 indicator/menu artwork. Preserve canvas colours, geometry, native choosers and inspection behaviour.

Live Qt/platform acceptance remains outstanding.

## Historical 0.2.3 release notes

- Centre pinned Shortcut Toolbar separators without changing toolbar sizes; adapt the Portapad 1.1.6 styled/Retro popup delegate and explicit popup palettes to all application selectors, and draw a two-level Retro dropdown bevel using the existing artwork and colours. Apply only the four approved About text/link corrections. Preserve shutdown lifecycle and all other application functionality. Live Qt rendering and shutdown acceptance remain outstanding.

## Historical 0.2.2 release notes

- Harden the Qt shutdown lifecycle: explicitly retire the dialogue theme observer, dispose of accepted closed windows after existing job-completion gates, and drain deferred deletes before QApplication destruction.
- Preserve 0.2.1 geometry, dialogue palettes, native choosers and all existing features.
- Add shutdown lifecycle and fresh-process regression coverage. The reported Fedora/PyQt segmentation fault has not been reproduced in the construction environment; live runtime acceptance remains outstanding.

## Historical 0.2.1 release notes

- Standardise Global Toolbar controls, Search Bar controls and Byte Library filter/action controls at 32 px, across all four themes. Preserve 52×52 Action Toolbar buttons, icon sizes, field widths, label-width protection and unrelated geometry.

Live Qt rendering acceptance remains outstanding.

## Historical 0.2.0 release notes

- Explicit Retro alternate-row backgrounds in tables and trees, using existing theme colours.
- Use 0.1.8 modern border colours for toolbar dividers and the Action Toolbar tab baseline. The old dividers were native-painted; exact platform pixel parity is not established.
- Match Byte Library action buttons to 34 px Search Bar control height, reserve label widths, and widen the sidebar minimum only as needed.
- Apply the owning window's appearance to retained and newly shown application dialogues; recolour Qt standard button icons at runtime, leaving native file/font choosers and existing artwork unchanged.

Live Qt rendering acceptance remains outstanding.

## Historical 0.1.9 release notes

- Restore both modern shell stylesheets and runtime palettes exactly to 0.1.7, consistent with Nuxpad 2.3.5.
- Restore 0.1.7 application and fixed-width report fonts; retain independent HexView typography and existing Keyboard Shortcuts styling.
- Use original unmodified Chicago95 and Raleigh-Dark close-button artwork in the Byte Library sidebar; modern themes retain the text close control.
- Preserve Raleigh separation, Retro dropdown correction, shared indicators and existing Library geometry.

Live Qt rendering acceptance remains outstanding.

## Historical 0.1.8 release notes

- Align LinSpectacles shell colours with Kernel Modules 1.0.5-exp1.
- Relocate Raleigh Dark QSS to its own theme directory, preserving the shared Retro geometry and indicator artwork.
- Standardise UI font size at 10 pt, independently of the configurable HexView font.
- Use list-style Retro combo popups with full-row selection and no native focus outline.

Live Qt rendering acceptance remains outstanding.

## Historical 0.1.7 release notes

This release corrects Byte Library shell styling, adds the symmetrical Shift+F9 placement cycle, and separates distribution packaging from application source. AppImage and Windows executable builds are handled centrally. Source QA and Suite Pythoine identity are retained.

## Historical 0.1.6 release notes

Beespector 0.1.6 is a packaging-architecture canary based directly on the accepted 0.1.5 application behavior. No inspection, comparison, search, theme, shortcut, settings, metadata, signature, toolbar or file-safety behavior is changed.

The Fedora-named Suite entrypoint is now a thin compatibility adapter for the bundled **Pythoine Universal AppImage Factory 0.1.1-canary**. The release build targets **x86_64 / glibc 2.34** in a controlled Podman/Docker environment rather than freezing against the developer workstation ABI. The factory preserves Beespector's own Qt contract, SHA-256-verified source staging, release QA, isolated Python environment, PyInstaller freeze, AppDir validation, explicit Type-2 runtime, final-artifact extraction, smoke testing and provenance outputs.

This is the canary release for validating the universal factory through Suite Pythoine and then on both Fedora and Linux Mint.
