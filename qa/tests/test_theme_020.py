"""0.2.0 scoped theme, Library geometry and dialog regressions."""
import ast
import os
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
THEMES = ROOT/'assets/themes'


class Theme020(unittest.TestCase):
    def test_retro_alternate_rows(self):
        for rel, colour in [('chicago95/chicago95.qss','#c0c0c0'),('raleigh-dark/raleigh-dark.qss','#333333')]:
            self.assertIn(f'QAbstractItemView {{ alternate-background-color: {colour}; }}', (THEMES/rel).read_text())

    def test_dividers_use_donor_border_colours(self):
        for theme, colour in [('dark','#333333'),('light','#b8b8b8')]:
            qss=(THEMES/f'linspectacles-{theme}.qss').read_text()
            for selector in ('QFrame#ToolbarSeparator', 'QToolBar#GlobalShortcutStrip::separator'):
                self.assertRegex(qss, re.escape(selector)+r'\s*\{[^}]*border-left: 1px solid '+colour)
        source=ast.parse((ROOT/'appearance.py').read_text())
        node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='modern_divider_colour')
        ns={}; exec(compile(ast.Module(body=[node],type_ignores=[]),'<function>','exec'),ns)
        for theme, colour in [('dark','#333333'),('light','#b8b8b8')]:
            for retro in (False,True):
                w=SimpleNamespace(settings={'retro_theme':retro,'application_theme':theme},retro_resources={'present':True})
                self.assertEqual(ns['modern_divider_colour'](w),None if retro else colour)
        self.assertIn('self.setDrawBase(self._base_line_colour is None)', (ROOT/'command_bar.py').read_text())

    def test_library_height_and_label_width(self):
        dialogs=(ROOT/'dialogs.py').read_text(); app=(ROOT/'app.py').read_text()
        self.assertIn('button.setFixedHeight(32)',dialogs)
        self.assertIn('button.fontMetrics().horizontalAdvance(button.text())',dialogs)
        self.assertIn('self._library_sidebar.minimumSizeHint().width()',app)
        for p in THEMES.rglob('*.qss'):
            height=30 if p.parent==THEMES else 28
            self.assertRegex(p.read_text(),r'QPushButton\[beeGeometry="libraryButton"\]:pressed\s*\{[^}]*min-height: '+str(height)+r'px;')

    def test_dialog_filter_contract(self):
        appearance=(ROOT/'appearance.py').read_text(); app=(ROOT/'app.py').read_text()
        for term in ('QEvent.Type.Show','app.installEventFilter(observer)','dialog.setPalette(palette)','QFileDialog, QFontDialog','QDialogButtonBox.StandardButton.NoButton','CompositionMode_SourceIn','button.setIcon(themed)'):
            self.assertIn(term,appearance)
        self.assertIn('apply_dialog_appearance(dialog,self)',app)
        self.assertIn('install_dialog_theme_filter()',app)
        self.assertNotIn('app.setPalette(',appearance)
        self.assertNotIn('application.setPalette(',appearance)


os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QIcon, QPalette, QPixmap
    from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QVBoxLayout, QTableWidget, QTableWidgetItem, QFileDialog
    QT=True
except ImportError:
    QT=False


@unittest.skipUnless(QT,'PyQt6 unavailable; live 0.2.0 rendering acceptance pending')
class QtTheme020(unittest.TestCase):
    def test_host_palette_independence_and_late_dialog(self):
        from beespector.app import BeespectorWindow
        from beespector.appearance import apply_dialog_appearance
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        saved=QPalette(qt.palette())
        try:
            for host_dark in (False,True):
                host=QPalette(saved)
                for role in (QPalette.ColorRole.Window,QPalette.ColorRole.Base,QPalette.ColorRole.AlternateBase,QPalette.ColorRole.Button):
                    host.setColor(role,QColor('#222222' if host_dark else '#ffffff'))
                for role in (QPalette.ColorRole.WindowText,QPalette.ColorRole.Text,QPalette.ColorRole.ButtonText):
                    host.setColor(role,QColor('#ffffff' if host_dark else '#000000'))
                qt.setPalette(host)
                with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
                    w=BeespectorWindow(); w.show()
                    try:
                        for retro,theme,alt in [(False,'dark',None),(False,'light',None),(True,'dark','#333333'),(True,'light','#c0c0c0')]:
                            w.set_application_theme(theme); w.toggle_retro_theme(retro); w._apply_queued_shell_theme(); qt.processEvents()
                            d=QDialog(w); lay=QVBoxLayout(d); table=QTableWidget(2,1,d); table.setAlternatingRowColors(True)
                            table.setItem(0,0,QTableWidgetItem('Normal')); table.setItem(1,0,QTableWidgetItem('Alternate')); lay.addWidget(table)
                            box=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok,d); lay.addWidget(box)
                            b=box.button(QDialogButtonBox.StandardButton.Ok); pix=QPixmap(16,16); pix.fill(QColor('#ffffff' if host_dark else '#000000')); b.setIcon(QIcon(pix))
                            d.show(); qt.processEvents()
                            # The newly shown dialogue is themed by the shared event filter.
                            self.assertEqual(d.palette().color(QPalette.ColorRole.WindowText),w.palette().color(QPalette.ColorRole.WindowText))
                            # Recolour the known test glyph after any platform style polish.
                            b.setIcon(QIcon(pix)); apply_dialog_appearance(d,w)
                            fg=b.palette().color(QPalette.ColorRole.ButtonText)
                            self.assertEqual(b.icon().pixmap(16,16).toImage().pixelColor(8,8).name(),fg.name())
                            if alt: self.assertEqual(table.palette().color(QPalette.ColorRole.AlternateBase).name(),alt)
                            native=QFileDialog(); original=QPalette(native.palette()); apply_dialog_appearance(native,w); self.assertEqual(native.palette(),original); native.close()
                            d.close(); d.deleteLater(); qt.processEvents()
                            self.assertEqual(qt.palette(),host)
                    finally: w.close(); qt.processEvents()
        finally: qt.setPalette(saved)

    def test_library_labels_and_heights(self):
        from beespector.app import BeespectorWindow
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            w=BeespectorWindow(); w.show()
            try:
                for retro in (False,True):
                    for theme in ('dark','light'):
                        w.set_application_theme(theme); w.toggle_retro_theme(retro); w._apply_queued_shell_theme(); qt.processEvents()
                        for location in ('left','floating','right'):
                            w.set_library_layout(location); qt.processEvents()
                            library=w.library_d.library if location=='floating' else w.library_side
                            for b in (library.copy,library.find,library.find_all):
                                self.assertEqual(b.height(),32)
                                self.assertGreaterEqual(b.width(),b.fontMetrics().horizontalAdvance(b.text())+22)
                                self.assertTrue(library.rect().contains(b.geometry()))
            finally: w.close(); qt.processEvents()
