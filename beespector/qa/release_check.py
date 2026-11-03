#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, re, xml.etree.ElementTree as ET
from pathlib import Path
from beespector import APP_NAME, APP_VERSION, APP_ID, APPSTREAM_ID, DESKTOP_FILE_ID

root=Path(__file__).resolve().parents[2]
pkg=root/'beespector'
errors=[]
def need(cond,msg):
    if not cond: errors.append(msg)

need((APP_NAME,APP_VERSION,APP_ID)==('Beespector','0.0.4','beespector'),'application identity/version mismatch')
need(set(p.name for p in root.iterdir() if p.name!='__pycache__')=={'README.md','main.py','suite-pythoine-component.json','beespector'},'portable root must contain README.md, main.py, suite-pythoine-component.json and beespector/')
ident_path=pkg/'identity.json'; need(ident_path.is_file(),'missing source identity manifest')
if ident_path.is_file():
    ident=json.loads(ident_path.read_text(encoding='utf-8'))
    need(ident.get('component_id')=='beespector','identity manifest component id mismatch')
    need(ident.get('appstream_id')==APPSTREAM_ID,'identity manifest AppStream id mismatch')
    need(ident.get('desktop_file')==DESKTOP_FILE_ID,'identity manifest desktop id mismatch')
main=(root/'main.py').read_text(encoding='utf-8')
need('DEV_DROP_COMPONENT_ID: beespector' in main,'main.py missing stable Dev Drop source marker')
app=(pkg/'app.py').read_text(encoding='utf-8')
dialogs=(pkg/'dialogs.py').read_text(encoding='utf-8')
settings=(pkg/'settings.py').read_text(encoding='utf-8')
bar=(pkg/'command_bar.py').read_text(encoding='utf-8')
compare=(pkg/'compare_engine.py').read_text(encoding='utf-8')
hexview=(pkg/'hex_view.py').read_text(encoding='utf-8')

for term in ('app.setApplicationDisplayName(APP_NAME)','app.setOrganizationName(ORGANISATION)','app.setOrganizationDomain(ORGANISATION_DOMAIN)','app.setDesktopFileName(APPSTREAM_ID)'):
    need(term in app,f'Qt identity missing: {term}')
for path in root.rglob('*'):
    if not path.is_file() or path.suffix.lower() not in {'.py','.md','.json','.desktop','.xml','.sh','.spec'}: continue
    text=path.read_text(encoding='utf-8',errors='ignore')
    need(re.search(r'\bporta'+'pad'+r'\b',text,re.I) is None,f'stale donor-reader identity in {path.relative_to(root)}')

# Packaging identity/version.
desktop=pkg/'packaging/appimage'/DESKTOP_FILE_ID
need(desktop.is_file(),'canonical AppStream-named desktop file missing')
if desktop.is_file():
    d=desktop.read_text(encoding='utf-8')
    for term in ('Name=Beespector','Exec=beespector %F','Icon=beespector','StartupWMClass=beespector'):
        need(term in d,f'desktop identity missing {term}')
meta=pkg/'packaging/appimage/io.github.brunonlinespace.beespector.metainfo.xml'
need(meta.is_file(),'metainfo missing')
if meta.is_file():
    ET.parse(meta); xml=meta.read_text(encoding='utf-8')
    need(f'<id>{APPSTREAM_ID}</id>' in xml,'AppStream id mismatch')
    need(f'<launchable type="desktop-id">{DESKTOP_FILE_ID}</launchable>' in xml,'AppStream launchable mismatch')
    need('version="0.0.4"' in xml and 'date="2026-11-02"' in xml,'AppStream release version/date mismatch')

# Expanded file-signature knowledge.
from beespector.signatures import SIGNATURES
need(len(SIGNATURES)>=250,'expanded file signature catalogue is unexpectedly small')
_sig_names={s.name for s in SIGNATURES}
for name in ('DICOM','ISO 9660 image','Binary glTF','HEIF image','DuckDB database','Ion binary encoding'):
    need(name in _sig_names,f'missing expanded signature knowledge: {name}')
need((pkg/'docs/FILE_SIGNATURE_REFERENCE.md').is_file(),'file-signature provenance/reference document missing')

# Strict read-only contracts.
source=(pkg/'byte_source.py').read_text(encoding='utf-8')
for forbidden in ('O_WRONLY','O_RDWR','pwrite(','truncate(','write('):
    need(forbidden not in source,f'ByteSource exposes write primitive: {forbidden}')
    need(forbidden not in compare,f'compare engine exposes write primitive: {forbidden}')
need('Open Recent' not in app,'privacy contract forbids Open Recent')
for forbidden in ('QtWebEngine','QtPdf','QtPrintSupport'):
    runtime='\n'.join((pkg/n).read_text(encoding='utf-8',errors='ignore') for n in ('app.py','command_bar.py','hex_view.py','dialogs.py','byte_source.py','metadata.py'))
    need(forbidden not in runtime,f'heavy Qt module present: {forbidden}')

# exp14 real QMenuBar + mirrored global toolbar.
need('mb=self.menuBar(); mb.clear()' in app,'real application QMenuBar not restored')
need('for menu in (self.file_menu,self.edit_menu,self.inspect_menu,self.tools_menu,self.view_menu,self.help_menu): mb.addMenu(menu)' in app,'global menu order/alignment mismatch')
for term in ('self.compared_file_menu=self.file_menu.addMenu("Compared File")','self.compared_edit_menu=self.edit_menu.addMenu("Edit Compared")','self.compared_inspect_menu=self.inspect_menu.addMenu("Inspect Compared")'):
    need(term in app,f'Compared pane global submenu missing: {term}')
need('GlobalToolBar((("Tools",self.tools_menu),("View",self.view_menu),("Help",self.help_menu))' in app,'raised Global Toolbar must be Tools/View/Help')
need('self.a_show_global_toolbar' in app and 'self.a_show_shortcuts_bar' in app,'Global/Shortcuts toolbar visibility actions missing')
need('"global_toolbar_visible": True' in settings and '"shortcuts_bar_visible": True' in settings,'Global/Shortcuts visibility defaults missing')
need('set_menu_buttons_visible' in app and 'set_shortcuts_visible' in app,'independent Global/Shortcuts visibility implementation missing')
need('lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)' in app,'Global Toolbar layout must be explicitly left aligned')
need('self.shortcut_toolbar.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)' in app,'Global shortcut strip must not consume all horizontal space')
need('lay.addWidget(self.shortcut_toolbar,0); lay.addStretch(1)' in app,'Global Toolbar must leave unused width to the right')

# Tools menu structure from bee.md.
for term in ('self.tools_menu=QMenu("Tools",self)','self.tools_menu.addAction(self.a_compare_panel)','self.tools_menu.addAction(self.a_compare)','self.tools_menu.addAction(self.a_compare_now)','comparison=self.tools_menu.addMenu("Comparison")','self.compare_settings_menu=self.tools_menu.addMenu("Compare Settings")','self.tools_menu.addAction(self.a_library)','library_settings=self.tools_menu.addMenu("Library Settings")'):
    need(term in app,f'Tools menu contract missing: {term}')
need('self.a_compare_now=self._act("Compare Now",self._compare_button_clicked,"F5")' in app,'F5 Compare Now shortcut missing')
need('self.a_reload=self._act("Reload",self.reload_file,"Shift+F5")' in app,'Shift+F5 Reload shortcut missing')
need('self.a_compare_end=self._act("End Comparison",self.end_comparison,"Ctrl+Shift+W")' in app,'Ctrl+Shift+W End Comparison missing')
need('self.a_library=self._act("Byte Library",self.show_library,"Ctrl+Shift+L",checkable=True)' in app,'Ctrl+Shift+L Byte Library toggle missing')
need('self.a_primary_right=self._act("Move Primary Right",lambda:self.move_primary_panel("right"),"Ctrl+L")' in app,'Ctrl+L Move Primary Right missing')
for label in ('Left Sidebar','Right Sidebar','Floating Only'):
    need(label in app,f'Library Settings label missing: {label}')

# View menu/keybindings.
for exact in (
    'self.a_offset=self._act("Show Offset",self.toggle_offset,"Ctrl+Alt+Shift+O",checkable=True)',
    'self.a_columns=self._act("Show Column ID",self.toggle_column_identifiers,"Ctrl+Alt+Shift+I",checkable=True)',
): need(exact in app,f'View shortcut contract missing: {exact}')
for exact in ('("hex","Hexadecimal","Ctrl+Alt+Shift+1")','("decimal","Decimal","Ctrl+Alt+Shift+2")','("both","Hex + Decimal","Ctrl+Alt+Shift+3")'):
    need(exact in app,f'Offset display shortcut missing: {exact}')
need('shortcut={8:"Ctrl+1",16:"Ctrl+2",32:"Ctrl+3"}[n]' in app,'Ctrl+1/2/3 Bytes Per Row shortcuts missing')
for exact in ('("dark","Dark Canvas","Ctrl+Alt+Shift+D")','("light","Light Canvas","Ctrl+Alt+Shift+L")'):
    need(exact in app,f'Canvas shortcut missing: {exact}')
need('colours.addAction(self.colour_actions["character_classes"]); colours.addAction(self.colour_actions["detected_strings"]); colours.addSeparator(); colours.addAction(self.colour_actions["off"])' in app,'Text Colours order/separator mismatch')
need('drag_drop=self.view_menu.addMenu("App Drag and Drop")' in app,'App Drag and Drop relabel missing')
for term in ('self.a_show_global_toolbar','self.a_show_shortcuts_bar','self.a_reset_toolbar_shortcuts','self.a_add_toolbar_shortcuts','self.a_show_action_toolbars','self.a_show_find_bars'):
    need(term in app,f'Toolbars menu action missing: {term}')


# exp14-r2 focused shortcut/UI revision.
for exact in (
    'self.a_open_folder=self._act("Open Containing Folder",self.open_containing_folder,"Ctrl+Shift+O")',
    'self.a_make_primary=self._act("Make Primary",self.make_active_primary,"Ctrl+Shift+P")',
    'self.a_copy_compact=self._act("Copy Compact Hex",lambda:self._active_view().copy_selection("compact"),"Ctrl+Shift+1")',
    'self.a_copy_escaped=self._act("Copy Escaped Bytes",lambda:self._active_view().copy_selection("escaped"),"Ctrl+Shift+2")',
    'self.a_copy_ascii=self._act("Copy ASCII",lambda:self._active_view().copy_selection("ascii"),"Ctrl+Shift+3")',
    'self.a_copy_offset=self._act("Copy Offset",lambda:self._active_view().copy_offset(),"Ctrl+Shift+4")',
    'self.a_copy_offset_bytes=self._act("Copy Offset + Bytes",lambda:self._active_view().copy_offset_and_bytes(),"Ctrl+Shift+5")',
    'self.a_checksums=self._act("Selected Range Checksums…",self.show_selection_checksums,"Ctrl+X")',
    'self.a_strings=self._act("Strings Finder…",self.show_strings,"Ctrl+S")',
    'self.a_runs=self._act("Repeated Byte Runs…",self.show_repeated_runs,"Ctrl+R")',
    'self.a_compare_list=self._act("Differences…",self.show_differences,"Ctrl+Shift+D")',
    'self.a_compare_summary=self._act("Comparison Summary…",self.show_compare_summary,"Ctrl+Shift+S")',
    'self.a_show_global_toolbar=self._act("Global Toolbar",lambda checked:self.set_toolbar_visibility("global",checked),"Ctrl+Alt+Shift+G",checkable=True)',
    'self.a_show_action_toolbars=self._act("Action Toolbars",lambda checked:self.set_toolbar_visibility("actions",checked),"Ctrl+Alt+Shift+T",checkable=True)',
    'self.a_show_shortcuts_bar=self._act("Shortcuts Bar",lambda checked:self.set_toolbar_visibility("shortcuts",checked),"Ctrl+Alt+Shift+S",checkable=True)',
    'self.a_show_find_bars=self._act("Find Bars",lambda checked:self.set_toolbar_visibility("find",checked),"Ctrl+Alt+Shift+F",checkable=True)',
): need(exact in app,f'exp14-r2 shortcut missing: {exact}')
need('self.library_group=QActionGroup(self); self.library_group.setExclusive(True)' in app,'Library Settings must use exclusive radio actions')
need('a.setChecked(key==layout)' in app,'Library Settings radio selection must persist independently of Library visibility')
need('font_size.addAction(self.a_zoom_reset); font_size.addSeparator(); font_size.addAction(self.a_zoom_in)' in app,'Reset Font Size must be first with a following separator')
need('can_make_primary=bool(active is self._compared_pane' in app,'Make Primary shared shortcut must be disabled on Primary')
need('pane.make_primary_action.setEnabled(bool(pane is self._compared_pane' in app,'Make Primary pane button must remain enabled on Compared only')
need('def open_containing_folder(self):' in app and 'QUrl.fromLocalFile(str(pane.source.path.parent))' in app,'Open Containing Folder implementation missing')
need('self.a_status=self._act("Status Bar",self.toggle_status_bar,checkable=True)' in app,'Status Bar must relinquish Ctrl+Alt+Shift+S')
need('self.a_ascii=self._act("Show ASCII",self.toggle_ascii,"Ctrl+Alt+Shift+A",checkable=True)' in app,'Show ASCII Ctrl+Alt+Shift+A shortcut missing')

need('setStyleSheet(' not in app,'application-owned stylesheet override remains in app.py')
need('setStyleSheet(' not in bar,'application-owned stylesheet override remains in command_bar.py')
need('self.setMinimumHeight(40)' not in bar,'forced command-tab height remains')

# Markopad-style Keyboard Shortcuts dialog.
for term in ('self.resize(700,560)','Search commands or shortcuts','self.category=QComboBox','setHorizontalHeaderLabels(["Command","Shortcut"])','verticalHeader().setVisible(False)','SelectRows','No matching shortcuts.','QKeySequence.SequenceFormat.NativeText'):
    need(term in dialogs,f'Markopad-style Keyboard Shortcuts UI missing: {term}')
need('self.category.addItems(["All"]+names)' in dialogs,'Keyboard Shortcuts category dropdown missing')
need('self.search.textChanged.connect(self._apply_filter)' in dialogs and 'self.category.currentTextChanged.connect(self._apply_filter)' in dialogs,'Keyboard Shortcuts live filters missing')

# Existing per-pane UI and ownership retained.
for term in ('("File",[[self.a_open','("Edit",[[self.a_select_all','("Inspect",[[self.a_goto','max_rows=1','allow_collapse=False','button_pressed=lambda:window._activate_pane(self)'):
    need(term in app,f'per-pane Action surface contract missing: {term}')
for term in ('setFixedSize(52, 52)','setIconSize(QSize(32, 32))','QEvent.Type.TouchUpdate','WA_AcceptTouchEvents'):
    need(term in bar,f'Action toolbar/touch contract missing: {term}')
need('self.view.setParent(self); lay.addWidget(self.view,1)\n        lay.addWidget(self.search_bar,0)' in app,'Find bar must remain below each view')
need('def _attach_pane_dialogs(self,pane):' in app and 'pane.info_d=FileInfoDialog(pane)' in app and 'pane.entropy_d=SimpleReportDialog' in app,'pane-owned dialogs missing')
need('pane.view.center_on_offset(int(result))' in app and 'def center_on_offset(self, offset: int):' in hexview,'Find centering contract missing')
need('self.a_detach=self._act("Detach File",self.detach_file,"Shift+F3")' in app and 'def detach_file(self):' in app,'Shift+F3 Detach File contract missing')

# Library geometry/state retained.
need('"library_visible": False' in settings,'Library visibility setting missing')
need('self._library_sidebar.setMinimumWidth(240); self._library_sidebar.setMaximumWidth(420)' in app,'Library sidebar width constraint missing')
need('self._library_close=QToolButton' in app and 'Close Byte Library' in app,'Library close control missing')
need('QSplitter(Qt.Orientation.Vertical,self)' in dialogs,'Library list/details vertical splitter missing')

# Comparison performance/safety retained.
for term in ('Open File to Compare…','Difference Index Limit…','Previous Difference','Next Difference','Differences…','Comparison Summary…','End Comparison'):
    need(term in app,f'missing comparison command: {term}')
need('self.a_compare_panel=self._act("Compare Panel",self.toggle_compared_panel,"F3",checkable=True)' in app,'F3 Compare Panel mismatch')
need('self.a_compare=self._act("Open File to Compare…",self.compare_dialog,"Ctrl+N")' in app,'Ctrl+N compare-open mismatch')
need('setOpaqueResize(False)' in app and 'class EqualLockedSplitter(QSplitter)' in app and 'handle.setEnabled(False)' in app,'locked/non-opaque 50:50 comparison splitter missing')
need('mods & Qt.KeyboardModifier.ControlModifier' in app,'Ctrl+Drop compare gesture missing')
need('"compare_index_limit": 10000' in settings,'difference index default missing')
for term in ('VisibleDifferenceProvider','difference_mask','int.from_bytes','find_next_difference_start','find_previous_difference_start'):
    need(term in compare,f'compare rescue helper missing: {term}')
need('set_difference_provider' in hexview and '_visible_block' in hexview,'visible comparison/cache support missing')

# About/branding and toolbar artwork retained.
need('Friendly. Fast. Focused.' in dialogs,'About slogan mismatch')
need('https://github.com/brunonlinespace/beespector' in dialogs,'official repository missing')
master=pkg/'assets/icons/beespector-master.png'; need(master.is_file(),'missing official master logo')
if master.is_file(): need(hashlib.sha256(master.read_bytes()).hexdigest()=='0dea51122d069c3d97922d14657189bba859f4a4747ca92a776f54004e2b98ed','official roundel master logo hash mismatch')
for size in (16,24,32,48,64,128,256,512): need((pkg/f'assets/icons/beespector-{size}.png').is_file(),f'missing {size}px icon')
for theme in ('dark','light'):
    for name,size in (('open',32),('selection_inspector',32),('find',24),('compare_now',24),('library_left',24),('documentation',24),('bpr_8',32),('bpr_16',32),('bpr_32',32)):
        need((pkg/f'assets/toolbar/{theme}/{name}-{size}.png').is_file(),f'missing toolbar icon {theme}/{name}-{size}.png')

# Builder remains non-privileged/current.
builder=(pkg/'packaging/fedora/build-appimage.sh').read_text(encoding='utf-8')
for cmd in ('sudo ','dnf ','pkexec ',' su '): need(cmd not in builder,f'non-privileged builder contains {cmd.strip()}')
need(DESKTOP_FILE_ID in builder,'builder does not use canonical desktop id')
need('APP_VERSION="0.0.4"' in builder,'builder version mismatch')

# Suite Pythoine/component and hardened packaging contract.
component_manifest=root/'suite-pythoine-component.json'
need(component_manifest.is_file(),'missing Suite Pythoine component manifest')
if component_manifest.is_file():
    cm=json.loads(component_manifest.read_text(encoding='utf-8'))
    need(cm.get('id')=='beespector' and cm.get('component_kind')=='reader','Suite component reader identity mismatch')
    need(cm.get('version')=='0.0.4','Suite component version mismatch')
    need(cm.get('extensions')==[],'Beespector must remain non-routable')
    need(cm.get('portable_command')==['main.py'],'portable command mismatch')
    need(cm.get('capabilities')=={'routing':False,'open':True,'create':False},'Suite capability mismatch')
    need(cm.get('tagline')=='Friendly. Fast. Focused.','Suite slogan mismatch')
need((pkg/'packaging/pyinstaller/build-requirements.txt').is_file(),'canonical PyInstaller build requirements missing')
need(not (pkg/'packaging/fedora/requirements-build.txt').exists(),'legacy Fedora build-requirements location still present')
for term in ('validate_build_root','pip check','pip freeze --all','validate_component_manifest','APPIMAGETOOL_SHA256','run_version_smoke_test "final AppImage"'):
    need(term in builder,f'hardened builder contract missing: {term}')
need('Qt PrintSupport' not in builder,'Beespector builder must not import sibling PrintSupport requirement')
need('$($VENV/bin/python' not in builder,'build-info Python probes must quote the venv executable for paths containing spaces')
need('$("$VENV/bin/python" --version 2>&1)' in builder,'quoted build-info Python version probe missing')
need('$("$VENV/bin/python" -m PyInstaller --version)' in builder,'quoted build-info PyInstaller version probe missing')
if meta.is_file():
    xml=meta.read_text(encoding='utf-8')
    need('<developer id="io.github.brunonlinespace"><name>Bruno Machado</name></developer>' in xml,'structured AppStream developer metadata missing')
    need('<content_rating type="oars-1.1"' in xml,'OARS content rating missing')
    need('<url type="homepage">https://github.com/brunonlinespace/beespector</url>' in xml,'homepage metadata missing')
    need('<url type="bugtracker">https://github.com/brunonlinespace/beespector/issues</url>' in xml,'bugtracker metadata missing')

# Source manifest integrity.
manifest=pkg/'SOURCE_MANIFEST.sha256'
if manifest.is_file():
    expected={}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        if not line.strip(): continue
        digest,rel=line.split('  ',1); expected[rel]=digest
    actual={}
    for path in root.rglob('*'):
        if not path.is_file(): continue
        rel=path.relative_to(root).as_posix()
        if rel=='beespector/SOURCE_MANIFEST.sha256' or '__pycache__' in rel or rel.endswith('.pyc'): continue
        if rel.startswith('beespector/build/') or rel.startswith('beespector/dist/'): continue
        actual[rel]=hashlib.sha256(path.read_bytes()).hexdigest()
    need(set(expected)==set(actual),'source manifest file list mismatch')
    for rel,digest in actual.items(): need(expected.get(rel)==digest,f'source manifest hash mismatch: {rel}')

if errors:
    print('RELEASE CHECK: FAIL')
    for e in errors: print(' -',e)
    raise SystemExit(1)
print('RELEASE CHECK: PASS')
