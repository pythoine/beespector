"""Shutdown lifecycle regression tests; subprocess exit tests require Qt."""
import ast
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[2]


class Shutdown022(unittest.TestCase):
    def test_filter_retirement_is_idempotent_and_reinstallable(self):
        tree = ast.parse((ROOT / 'appearance.py').read_text())
        nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and
                 n.name in ('install_dialog_theme_filter', 'uninstall_dialog_theme_filter')]
        events = []
        app = SimpleNamespace()
        app.aboutToQuit = SimpleNamespace(
            connect=lambda fn: events.append('connect'),
            disconnect=lambda fn: events.append('disconnect'))
        app.installEventFilter = lambda observer: events.append('install')
        def remove(observer):
            self.assertFalse(observer.active)
            self.assertIs(app._bee_dialog_theme_filter, observer)
            events.append('remove')
        app.removeEventFilter = remove
        def make_observer(parent):
            self.assertIs(parent, app)
            return SimpleNamespace(active=True, deleteLater=lambda: events.append('delete'))
        ns = {'QApplication': SimpleNamespace(instance=lambda: app),
              '_DialogThemeFilter': make_observer}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), '<appearance>', 'exec'), ns)
        install, uninstall = ns['install_dialog_theme_filter'], ns['uninstall_dialog_theme_filter']
        uninstall(); install(); first = app._bee_dialog_theme_filter; install()
        self.assertIs(app._bee_dialog_theme_filter, first)
        uninstall(); uninstall()
        self.assertFalse(hasattr(app, '_bee_dialog_theme_filter'))
        self.assertEqual(events, ['install', 'connect', 'remove', 'disconnect', 'delete'])
        install(); self.assertIsNot(app._bee_dialog_theme_filter, first); uninstall()
        self.assertEqual(events, ['install', 'connect', 'remove', 'disconnect', 'delete'] * 2)

    def test_window_delete_only_after_job_gate_and_launcher_flush(self):
        text = (ROOT / 'app.py').read_text()
        tree = ast.parse(text)
        window = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'BeespectorWindow')
        close = next(n for n in window.body if isinstance(n, ast.FunctionDef) and n.name == 'closeEvent')
        code = ast.get_source_segment(text, close)
        self.assertLess(code.index('if has_jobs(self):'), code.index('WA_DeleteOnClose'))
        self.assertLess(code.index('self._save()'), code.index('WA_DeleteOnClose'))
        self.assertLess(code.index('pane.source.close()'), code.index('WA_DeleteOnClose'))
        self.assertLess(code.index('WINDOWS.remove(self)'), code.index('uninstall_dialog_theme_filter()'))
        self.assertLess(code.index('uninstall_dialog_theme_filter()'), code.index('WA_DeleteOnClose'))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        guard = next(n for n in main.body if isinstance(n, ast.Try))
        self.assertEqual(ast.unparse(guard.finalbody[0]), 'uninstall_dialog_theme_filter()')
        self.assertEqual(ast.unparse(guard.finalbody[1]), 'QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)')


@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 unavailable; native shutdown acceptance pending')
class QtShutdown022(unittest.TestCase):
    def test_fresh_process_exit_across_four_themes(self):
        # Use actual QApplication destruction in separate processes, not a
        # shared unittest QApplication that survives between test cases.
        script = textwrap.dedent('''
            import sys
            from PyQt6 import sip
            from PyQt6.QtCore import QTimer, QCoreApplication, QEvent
            from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QVBoxLayout, QFileDialog
            from beespector import app as runtime
            original = runtime.BeespectorWindow
            windows = []
            class Window(original):
                def __init__(self, path=None):
                    super().__init__(path)
                    windows.append(self)
                    if len(windows) == 2:
                        QTimer.singleShot(0, exercise)
            def exercise():
                app = QApplication.instance()
                first, second = windows
                first.set_application_theme(sys.argv[1]); first.toggle_retro_theme(sys.argv[2] == '1')
                first._apply_queued_shell_theme(); second._apply_queued_shell_theme()
                first.show_shortcuts()
                dialog = QDialog(second)
                layout = QVBoxLayout(dialog)
                layout.addWidget(QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, dialog))
                dialog.show(); app.processEvents()
                assert dialog.palette().color(dialog.foregroundRole()) == second.palette().color(dialog.foregroundRole())
                native = QFileDialog(); native.show(); app.processEvents(); native.close(); native.deleteLater()
                dialog.close(); dialog.deleteLater()
                observer = app._bee_dialog_theme_filter
                first.close()
                assert app._bee_dialog_theme_filter is observer
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                assert sip.isdeleted(first)
                second.close()
                assert not hasattr(app, '_bee_dialog_theme_filter')
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                assert sip.isdeleted(second) and sip.isdeleted(observer)
            runtime.BeespectorWindow = Window
            assert runtime.main(['--', sys.argv[3], sys.argv[4]]) == 0
            assert not runtime.WINDOWS
            assert all(sip.isdeleted(w) for w in windows)
            print('SHUTDOWN OK', flush=True)
        ''')
        for theme in ('dark', 'light'):
            for retro in ('0', '1'):
                with self.subTest(theme=theme, retro=retro), tempfile.TemporaryDirectory() as td:
                    a, b = Path(td) / 'a.bin', Path(td) / 'b.bin'
                    a.write_bytes(b'abc'); b.write_bytes(b'xyz')
                    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', XDG_CONFIG_HOME=td,
                               APPDATA=td, PYTHONDONTWRITEBYTECODE='1', PYTHONFAULTHANDLER='1')
                    result = subprocess.run([sys.executable, '-c', script, theme, retro, str(a), str(b)],
                                            cwd=ROOT.parent, env=env, capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn('SHUTDOWN OK', result.stdout)
