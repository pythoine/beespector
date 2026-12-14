"""Byte Library placement and shell-surface regression guards."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from beespector.settings import config_path, load_settings, save_settings
from test_refinement_011 import method

ROOT = Path(__file__).resolve().parents[2]

class Library017(unittest.TestCase):
    def test_cycle_manual_placement_and_visibility(self):
        calls = []
        obj = SimpleNamespace(settings={'library_layout':'floating','library_visible':False},
                              _apply_library_layout=lambda **kw:calls.append(kw))
        obj.set_library_layout = lambda layout:method('set_library_layout')(obj,layout)
        cycle = method('cycle_library_location')
        for expected in ('left','floating','right','floating','left'):
            cycle(obj)
            self.assertEqual(obj.settings['library_layout'],expected)
            self.assertTrue(obj.settings['library_visible'])
        obj.set_library_layout('right'); obj.set_library_layout('floating')
        method('set_library_visible')(obj,False)
        self.assertEqual(obj.settings['library_last_sidebar'],'right')
        cycle(obj)
        self.assertEqual(obj.settings['library_layout'],'left')
        self.assertTrue(obj.settings['library_visible'])
        self.assertTrue(all(call=={'save':True} for call in calls))

    def test_legacy_and_persisted_floating_phase(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            p=config_path(); p.parent.mkdir(parents=True)
            for layout,last,expected in [('left',None,'left'),('right',None,'right'),('floating',None,'right'),('floating','invalid','right'),('floating','left','left'),('floating','right','right')]:
                raw={'library_layout':layout,'library_visible':False}
                if last is not None: raw['library_last_sidebar']=last
                p.write_text(json.dumps(raw))
                data=load_settings(); self.assertEqual(data['library_last_sidebar'],expected)
                self.assertFalse(data['library_visible'])
            data=load_settings(); data.update(library_layout='floating',library_last_sidebar='left')
            save_settings(data); self.assertEqual(load_settings()['library_last_sidebar'],'left')

    def test_scoped_library_surface_rules(self):
        app=(ROOT/'app.py').read_text(); dialogs=(ROOT/'dialogs.py').read_text()
        for name in ('ByteLibrarySidebar','ByteLibraryHeader','ByteLibraryTitle','ByteLibraryWorkspaceSplitter'):
            self.assertIn(f'setObjectName("{name}")',app)
        for name in ('ByteLibraryContents','ByteLibraryBodySplitter'):
            self.assertIn(f'setObjectName("{name}")',dialogs)
        for file,bg,fg in [('linspectacles-light.qss','#d4d4d4','#202020'),('linspectacles-dark.qss','#1e1e1e','#dcdcdc'),('chicago95/chicago95.qss','#c0c0c0','#000000'),('raleigh-dark/raleigh-dark.qss','#232424','#ffffff')]:
            qss=(ROOT/'assets/themes'/file).read_text().split('/* Byte Library: explicit shell surfaces, independent of host palette. */')[1]
            for name in ('QFrame#ByteLibrarySidebar','QWidget#ByteLibraryHeader','QWidget#ByteLibraryContents','QSplitter#ByteLibraryBodySplitter','QSplitter#ByteLibraryWorkspaceSplitter::handle','QSplitter#ByteLibraryBodySplitter::handle'):
                self.assertIn(name,qss)
            self.assertIn(f'background-color: {bg}; color: {fg};',qss)
            self.assertIn(f'QLabel#ByteLibraryTitle {{ background-color: transparent; color: {fg}; }}',qss)

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication, QWidget, QLabel
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtCore import Qt
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live Library rendering acceptance pending')
class QtLibrary017(unittest.TestCase):
    def test_library_surfaces_and_cycle_under_dark_host_palette(self):
        from beespector.app import BeespectorWindow
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        original=QPalette(qt.palette())
        host=QPalette(original); host.setColor(QPalette.ColorRole.Window,QColor('#292929')); host.setColor(QPalette.ColorRole.WindowText,QColor('#eeeeee')); qt.setPalette(host)
        try:
            with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
                w=BeespectorWindow()
                try:
                    w.show()
                    for retro,theme,bg,fg in [(False,'light','#d4d4d4','#202020'),(False,'dark','#1e1e1e','#dcdcdc'),(True,'light','#c0c0c0','#000000'),(True,'dark','#232424','#ffffff')]:
                        w.set_application_theme(theme); w.toggle_retro_theme(retro); w._apply_queued_shell_theme(); qt.processEvents()
                        self.assertEqual(w._library_close.icon().isNull(),not retro)
                        self.assertEqual(w._library_close.text(),'' if retro else '×')
                        if retro:
                            self.assertEqual((w._library_close.iconSize().width(),w._library_close.iconSize().height()),(16,16) if theme=='dark' else (10,11))
                        w.set_library_layout('left')
                        for layout in ('left','floating','right','floating','left'):
                            qt.processEvents()
                            self.assertEqual(w.settings['library_layout'],layout)
                            self.assertTrue(w.a_library.isChecked())
                            self.assertTrue(w.library_actions[layout].isChecked())
                            lib=w.library_d.library if layout=='floating' else w.library_side
                            self.assertEqual(lib.grab().toImage().pixelColor(2,2).name(),bg)
                            if layout!='floating':
                                header=w.findChild(QWidget,'ByteLibraryHeader'); title=header.findChild(QLabel,'ByteLibraryTitle')
                                self.assertEqual(header.grab().toImage().pixelColor(1,1).name(),bg)
                                self.assertEqual(title.palette().color(QPalette.ColorRole.WindowText).name(),fg)
                            w.a_cycle_library.trigger()
                        self.assertEqual(w.settings['library_layout'],'floating')
                finally: w.close(); qt.processEvents()
        finally: qt.setPalette(original)
