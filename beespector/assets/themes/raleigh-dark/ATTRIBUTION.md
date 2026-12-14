# Raleigh-Dark theme attribution

Beespector's Retro Dark theme derives its palette and selected control artwork from the separate Gtk-Theme-Raleigh project:

https://github.com/thesquash/gtk-theme-raleigh

Gtk-Theme-Raleigh recreates the classic Raleigh GTK appearance. Beespector uses selected Raleigh-Dark control assets and the Raleigh-derived palette alongside its Qt styling.

Only the Raleigh artwork that Beespector actually references is retained here. Raleigh is not part of Chicago95 and is therefore stored as its own sibling theme resource under `themes/raleigh-dark/`.

The supplied upstream project is licensed under the GNU Lesser General Public License version 3. The supplied licence text is retained as `RALEIGH-LICENSE`.

The Byte Library sidebar close button also uses the unmodified upstream `icons/Raleigh-Dark/generic/16/window-close.png`.

The Raleigh stylesheet intentionally references ten unmodified Chicago95 GTK3 assets (the four checkbox states, four radio states and two menu arrows) via `__CHICAGO95_ROOT__`. Those shared decorations remain under their original Chicago95 directory and attribution; they are not Raleigh upstream artwork. The Raleigh stylesheet, Raleigh artwork and licence remain separate.
