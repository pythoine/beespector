import json
import unittest
from pathlib import Path
from beespector import (
    APP_NAME, APP_VERSION, APP_ID, COMPONENT_ID, PACKAGE_NAME,
    EXECUTABLE_NAME, APPSTREAM_ID, DESKTOP_FILE_ID, ORGANISATION,
)

ROOT = Path(__file__).resolve().parents[2]


class ContractTests(unittest.TestCase):
    def test_identity(self):
        self.assertEqual((APP_NAME, APP_VERSION), ("Beespector", "1.0.4"))
        self.assertEqual((APP_ID, COMPONENT_ID, PACKAGE_NAME, EXECUTABLE_NAME), ("beespector",)*4)
        self.assertEqual(APPSTREAM_ID, "io.github.brunonlinespace.beespector")
        self.assertEqual(DESKTOP_FILE_ID, "io.github.brunonlinespace.beespector.desktop")
        self.assertEqual(ORGANISATION, "brunonlinespace")
        marker=(ROOT.parent/"main.py").read_text(encoding="utf-8")
        self.assertIn("DEV_DROP_COMPONENT_ID: beespector", marker)
        identity=json.loads((ROOT/"identity.json").read_text(encoding="utf-8"))
        self.assertEqual(identity["component_id"], "beespector")
        self.assertEqual(identity["appstream_id"], APPSTREAM_ID)
        for path in ROOT.rglob("*"):
            if not path.is_file() or path.suffix not in {".py",".md",".json",".desktop",".xml",".sh"}:
                continue
            text=path.read_text(encoding="utf-8",errors="ignore").lower()
            if path.relative_to(ROOT).as_posix() in {"appearance.py","docs/CHANGELOG.md","docs/RELEASE_NOTES.md","docs/RELEASE_AUDIT.md"}:
                text=text.replace("porta"+"pad 1.1.6", "").replace("porta"+"pad 1.1.9", "")
            self.assertNotIn("porta"+"pad",text,str(path))

    def test_distribution_metadata(self):
        manifest=json.loads((ROOT.parent/"suite-pythoine-component.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"],APP_VERSION)
        self.assertEqual(manifest["repository"],"https://github.com/pythoine/beespector")
        self.assertEqual(manifest["publisher_id"],ORGANISATION)
        self.assertEqual(manifest["publisher"],ORGANISATION)
        self.assertEqual(manifest["id"],COMPONENT_ID)
        self.assertEqual(manifest["component_kind"],"reader")
        self.assertEqual(manifest["portable_command"],["main.py"])
        self.assertEqual(manifest["extensions"],[])
        self.assertEqual(manifest["capabilities"],{"routing":False,"open":True,"create":False})
        self.assertEqual(manifest["desktop_id"]+".desktop",DESKTOP_FILE_ID)
        self.assertEqual(manifest["appstream_id"],APPSTREAM_ID)
        self.assertEqual(manifest["project_license"],"GPL-3.0-or-later")
        self.assertEqual(manifest["metadata_license"],"CC0-1.0")
        self.assertEqual(manifest["desktop_categories"],["Utility","Viewer"])
        self.assertEqual(manifest["mime_types"],["application/octet-stream"])
        self.assertEqual(manifest["startup_wm_class"],EXECUTABLE_NAME)
        self.assertEqual(manifest["packaging_requirements"],{"runtime_resources":["beespector/LICENSE"]})
        self.assertTrue((ROOT/"LICENSE").is_file())
        self.assertTrue((ROOT.parent/manifest["icon"]).is_file())

    def test_byte_engine_has_no_write_flags(self):
        text=(ROOT/"byte_source.py").read_text(encoding="utf-8")
        for forbidden in ("O_WRONLY","O_RDWR","pwrite(","truncate(","write("):
            self.assertNotIn(forbidden,text)

    def test_no_heavy_qt_modules(self):
        runtime=[ROOT/n for n in ("app.py","command_bar.py","hex_view.py","dialogs.py","byte_source.py","search_engine.py","signatures.py","formatting.py","settings.py","color_engine.py","metadata.py")]
        text="\n".join(p.read_text(encoding="utf-8",errors="ignore") for p in runtime)
        for forbidden in ("QtWebEngine","QtPdf","QtPrintSupport"):
            self.assertNotIn(forbidden,text)

    def test_exp10_per_pane_action_surface(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        bar=(ROOT/"command_bar.py").read_text(encoding="utf-8")
        self.assertIn('("File",[[self.a_open',app)
        self.assertIn('("Edit",[[self.a_select_all',app)
        self.assertIn('("Inspect",[[self.a_goto',app)
        self.assertNotIn('("View",[[',app)
        self.assertIn('max_rows=1',app)
        self.assertIn('allow_collapse=False',app)
        self.assertIn('button_pressed=lambda:window._activate_pane(self)',app)
        self.assertIn('ScrollBarAsNeeded',bar)
        self.assertIn('setAutoRaise(False)',bar)
        self.assertIn('setFixedSize(52, 52)',bar)
        self.assertIn('setIconSize(QSize(32, 32))',bar)
        self.assertIn('ToolButtonIconOnly',bar)
        self.assertIn('def _cycle',bar)
        self.assertIn('pixelDelta()',bar)
        self.assertIn('QEvent.Type.TouchUpdate',bar)
        self.assertIn('WA_AcceptTouchEvents',bar)
        self.assertNotIn('and self._has_overflow()',bar)
        self.assertIn('QShortcut(QKeySequence("Ctrl+Tab")',app)
        self.assertIn('QShortcut(QKeySequence("Ctrl+Shift+Tab")',app)
        self.assertNotIn('Cycle Bytes per Row',app)

    def test_exp14_global_menubar_and_toolbar_alignment(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        self.assertIn('mb=self.menuBar(); mb.clear()',app)
        self.assertIn('for menu in (self.file_menu,self.edit_menu,self.inspect_menu,self.tools_menu,self.view_menu,self.help_menu): mb.addMenu(menu)',app)
        self.assertIn('GlobalToolBar((("Tools",self.tools_menu),("View",self.view_menu),("Help",self.help_menu))',app)
        self.assertIn('self.compared_file_menu=self.file_menu.addMenu("Secondary File")',app)
        self.assertIn('self.compared_edit_menu=self.edit_menu.addMenu("Edit Secondary")',app)
        self.assertIn('self.compared_inspect_menu=self.inspect_menu.addMenu("Inspect Secondary")',app)
        self.assertIn('setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)',app)
        self.assertIn('self.a_show_global_toolbar',app); self.assertIn('self.a_show_shortcuts_bar',app)
        self.assertIn('global_toolbar_visible',app); self.assertIn('shortcuts_bar_visible',app)
        self.assertIn('Add More Shortcuts…',app); self.assertIn('Reset Shortcut Toolbar',app)
        self.assertIn('GlobalShortcutStrip',app); self.assertIn('setIconSize(QSize(28,28))',app)
        self.assertIn('content_lay.addWidget(self.global_toolbar,0)',app)

    def test_fixed_find_and_library_contract(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        settings=(ROOT/"settings.py").read_text(encoding="utf-8")
        self.assertIn('self.search_bar=SearchBar(self)',app)
        self.assertIn('self.search_bar.findAllRequested.connect',app)
        self.assertNotIn('FindDialog',app)
        self.assertNotIn('Find — Floating',app)
        self.assertNotIn('find_layout',settings)
        self.assertIn('Floating Only',app)
        self.assertIn('Left Sidebar',app)
        self.assertIn('Right Sidebar',app)
        self.assertIn('self.tools_menu.addAction(self.a_library)',app)
        self.assertIn('library_settings=self.tools_menu.addMenu("Library Settings")',app)
        self.assertNotIn('self.a_library]]),',app)
        self.assertIn('self._outer_splitter=QSplitter',app)
        self.assertIn('"library_sidebar_width": 320',settings)
        self.assertIn('self._library_sidebar_width=max(240,min(420,self._library_sidebar.width()))',app)
        self.assertIn('self._library_sidebar.setMinimumWidth(240); self._library_sidebar.setMaximumWidth(420)',app)
        self.assertIn('QSplitter(Qt.Orientation.Vertical,self)', (ROOT/"dialogs.py").read_text(encoding="utf-8"))

    def test_compare_layout_and_primary_role_contract(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        settings=(ROOT/"settings.py").read_text(encoding="utf-8")
        self.assertIn('Switch to Side by Side',app)
        self.assertIn('Switch to Stacked',app)
        self.assertIn('Swap Left ↔ Right',app)
        self.assertIn('Swap Top ↔ Bottom',app)
        self.assertIn('self.a_make_primary=self._act("Make Primary"',app)
        self.assertIn('def make_active_primary',app)
        self.assertIn('self._primary_pane,self._compared_pane=self._compared_pane,self._primary_pane',app)
        self.assertIn('self.settings["compare_swapped"]=not bool(self.settings.get("compare_swapped",False))',app)
        self.assertIn('Closing the semantic Primary while a real Compared file exists',app)
        self.assertIn('"compare_layout": "side_by_side"',settings)
        self.assertIn('"compare_swapped": False',settings)
        self.assertIn('class EqualLockedSplitter(QSplitter)',app)
        self.assertIn('handle.setEnabled(False)',app)
        self.assertIn('self._pane_splitter=EqualLockedSplitter',app)
        self.assertIn('self.compare_settings_menu=self.tools_menu.addMenu("Compare Settings")',app)
        self.assertIn('self.view_menu.addAction(self.a_ascii); self.view_menu.addAction(self.a_columns)',app)
        self.assertIn('for i,key in enumerate(COLOUR_SCHEME_ORDER):',app)
        self.assertIn('if i in (4,6): colours.addSeparator()',app)
        self.assertNotIn('addMenu("Text Canvas")',app)

    def test_status_and_inspection_features_retained(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        dialogs=(ROOT/"dialogs.py").read_text(encoding="utf-8")
        settings=(ROOT/"settings.py").read_text(encoding="utf-8")
        for term in ("Selection Inspector","Selected Range Checksums","Strings Finder","Repeated Byte Runs","Export Selection","Find All Current Search","Hex + Decimal","Add Bookmark","Manage Bookmarks","Copy Offset + Bytes","Byte Library"):
            self.assertIn(term,app)
        self.assertNotIn('self.hash_label=QLabel("Not calculated"',dialogs)
        self.assertIn('"status_bar_visible": True',settings); self.assertIn('"global_toolbar_shortcuts": list(DEFAULT_GLOBAL_SHORTCUTS)',settings); self.assertIn('"global_toolbar_visible": True',settings); self.assertIn('"shortcuts_bar_visible": True',settings)
        self.assertIn('"status_bar_visible":not self.statusBar().isHidden()',app)
        self.assertIn('status_visible=bool(self.settings.get("status_bar_visible",True))',app)
        self.assertTrue((ROOT/"analysis_tools.py").is_file())
        self.assertTrue((ROOT/"bookmarks.py").is_file())

    def test_exp10_toolbar_icon_assets_and_global_scope(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        icons=ROOT/"assets"/"toolbar"
        self.assertTrue((ROOT/"toolbar_icons.py").is_file())
        for theme in ("dark","light"):
            for name,size in (("open",32),("selection_inspector",32),("find",24),("compare_now",24),("side_by_side",24),("library_left",24),("documentation",24)):
                self.assertTrue((icons/theme/f"{name}-{size}.png").is_file())
        catalog=app[app.index('def _global_shortcut_catalog'):app.index('def _global_action_map')]
        for pane_only in ('self.a_open','self.a_copy','self.a_inspector','self.a_find','self.a_find_all'):
            self.assertNotIn(pane_only,catalog)
        for global_action in ('self.a_status','self.a_compare_now','self.a_docs','self.a_library','self.a_next_colour'):
            self.assertIn(global_action,catalog)
        self.assertNotIn('self.canvas_actions["dark"]',catalog)
        self.assertNotIn('self.canvas_actions["light"]',catalog)
        for theme in ("dark","light"):
            for n in (8,16,32):
                for size in (24,32):
                    self.assertTrue((icons/theme/f"bpr_{n}-{size}.png").is_file())

    def test_compare_rescue_retained(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        view=(ROOT/"hex_view.py").read_text(encoding="utf-8")
        engine=(ROOT/"compare_engine.py").read_text(encoding="utf-8")
        settings=(ROOT/"settings.py").read_text(encoding="utf-8")
        for term in ("Open Secondary File…","Compare Now","Difference Index Limit…","Previous Difference","Next Difference","Differences…","Comparison Summary…","End Comparison"):
            self.assertIn(term,app)
        self.assertIn('self.a_compare_panel=self._act("Compare Panel",self.toggle_compared_panel,"F3",checkable=True)',app)
        self.assertIn('self.a_info=self._act("File Information / Metadata…",self.show_info,"F4")',app)
        self.assertIn('self.a_compare=self._act("Open Secondary File…",self.compare_dialog,"Ctrl+Shift+O")',app)
        self.assertIn('self.a_columns=self._act("Show Column Identifiers",self.toggle_column_identifiers,"Ctrl+Alt+Shift+I",checkable=True)',app)
        self.assertIn('shortcut={8:"Ctrl+1",16:"Ctrl+2",32:"Ctrl+3"}[n]',app)
        for direction,key in (("left","Ctrl+H"),("down","Ctrl+J"),("up","Ctrl+K")):
            self.assertIn(f'move_primary_panel("{direction}")',app); self.assertIn(f'"{key}"',app)
        self.assertIn('self.a_primary_right=self._act("Move Primary Right",lambda:self.move_primary_panel("right"),"Ctrl+L")',app)
        self.assertIn('self.a_library=self._act("Byte Library",self.show_library,"F9",checkable=True)',app)
        self.assertIn('self.a_compare_now=self._act("Compare Now",self._compare_button_clicked,"F5")',app)
        self.assertIn('self.a_compare_end=self._act("End Comparison",self.end_comparison,"Ctrl+Shift+W")',app)
        self.assertIn('setOpaqueResize(False)',app)
        self.assertNotIn('Drag and drop to compare files…',app)
        self.assertIn('mods & Qt.KeyboardModifier.ControlModifier',app)
        self.assertIn('"compare_index_limit": 10000',settings)
        for term in ('VisibleDifferenceProvider','difference_mask','int.from_bytes','find_next_difference_start','find_previous_difference_start'):
            self.assertIn(term,engine)
        self.assertIn('set_difference_provider',view)
        self.assertIn('_visible_block',view)
        for forbidden in ("O_WRONLY","O_RDWR","pwrite(","truncate(","write("):
            self.assertNotIn(forbidden,engine)

    def test_exp11_interaction_refinements(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        dialogs=(ROOT/"dialogs.py").read_text(encoding="utf-8")
        settings=(ROOT/"settings.py").read_text(encoding="utf-8")
        self.assertIn('self.a_next=self._act("Find Next",lambda:self.repeat_find("forward"))',app)
        self.assertIn('self.a_prev=self._act("Find Previous",lambda:self.repeat_find("backward"))',app)
        self.assertIn('self.view.setParent(self); lay.addWidget(self.view,1)\n        lay.addWidget(self.search_bar,0)',app)
        self.assertIn('self._display=f"…/{parent}/{p.name}"',app)
        self.assertIn('self.setToolTip(self._path)',app)
        self.assertIn('"library_visible": False',settings)
        self.assertIn('self.a_library=self._act("Byte Library",self.show_library,"F9",checkable=True)',app)
        self.assertIn('self._library_close=QToolButton',app)
        self.assertIn('def set_library_visible',app)
        self.assertIn('def _sync_library_actions',app)
        self.assertIn('closed=pyqtSignal()',dialogs)
        self.assertNotIn('self._items=[]',dialogs)
        self.assertIn('for i in range(self.tree.topLevelItemCount())',dialogs)
        master=ROOT/"assets"/"icons"/"beespector-master.png"
        self.assertEqual(__import__('hashlib').sha256(master.read_bytes()).hexdigest(),"0dea51122d069c3d97922d14657189bba859f4a4747ca92a776f54004e2b98ed")


    def test_exp12_dual_pane_ownership_and_navigation(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        bar=(ROOT/"command_bar.py").read_text(encoding="utf-8")
        view=(ROOT/"hex_view.py").read_text(encoding="utf-8")
        self.assertIn('self.a_entropy=self._act("Entropy…",self.show_entropy,"Ctrl+E")',app)
        self.assertIn('def _attach_pane_dialogs(self,pane):',app)
        self.assertIn('pane.info_d=FileInfoDialog(pane,protected_sources=_open_sources,job_owner=self)',app)
        self.assertIn('pane.entropy_d=SimpleReportDialog',app)
        self.assertIn('pane.inspector_d=SelectionInspectorDialog(pane)',app)
        self.assertNotIn('self.info_d=FileInfoDialog',app)
        self.assertNotIn('self.entropy_d=SimpleReportDialog',app)
        self.assertIn('pane.view.center_on_offset(int(result))',app)
        self.assertIn('def center_on_offset(self, offset: int):',view)
        self.assertIn('max_top=max(0,total-visible)',view)
        self.assertLess(app.index('content_lay.addWidget(self.global_toolbar,0)'),app.index('content_lay.addWidget(self._pane_splitter,1)'))
        self.assertNotIn('setStyleSheet(',bar)
        self.assertNotIn('self.setMinimumHeight(40)',bar)
        self.assertIn('self.tabAt(QPoint(',bar)
        self.assertIn('self._touch_swiped',bar)
        self.assertIn('self.a_detach=self._act("Detach File",self.detach_file,"Ctrl+Shift+T")',app)
        self.assertIn('def detach_file(self):',app)
        self.assertIn('App Drag-and-Drop',app)
        self.assertIn('Opens on Active Window',app)
        self.assertIn('Opens on New Window',app)
        self.assertNotIn('addMenu("Behaviour")',app)

    def test_exp14_r2_shortcut_and_ui_revision(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        bar=(ROOT/"command_bar.py").read_text(encoding="utf-8")
        exacts=(
            'self.a_reload=self._act("Reload",self.reload_file,"Shift+F5")',
            'self.a_open_folder=self._act("Open Containing Folder",self.open_containing_folder)',
            'self.a_make_primary=self._act("Make Primary",self.make_active_primary,"Ctrl+Shift+P")',
            'self.a_strings=self._act("Strings Finder…",self.show_strings,"Ctrl+Shift+S")',
            'self.a_runs=self._act("Repeated Byte Runs…",self.show_repeated_runs,"Ctrl+R")',
            'self.a_checksums=self._act("Selected Range Checksums…",self.show_selection_checksums,"Ctrl+X")',
            'self.a_compare_list=self._act("Differences…",self.show_differences,"Ctrl+D")',
            'self.a_compare_summary=self._act("Comparison Summary…",self.show_compare_summary,"Ctrl+S")',
            'self.a_library=self._act("Byte Library",self.show_library,"F9",checkable=True)',
            'self.a_primary_right=self._act("Move Primary Right",lambda:self.move_primary_panel("right"),"Ctrl+L")',
            'self.a_compare=self._act("Open Secondary File…",self.compare_dialog,"Ctrl+Shift+O")',
        )
        for exact in exacts: self.assertIn(exact,app)
        for exact in ('("hex","Hexadecimal","Ctrl+Alt+Shift+1")','("decimal","Decimal","Ctrl+Alt+Shift+2")','("both","Hex + Decimal","Ctrl+Alt+Shift+3")'):
            self.assertIn(exact,app)
        for name,key in (("Global Toolbar","Ctrl+Alt+Shift+G"),("Action Toolbars","Ctrl+Alt+Shift+T"),("Shortcut Toolbar","Ctrl+Alt+Shift+S"),("Search Bars","Ctrl+Alt+Shift+F")):
            self.assertIn(name,app); self.assertIn(key,app)
        self.assertIn('self.library_group=QActionGroup(self); self.library_group.setExclusive(True)',app)
        self.assertIn('a.setChecked(key==layout)',app)
        self.assertIn('font_size.addAction(self.a_zoom_reset); font_size.addSeparator(); font_size.addAction(self.a_zoom_in); font_size.addAction(self.a_zoom_out)',app)
        self.assertIn('can_make_primary=bool(active is self._compared_pane',app)
        self.assertIn('pane.make_primary_action.setEnabled(bool(pane is self._compared_pane',app)
        self.assertIn('self.a_ascii=self._act("Show ASCII",self.toggle_ascii,"Ctrl+Alt+Shift+A",checkable=True)',app)
        self.assertIn('lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)',app)
        self.assertIn('self.shortcut_toolbar.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)',app)
        self.assertIn('lay.addWidget(self.shortcut_toolbar,0); lay.addStretch(1)',app)
        self.assertIn('shortcutDisplay',bar)
        self.assertNotIn('setStyleSheet(',app)
        self.assertNotIn('setStyleSheet(',bar)

    def test_about_and_shortcuts(self):
        dialogs=(ROOT/"dialogs.py").read_text(encoding="utf-8")
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        self.assertIn("Friendly. Fast. Focused.",dialogs)
        self.assertIn("QKeySequence.SequenceFormat.NativeText",dialogs)
        self.assertIn('class KeyboardShortcutsDialog(QDialog):',dialogs)
        self.assertIn('self.resize(700,560)',dialogs)
        self.assertIn('Search commands or shortcuts',dialogs)
        self.assertIn('self.category=ThemedComboBox',dialogs)
        self.assertIn('setHorizontalHeaderLabels([\"Command\",\"Shortcut\"])',dialogs)
        self.assertIn('No matching shortcuts.',dialogs)
        self.assertIn('(\"Next Action Tab\"',app)
        self.assertIn('(\"Previous Action Tab\"',app)
