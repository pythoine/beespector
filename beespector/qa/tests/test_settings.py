import json, os, tempfile, unittest


class SettingsTests(unittest.TestCase):
    def test_private_and_old_toolbar_state_are_not_migrated(self):
        with tempfile.TemporaryDirectory() as td:
            old=os.environ.get("XDG_CONFIG_HOME"); os.environ["XDG_CONFIG_HOME"]=td
            try:
                from beespector.settings import config_path, load_settings, save_settings
                p=config_path(); p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps({"recent_files":["/secret/a.bin"],"window_state":"deadbeef","global_toolbar_visible":False,"main_toolbar_visible":False,"toolbar_position":"bottom","find_toolbar_visible":False,"find_layout":"floating","bar_layout":"find_top","show_ascii":False}),encoding="utf-8")
                data=load_settings(); self.assertNotIn("recent_files",data); self.assertNotIn("window_state",data); self.assertFalse(data["global_toolbar_visible"]); self.assertNotIn("main_toolbar_visible",data); self.assertNotIn("toolbar_position",data); self.assertNotIn("find_layout",data); self.assertNotIn("bar_layout",data); self.assertFalse(data["show_ascii"]); self.assertTrue(data["search_bars_visible"])
                save_settings(data); saved=json.loads(p.read_text(encoding="utf-8")); self.assertNotIn("recent_files",saved); self.assertNotIn("window_state",saved); self.assertIn("global_toolbar_visible",saved); self.assertNotIn("find_layout",saved); self.assertNotIn("bar_layout",saved)
            finally:
                if old is None: os.environ.pop("XDG_CONFIG_HOME",None)
                else: os.environ["XDG_CONFIG_HOME"]=old

    def test_exp10_layout_defaults(self):
        from beespector.settings import defaults, DEFAULT_GLOBAL_SHORTCUTS
        d=defaults(); self.assertTrue(d["status_bar_visible"]); self.assertTrue(d["global_toolbar_visible"]); self.assertTrue(d["shortcuts_bar_visible"]); self.assertTrue(d["action_toolbars_visible"]); self.assertTrue(d["search_bars_visible"]); self.assertEqual(d["global_toolbar_shortcuts"],list(DEFAULT_GLOBAL_SHORTCUTS)); self.assertEqual(d["compare_layout"],"side_by_side"); self.assertFalse(d["compare_swapped"]); self.assertEqual(d["library_layout"],"floating"); self.assertEqual(d["library_sidebar_width"],320)

    def test_compare_layout_validation(self):
        from beespector.settings import load_settings, config_path
        with tempfile.TemporaryDirectory() as td:
            old=os.environ.get("XDG_CONFIG_HOME"); os.environ["XDG_CONFIG_HOME"]=td
            try:
                p=config_path(); p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps({"compare_layout":"stacked","compare_swapped":True,"library_sidebar_width":444}),encoding="utf-8")
                data=load_settings(); self.assertEqual(data["compare_layout"],"stacked"); self.assertTrue(data["compare_swapped"]); self.assertEqual(data["library_sidebar_width"],420)
                p.write_text(json.dumps({"compare_layout":"diagonal","library_sidebar_width":1}),encoding="utf-8")
                data=load_settings(); self.assertEqual(data["compare_layout"],"side_by_side"); self.assertEqual(data["library_sidebar_width"],240)
            finally:
                if old is None: os.environ.pop("XDG_CONFIG_HOME",None)
                else: os.environ["XDG_CONFIG_HOME"]=old

    def test_offset_and_precision_defaults(self):
        from beespector.settings import defaults
        d=defaults(); self.assertEqual(d["offset_mode"],"hex"); self.assertTrue(d["show_column_identifiers"])

    def test_custom_row_width(self):
        from beespector.settings import load_settings, config_path
        with tempfile.TemporaryDirectory() as td:
            old=os.environ.get("XDG_CONFIG_HOME"); os.environ["XDG_CONFIG_HOME"]=td
            try:
                p=config_path(); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps({"bytes_per_row":24,"show_column_identifiers":False}),encoding="utf-8")
                data=load_settings(); self.assertEqual(data["bytes_per_row"],24); self.assertFalse(data["show_column_identifiers"])
            finally:
                if old is None: os.environ.pop("XDG_CONFIG_HOME",None)
                else: os.environ["XDG_CONFIG_HOME"]=old

    def test_drop_behaviour_and_compare_index_validation(self):
        from beespector.settings import defaults, load_settings, config_path
        self.assertEqual(defaults()["drop_behavior"],"active"); self.assertEqual(defaults()["compare_index_limit"],10000)
        with tempfile.TemporaryDirectory() as td:
            old=os.environ.get("XDG_CONFIG_HOME"); os.environ["XDG_CONFIG_HOME"]=td
            try:
                p=config_path(); p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps({"drop_behavior":"compare","compare_index_limit":500000}),encoding="utf-8")
                data=load_settings(); self.assertEqual(data["drop_behavior"],"active"); self.assertEqual(data["compare_index_limit"],500000)
                p.write_text(json.dumps({"drop_behavior":"new","compare_index_limit":0}),encoding="utf-8")
                data=load_settings(); self.assertEqual(data["drop_behavior"],"new"); self.assertEqual(data["compare_index_limit"],0)
                p.write_text(json.dumps({"compare_index_limit":-9}),encoding="utf-8")
                self.assertEqual(load_settings()["compare_index_limit"],10000)
            finally:
                if old is None: os.environ.pop("XDG_CONFIG_HOME",None)
                else: os.environ["XDG_CONFIG_HOME"]=old
