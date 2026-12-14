"""Unified colour scheme registry, legacy migration and rendering contracts."""
import ast
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from beespector.colour_schemes import (COLOUR_SCHEMES, COLOUR_SCHEME_ORDER, DARK, LIGHT,
    DEFAULT_COLOUR_SCHEME, next_colour_scheme)
from beespector.settings import config_path, load_settings, save_settings

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = (
    ('character_classes_dark','Character Classes — Dark'),
    ('character_classes_light','Character Classes — Light'),
    ('detected_strings_dark','Detected Strings — Dark'),
    ('detected_strings_light','Detected Strings — Light'),
    ('beespector_mono_dark','Beespector Mono Dark'),
    ('beespector_mono_light','Beespector Mono Light'),
    ('white_on_black','White on Black'), ('black_on_white','Black on White'),
    ('green_on_black','Green on Black'), ('amber_on_black','Amber on Black'),
    ('white_on_blue','White on Blue'), ('blue_on_cyan','Blue on Cyan'),
    ('green_on_dark_green','Green on Dark Green'), ('salmon_on_red_brown','Salmon on Red Brown'),
)
DONOR = (('#FFFFFF','#000000'),('#000000','#FFFFFF'),('#00FF00','#000000'),
         ('#FFBF00','#000000'),('#FFFFFF','#000080'),('#000080','#80FFFF'),
         ('#00FF00','#003300'),('#E9967A','#5A2A24'))


def contrast(a,b):
    def luminance(c):
        rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
        return sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)
                   for w,v in zip((.2126,.7152,.0722),rgb))
    lo,hi=sorted((luminance(a),luminance(b)))
    return (hi+.05)/(lo+.05)


def method(file,cls,name,**env):
    tree=ast.parse((ROOT/file).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls)
    fn=next(n for n in node.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),file,'exec'),env)
    return env[name]


class ColourSchemes014(unittest.TestCase):
    def test_order_names_and_exact_donor_values(self):
        self.assertEqual(tuple((k,s.label) for k,s in COLOUR_SCHEMES.items()),EXPECTED)
        self.assertEqual(len(COLOUR_SCHEME_ORDER),14)
        for i,k in enumerate(COLOUR_SCHEME_ORDER[:6]):
            scheme=COLOUR_SCHEMES[k]
            self.assertEqual(scheme.palette,(DARK,LIGHT)[i%2])
        for key,pair in zip(COLOUR_SCHEME_ORDER[6:],DONOR):
            scheme=COLOUR_SCHEMES[key]; p=scheme.palette
            self.assertEqual((p['normal'],p['base']),pair)
            self.assertEqual(scheme.mode,'mono')
            self.assertEqual(set(p),set(DARK))
            self.assertEqual(len({p['base'],p['selection'],p['difference']}),3)
            for fg,bg in [('normal','base'),('header_text','header'),('offset','base'),('selected_text','selection'),('normal','difference'),('missing','difference'),('missing','base')]:
                self.assertGreaterEqual(contrast(p[fg],p[bg]),4.5,(key,fg,bg))
    def test_forward_reverse_wrap(self):
        for i,key in enumerate(COLOUR_SCHEME_ORDER):
            for d in (-1,1):
                self.assertEqual(next_colour_scheme(key,d),COLOUR_SCHEME_ORDER[(i+d)%14])
                self.assertEqual(next_colour_scheme(next_colour_scheme(key,d),-d),key)
    def test_all_six_legacy_settings_and_pins_migrate(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            path=config_path(); path.parent.mkdir(parents=True,exist_ok=True)
            for side in ('dark','light'):
                for mode,prefix in [('off','beespector_mono'),('character_classes','character_classes'),('detected_strings','detected_strings')]:
                    path.write_text(json.dumps({'canvas_scheme':side,'text_colour_mode':mode,'application_theme':'light','retro_theme':True,'global_toolbar_shortcuts':['canvas_toggle','canvas_dark','text_off','text_classes','text_strings','byte_library']}))
                    old=load_settings(); self.assertEqual(old['colour_scheme'],prefix+'_'+side)
                    self.assertEqual(old['global_toolbar_shortcuts'],['next_colour_scheme','colour_beespector_mono_'+side,'colour_character_classes_'+side,'colour_detected_strings_'+side,'byte_library'])
                    self.assertEqual((old['application_theme'],old['retro_theme']),('light',True))
                    save_settings(old,baseline=old); raw=json.loads(path.read_text())
                    self.assertNotIn('canvas_scheme',raw); self.assertNotIn('text_colour_mode',raw)
                    self.assertEqual(raw['colour_scheme'],prefix+'_'+side)
                    self.assertEqual(load_settings(),old)
    def test_every_scheme_persists_and_theme_merge_is_independent(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            self.assertEqual(load_settings()['colour_scheme'],DEFAULT_COLOUR_SCHEME)
            for key in COLOUR_SCHEME_ORDER:
                old=load_settings(); save_settings(dict(old,colour_scheme=key),baseline=old)
                save_settings({'application_theme':'light','retro_theme':True},baseline=old)
                self.assertEqual(load_settings()['colour_scheme'],key)
            path=config_path(); raw=json.loads(path.read_text()); raw['colour_scheme']=['invalid']; path.write_text(json.dumps(raw))
            self.assertEqual(load_settings()['colour_scheme'],DEFAULT_COLOUR_SCHEME)
    def test_window_dispatch_includes_hidden_secondary(self):
        first,second=Mock(),Mock(); actions={k:Mock() for k in COLOUR_SCHEME_ORDER}
        obj=SimpleNamespace(settings={'colour_scheme':COLOUR_SCHEME_ORDER[0]},colour_actions=actions,_all_views=lambda:[first,second],_save=Mock())
        set_scheme=method('app.py','BeespectorWindow','set_colour_scheme',COLOUR_SCHEMES=COLOUR_SCHEMES)
        obj.set_colour_scheme=lambda k:set_scheme(obj,k)
        cycle=method('app.py','BeespectorWindow','cycle_colour_scheme',next_colour_scheme=next_colour_scheme)
        cycle(obj,-1); self.assertEqual(obj.settings['colour_scheme'],COLOUR_SCHEME_ORDER[-1])
        for view in (first,second): view.set_colour_scheme.assert_called_once_with(COLOUR_SCHEME_ORDER[-1])
        actions[COLOUR_SCHEME_ORDER[-1]].setChecked.assert_called_with(True)
        obj._save.assert_called_once_with()
        cycle(obj,1); self.assertEqual(obj.settings['colour_scheme'],COLOUR_SCHEME_ORDER[0])
    def test_rendering_modes_and_visible_cache_invalidation(self):
        from beespector.color_engine import byte_class
        fn=method('hex_view.py','HexView','_byte_colour_key',COLOUR_SCHEMES=COLOUR_SCHEMES,byte_class=byte_class)
        setter=method('hex_view.py','HexView','set_colour_scheme',COLOUR_SCHEMES=COLOUR_SCHEMES)
        v=SimpleNamespace(colour_scheme=DEFAULT_COLOUR_SCHEME,_invalidate_visible_cache=Mock(),viewport=Mock())
        for key in COLOUR_SCHEME_ORDER:
            setter(v,key)
            if COLOUR_SCHEMES[key].mode=='mono':
                for n in range(256): self.assertEqual(fn(v,n,True),'normal')
            elif COLOUR_SCHEMES[key].mode=='detected_strings': self.assertEqual(fn(v,65,True),'string')
            else: self.assertEqual(fn(v,0,False),'nul')
        self.assertEqual(v._invalidate_visible_cache.call_count,14)

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live colour scheme acceptance pending')
class QtColourSchemes014(unittest.TestCase):
    def test_all_appearances_hidden_secondary_and_menu_selection(self):
        from beespector.app import BeespectorWindow
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            w=BeespectorWindow()
            try:
                w.show(); secondary=w._make_compared_pane(); w._set_compare_panel_visible(False)
                for retro in (False,True):
                    for theme in ('dark','light'):
                        w.set_application_theme(theme); w.toggle_retro_theme(retro); w._apply_queued_shell_theme()
                        for key in COLOUR_SCHEME_ORDER:
                            w.colour_actions[key].trigger(); qt.processEvents()
                            self.assertEqual(w.view.colour_scheme,key)
                            self.assertEqual(secondary.view.colour_scheme,key)
                            self.assertEqual([k for k,a in w.colour_actions.items() if a.isChecked()],[key])
                            self.assertTrue(secondary.isHidden())
                w.a_next_colour.trigger(); self.assertEqual(w.view.colour_scheme,COLOUR_SCHEME_ORDER[0]); w.a_previous_colour.trigger()
                self.assertEqual(load_settings()['colour_scheme'],COLOUR_SCHEME_ORDER[-1])
            finally: w.close(); qt.processEvents()
