"""Configuration migration and protected Search Bar interface regression tests."""
import ast
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from beespector.settings import config_path, load_settings, save_settings


class Refinement008(unittest.TestCase):
    def test_legacy_visibility_and_pinned_shortcut_migration(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'XDG_CONFIG_HOME': td, 'APPDATA': td}):
            p = config_path(); p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'find_bars_visible': False,
                'global_toolbar_shortcuts': ['byte_library', 'find_bars', 'search_bars', 'compare_now'],
                'library_layout': 'right', 'library_visible': True, 'library_sidebar_width': 375,
                'compare_layout': 'stacked', 'action_toolbars_visible': False}))
            data = load_settings()
            self.assertFalse(data['search_bars_visible'])
            self.assertNotIn('find_bars_visible', data)
            self.assertEqual(data['global_toolbar_shortcuts'], ['byte_library', 'search_bars', 'compare_now'])
            self.assertEqual((data['library_layout'], data['library_visible'], data['library_sidebar_width']), ('right', True, 375))
            self.assertEqual(data['compare_layout'], 'stacked')
            self.assertFalse(data['action_toolbars_visible'])
            # No unrelated settings need changing for the migration to persist.
            save_settings(data, baseline=data.copy())
            raw = json.loads(p.read_text())
            self.assertNotIn('find_bars_visible', raw)
            self.assertEqual(raw, data)
            self.assertEqual(load_settings(), data)

    def test_canonical_key_wins_and_concurrent_updates_are_preserved(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'XDG_CONFIG_HOME': td, 'APPDATA': td}):
            p = config_path(); p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'find_bars_visible': False, 'search_bars_visible': True, 'global_toolbar_shortcuts': ['find_bars']}))
            a = load_settings(); b = load_settings()
            self.assertTrue(a['search_bars_visible'])
            b['library_layout'] = 'left'; save_settings(b, baseline=a)
            changed = dict(a, search_bars_visible=False)
            save_settings(changed, baseline=a)
            saved = load_settings()
            self.assertFalse(saved['search_bars_visible'])
            self.assertEqual(saved['library_layout'], 'left')
            self.assertEqual(saved['global_toolbar_shortcuts'], ['search_bars'])

    def test_searchbar_fixed_geometry_and_preserved_actions(self):
        app = Path(__file__).resolve().parents[2].joinpath('app.py').read_text()
        tree = ast.parse(app)
        bar = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SearchBar')
        text = ast.get_source_segment(app, bar)
        for forbidden in ('self.find=', 'self.find.clicked'):
            self.assertNotIn(forbidden, text)
        for expected in ('self.prev.clicked', 'self.next.clicked', 'self.find_all.clicked', 'findAllRequested.emit', 'self.entry.installEventFilter(self)', 'toolbar_icon("find_previous"', 'toolbar_icon("find_next"', 'toolbar_icon("find_all"', 'def set_state'):
            self.assertIn(expected, text)
        for expected in ('("search_bars",self.a_show_search_bars)', '"Focus Search Bar"', 'self.a_find=self._act("Find",self.focus_find,"Ctrl+F")', 'pane.view.center_on_offset(int(result))', 'pane.search_bar.focusEntered.connect'):
            self.assertIn(expected, app)
        self.assertNotIn('QDockWidget', app)
