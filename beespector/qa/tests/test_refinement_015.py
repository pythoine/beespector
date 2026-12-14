"""Original mono icon associations and donor fuzzy shortcut search."""
import ast
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call
from beespector.colour_schemes import COLOUR_SCHEMES
from beespector.shortcut_search import _shortcut_tokens, _shortcut_query_matches

ROOT=Path(__file__).resolve().parents[2]

class Refinement015(unittest.TestCase):
    def test_mono_icons_restore_existing_asset_families(self):
        for side in ('dark','light'):
            key='beespector_mono_'+side
            self.assertEqual(COLOUR_SCHEMES[key].icon,'canvas_'+side)
            for theme in ('dark','light'):
                for size in (24,32):
                    self.assertTrue((ROOT/'assets'/'toolbar'/theme/f'canvas_{side}-{size}.png').is_file())
        app=(ROOT/'app.py').read_text()
        self.assertIn('pairs.append((self.colour_actions[key],scheme.icon))',app)
        self.assertIn('("colour_"+key,self.colour_actions[key])',app)

    def test_donor_shortcut_matching(self):
        tokens=_shortcut_tokens('Ctrl+Alt+Shift+N')
        for query in ('control shift n','shift+ctrl+n','ctl n','alt ctrl','CONTROL + ALT + N'):
            self.assertTrue(_shortcut_query_matches(query,tokens),query)
        for query in ('ctrl q','', '+', 'ctrl f3'):
            self.assertFalse(_shortcut_query_matches(query,tokens),query)
        self.assertTrue(_shortcut_query_matches('control /',_shortcut_tokens('Ctrl+Shift+/')))
        self.assertFalse(_shortcut_query_matches('f3',_shortcut_tokens('Ctrl+F4')))

    def test_dialog_filter_wiring_behaviour(self):
        tree=ast.parse((ROOT/'dialogs.py').read_text())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='KeyboardShortcutsDialog')
        fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_apply_filter')
        env={'_shortcut_query_matches':_shortcut_query_matches}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'dialogs.py','exec'),env)
        self.assertIn('clean_label.casefold(),_shortcut_tokens(shortcut)',ast.unparse(cls).replace(' ',''))
        rows=[('Tools','Comparison Summary','Ctrl+S','comparison summary',_shortcut_tokens('Ctrl+S')),
              ('Inspect','Strings Finder','Ctrl+Shift+S','strings finder',_shortcut_tokens('Ctrl+Shift+S')),
              ('Tools','Compare Now','F5','compare now',_shortcut_tokens('F5'))]
        for query,category,expected in [('control s','All',[True,True,False]),('shift ctl s','All',[False,True,False]),('control s','Tools',[True,False,False]),('summary','All',[True,False,False]),('','All',[True,True,True]),('zzz','All',[False,False,False])]:
            d=SimpleNamespace(search=Mock(),category=Mock(),table=Mock(),no_matches=Mock(),_rows=rows)
            d.search.text.return_value=query; d.category.currentText.return_value=category
            env['_apply_filter'](d)
            self.assertEqual(d.table.setRowHidden.call_args_list,[call(i,not v) for i,v in enumerate(expected)])
            d.table.setVisible.assert_called_once_with(any(expected))
            d.no_matches.setVisible.assert_called_once_with(not any(expected))

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live shortcut-dialog acceptance pending')
class QtRefinement015(unittest.TestCase):
    def test_shortcut_dialog_fuzzy_filter(self):
        from beespector.dialogs import KeyboardShortcutsDialog
        app=QApplication.instance() or QApplication([])
        d=KeyboardShortcutsDialog([('Tools',[('Comparison Summary','Ctrl+S')]),('Inspect',[('Strings Finder','Ctrl+Shift+S')])])
        try:
            d.show(); d.search.setText('shift control s'); app.processEvents()
            visible=[d.table.item(i,0).text() for i in range(d.table.rowCount()) if not d.table.isRowHidden(i)]
            self.assertEqual(visible,['Strings Finder'])
            d.category.setCurrentText('Tools'); app.processEvents()
            self.assertTrue(d.no_matches.isVisible())
        finally:
            d.close(); d.deleteLater(); app.processEvents()
