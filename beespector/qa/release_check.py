#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, re
from pathlib import Path
from beespector import APP_NAME, APP_VERSION, APP_ID, APPSTREAM_ID, DESKTOP_FILE_ID, REPOSITORY_URL, ISSUES_URL

root=Path(__file__).resolve().parents[2]
pkg=root/'beespector'
errors=[]
def need(cond,msg):
    if not cond: errors.append(msg)

need((APP_NAME,APP_VERSION,APP_ID)==('Beespector','1.0.4','beespector'),'application identity/version mismatch')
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
    # Exact versioned popup-donor credit is not stale application identity.
    if path.relative_to(root).as_posix() in {'beespector/appearance.py','beespector/docs/CHANGELOG.md','beespector/docs/RELEASE_NOTES.md','beespector/docs/RELEASE_AUDIT.md'}:
        text=text.replace('Porta'+'pad 1.1.6','').replace('Porta'+'pad 1.1.9','')
    need(re.search(r'\bporta'+'pad'+r'\b',text,re.I) is None,f'stale donor-reader identity in {path.relative_to(root)}')

# Distribution builds are external to this source tree.
need(not (pkg/'packaging').exists(),'bundled packaging directory must be absent')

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
need('SourceChangedError' in source and 'SOURCE_CHANGED_MESSAGE = "File changed on disk — Reload required."' in source,'0.0.7 source-change authority missing')
for term in ('def verify_unchanged(self)', 'def verified_clone(self)', 'def same_file(self, target', 'def assert_distinct_target(self, target'):
    need(term in source,f'0.0.7 ByteSource identity contract missing: {term}')
analysis=(pkg/'analysis_tools.py').read_text(encoding='utf-8')
for term in ('def atomic_write_bytes(source: ByteSource', 'atomic_output', 'source.verify_unchanged()', '_distinct_export_target(source,target_path,protected_sources)'):
    need(term in analysis,f'0.0.7 atomic derived-output contract missing: {term}')
for term in ('worker=SearchWorker(pane.source,bytes(pattern)', 'worker=AnalysisWorker(pane.source,kind,args)', 'worker=CompareWorker(self.source,self._compare_source,limit)', 'with self.primary_source.verified_clone() as a, self.compared_source.verified_clone() as b:', 'a.verify_unchanged(); b.verify_unchanged()'):
    need(term in app,f'0.0.7 verified worker contract missing: {term}')
need('atomic_write_bytes(self.source,path,payload,protected_sources=self._protected_sources)' in dialogs,'0.0.7 metadata export must use atomic source-safe writer')
need('with self.source.verified_clone() as s:' in dialogs and 'w=HashWorker(self.source)' in dialogs,'0.0.7 SHA-256 worker must use verified source clone')
need('other.source.same_file(new.path)' in app and 'if self.source.same_file(resolved):' in app,'0.0.7 dual-pane same-file identity guard missing')
need('try: pane.source.verify_unchanged()' in app and 'QMessageBox.warning(self,"Detach File",str(exc))' in app,'0.0.7 Detach File source-identity guard missing')
for forbidden in ('QtWebEngine','QtPdf','QtPrintSupport'):
    runtime='\n'.join((pkg/n).read_text(encoding='utf-8',errors='ignore') for n in ('app.py','command_bar.py','hex_view.py','dialogs.py','byte_source.py','metadata.py'))
    need(forbidden not in runtime,f'heavy Qt module present: {forbidden}')

# exp14 real QMenuBar + mirrored global toolbar.
need('mb=self.menuBar(); mb.clear()' in app,'real application QMenuBar not restored')
need('for menu in (self.file_menu,self.edit_menu,self.inspect_menu,self.tools_menu,self.view_menu,self.help_menu): mb.addMenu(menu)' in app,'global menu order/alignment mismatch')
for term in ('self.compared_file_menu=self.file_menu.addMenu("Secondary File")','self.compared_edit_menu=self.edit_menu.addMenu("Edit Secondary")','self.compared_inspect_menu=self.inspect_menu.addMenu("Inspect Secondary")'):
    need(term in app,f'Compared pane global submenu missing: {term}')
need('GlobalToolBar((("Tools",self.tools_menu),("View",self.view_menu),("Help",self.help_menu))' in app,'raised Global Toolbar must be Tools/View/Help')
need('self.a_show_global_toolbar' in app and 'self.a_show_shortcuts_bar' in app,'Global/Shortcuts toolbar visibility actions missing')
need('"global_toolbar_visible": True' in settings and '"shortcuts_bar_visible": True' in settings,'Global/Shortcuts visibility defaults missing')
need('set_menu_buttons_visible' in app and 'set_shortcuts_visible' in app,'independent Global/Shortcuts visibility implementation missing')
need('lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)' in app,'Global Toolbar layout must be explicitly left aligned')
need('self.shortcut_toolbar.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)' in app,'Global shortcut strip must not consume all horizontal space')
need('lay.addWidget(self.shortcut_toolbar,0); lay.addStretch(1)' in app,'Global Toolbar must leave unused width to the right')

# Tools menu structure from bee.md.
for term in ('self.tools_menu=QMenu("Tools",self)','self.tools_menu.addAction(self.a_compare_panel)','self.tools_menu.addAction(self.a_compare)','self.tools_menu.addAction(self.a_compare_now)','self.tools_menu.addAction(self.a_compare_end)','self.compare_settings_menu=self.tools_menu.addMenu("Compare Settings")','self.tools_menu.addAction(self.a_library)','library_settings=self.tools_menu.addMenu("Library Settings")'):
    need(term in app,f'Tools menu contract missing: {term}')
need('self.a_compare_now=self._act("Compare Now",self._compare_button_clicked,"F5")' in app,'F5 Compare Now shortcut missing')
need('self.a_reload=self._act("Reload",self.reload_file,"Shift+F5")' in app,'Shift+F5 Reload shortcut missing')
need('self.a_compare_end=self._act("End Comparison",self.end_comparison,"Ctrl+Shift+W")' in app,'Ctrl+Shift+W End Comparison missing')
need('self.a_library=self._act("Byte Library",self.show_library,"F9",checkable=True)' in app,'F9 Byte Library toggle missing')
need('self.a_primary_right=self._act("Move Primary Right",lambda:self.move_primary_panel("right"),"Ctrl+L")' in app,'Ctrl+L Move Primary Right missing')
for label in ('Left Sidebar','Right Sidebar','Floating Only'):
    need(label in app,f'Library Settings label missing: {label}')

# View menu/keybindings.
for exact in (
    'self.a_offset=self._act("Show Offset",self.toggle_offset,"Ctrl+Alt+Shift+O",checkable=True)',
    'self.a_columns=self._act("Show Column Identifiers",self.toggle_column_identifiers,"Ctrl+Alt+Shift+I",checkable=True)',
): need(exact in app,f'View shortcut contract missing: {exact}')
for exact in ('("hex","Hexadecimal","Ctrl+Alt+Shift+1")','("decimal","Decimal","Ctrl+Alt+Shift+2")','("both","Hex + Decimal","Ctrl+Alt+Shift+3")'):
    need(exact in app,f'Offset display shortcut missing: {exact}')
need('shortcut={8:"Ctrl+1",16:"Ctrl+2",32:"Ctrl+3"}[n]' in app,'Ctrl+1/2/3 Bytes Per Row shortcuts missing')
need('self.view_menu.addMenu("Text Canvas")' not in app,'obsolete Text Canvas menu')
need('for i,key in enumerate(COLOUR_SCHEME_ORDER):' in app and 'if i in (4,6): colours.addSeparator()' in app,'Text Colours order/separator mismatch')
need('colours.addSeparator(); colours.addAction(self.a_next_colour); colours.addAction(self.a_previous_colour)' in app,'colour cycle menu mismatch')
need('drag_drop=self.view_menu.addMenu("App Drag-and-Drop")' in app,'App Drag-and-Drop relabel missing')
for term in ('self.a_show_global_toolbar','self.a_show_shortcuts_bar','self.a_reset_toolbar_shortcuts','self.a_add_toolbar_shortcuts','self.a_show_action_toolbars','self.a_show_search_bars'):
    need(term in app,f'Toolbars menu action missing: {term}')


# exp14-r2 focused shortcut/UI revision.
for exact in (
    'self.a_open_folder=self._act("Open Containing Folder",self.open_containing_folder)',
    'self.a_make_primary=self._act("Make Primary",self.make_active_primary,"Ctrl+Shift+P")',
    'self.a_copy_compact=self._act("Copy Compact Hex",lambda:self._active_view().copy_selection("compact"),"Ctrl+Shift+1")',
    'self.a_copy_escaped=self._act("Copy Escaped Bytes",lambda:self._active_view().copy_selection("escaped"),"Ctrl+Shift+2")',
    'self.a_copy_ascii=self._act("Copy ASCII",lambda:self._active_view().copy_selection("ascii"),"Ctrl+Shift+3")',
    'self.a_copy_offset=self._act("Copy Offset",lambda:self._active_view().copy_offset(),"Ctrl+Shift+4")',
    'self.a_copy_offset_bytes=self._act("Copy Offset + Bytes",lambda:self._active_view().copy_offset_and_bytes(),"Ctrl+Shift+5")',
    'self.a_checksums=self._act("Selected Range Checksums…",self.show_selection_checksums,"Ctrl+X")',
    'self.a_strings=self._act("Strings Finder…",self.show_strings,"Ctrl+Shift+S")',
    'self.a_runs=self._act("Repeated Byte Runs…",self.show_repeated_runs,"Ctrl+R")',
    'self.a_compare_list=self._act("Differences…",self.show_differences,"Ctrl+D")',
    'self.a_compare_summary=self._act("Comparison Summary…",self.show_compare_summary,"Ctrl+S")',
    'self.a_show_global_toolbar=self._act("Global Toolbar",lambda checked:self.set_toolbar_visibility("global",checked),"Ctrl+Alt+Shift+G",checkable=True)',
    'self.a_show_action_toolbars=self._act("Action Toolbars",lambda checked:self.set_toolbar_visibility("actions",checked),"Ctrl+Alt+Shift+T",checkable=True)',
    'self.a_show_shortcuts_bar=self._act("Shortcut Toolbar",lambda checked:self.set_toolbar_visibility("shortcuts",checked),"Ctrl+Alt+Shift+S",checkable=True)',
    'self.a_show_search_bars=self._act("Search Bars",lambda checked:self.set_toolbar_visibility("search",checked),"Ctrl+Alt+Shift+F",checkable=True)',
): need(exact in app,f'exp14-r2 shortcut missing: {exact}')
need('self.library_group=QActionGroup(self); self.library_group.setExclusive(True)' in app,'Library Settings must use exclusive radio actions')
need('a.setChecked(key==layout)' in app,'Library Settings radio selection must persist independently of Library visibility')
need('font_size.addAction(self.a_zoom_reset); font_size.addSeparator(); font_size.addAction(self.a_zoom_in)' in app,'Reset Font Size must be first with a following separator')
need('can_make_primary=bool(active is self._compared_pane' in app,'Make Primary shared shortcut must be disabled on Primary')
need('pane.make_primary_action.setEnabled(bool(pane is self._compared_pane' in app,'Make Primary pane button must remain enabled on Compared only')
need('def open_containing_folder(self):' in app and 'QUrl.fromLocalFile(str(pane.source.path.parent))' in app,'Open Containing Folder implementation missing')
need('self.a_status=self._act("Status Bar",self.toggle_status_bar,checkable=True)' in app,'Status Bar must relinquish Ctrl+Alt+Shift+S')
need('self.a_ascii=self._act("Show ASCII",self.toggle_ascii,"Ctrl+Alt+Shift+A",checkable=True)' in app,'Show ASCII Ctrl+Alt+Shift+A shortcut missing')

need('setStyleSheet(' not in app,'theme styling must be delegated to appearance.py')
need((pkg/'appearance.py').is_file(),'missing theme implementation')
for resource in ('linspectacles-dark.qss','linspectacles-light.qss','chicago95/chicago95.qss','raleigh-dark/raleigh-dark.qss','chicago95/ATTRIBUTION.md','raleigh-dark/ATTRIBUTION.md','raleigh-dark/RALEIGH-LICENSE'):
    need((pkg/'assets/themes'/resource).is_file(),f'missing theme resource {resource}')
need('setStyleSheet(' not in bar,'application-owned stylesheet override remains in command_bar.py')
need('self.setMinimumHeight(40)' not in bar,'forced command-tab height remains')

# Markopad-style Keyboard Shortcuts dialog.
for term in ('self.resize(700,560)','Search commands or shortcuts','self.category=ThemedComboBox','setHorizontalHeaderLabels(["Command","Shortcut"])','verticalHeader().setVisible(False)','SelectRows','No matching shortcuts.','QKeySequence.SequenceFormat.NativeText'):
    need(term in dialogs,f'Markopad-style Keyboard Shortcuts UI missing: {term}')
need('self.category.addItems(["All"]+names)' in dialogs,'Keyboard Shortcuts category dropdown missing')
need('self.search.textChanged.connect(self._apply_filter)' in dialogs and 'self.category.currentTextChanged.connect(self._apply_filter)' in dialogs,'Keyboard Shortcuts live filters missing')

# Existing per-pane UI and ownership retained.
for term in ('("File",[[self.a_open','("Edit",[[self.a_select_all','("Inspect",[[self.a_goto','max_rows=1','allow_collapse=False','button_pressed=lambda:window._activate_pane(self)'):
    need(term in app,f'per-pane Action surface contract missing: {term}')
for term in ('setFixedSize(52, 52)','setIconSize(QSize(32, 32))','QEvent.Type.TouchUpdate','WA_AcceptTouchEvents'):
    need(term in bar,f'Action toolbar/touch contract missing: {term}')
need('self.view.setParent(self); lay.addWidget(self.view,1)\n        lay.addWidget(self.search_bar,0)' in app,'Search Bar must remain below each view')
need('def _attach_pane_dialogs(self,pane):' in app and 'pane.info_d=FileInfoDialog(pane,protected_sources=_open_sources,job_owner=self)' in app and 'pane.entropy_d=SimpleReportDialog' in app,'pane-owned dialogs missing')
need('pane.view.center_on_offset(int(result))' in app and 'def center_on_offset(self, offset: int):' in hexview,'Find centering contract missing')
need('self.a_detach=self._act("Detach File",self.detach_file,"Ctrl+Shift+T")' in app and 'def detach_file(self):' in app,'Ctrl+Shift+T Detach File contract missing')

# Library geometry/state retained.
need('"library_visible": False' in settings,'Library visibility setting missing')
need('self._library_sidebar.setMinimumWidth(240); self._library_sidebar.setMaximumWidth(420)' in app,'Library sidebar width constraint missing')
need('self._library_close=QToolButton' in app and 'Close Byte Library' in app,'Library close control missing')
need('QSplitter(Qt.Orientation.Vertical,self)' in dialogs,'Library list/details vertical splitter missing')

# Comparison performance/safety retained.
for term in ('Open Secondary File…','Difference Index Limit…','Previous Difference','Next Difference','Differences…','Comparison Summary…','End Comparison'):
    need(term in app,f'missing comparison command: {term}')
need('self.a_compare_panel=self._act("Compare Panel",self.toggle_compared_panel,"F3",checkable=True)' in app,'F3 Compare Panel mismatch')
need('self.a_compare=self._act("Open Secondary File…",self.compare_dialog,"Ctrl+Shift+O")' in app,'Ctrl+Shift+O compare-open mismatch')
need('setOpaqueResize(False)' in app and 'class EqualLockedSplitter(QSplitter)' in app and 'handle.setEnabled(False)' in app,'locked/non-opaque 50:50 comparison splitter missing')
need('mods & Qt.KeyboardModifier.ControlModifier' in app,'Ctrl+Drop compare gesture missing')
need('"compare_index_limit": 10000' in settings,'difference index default missing')
for term in ('VisibleDifferenceProvider','difference_mask','int.from_bytes','find_next_difference_start','find_previous_difference_start'):
    need(term in compare,f'compare rescue helper missing: {term}')
need('set_difference_provider' in hexview and '_visible_block' in hexview,'visible comparison/cache support missing')

# About/branding and toolbar artwork retained.
need('Friendly. Fast. Focused.' in dialogs,'About slogan mismatch')
need(REPOSITORY_URL=='https://github.com/pythoine/beespector' and ISSUES_URL==REPOSITORY_URL+'/issues','official repository mismatch')
need('QUrl(REPOSITORY_URL)' in app and 'QUrl(ISSUES_URL)' in app and '{REPOSITORY_URL}' in dialogs,'Help/About must use shared identity')
master=pkg/'assets/icons/beespector-master.png'; need(master.is_file(),'missing official master logo')
if master.is_file(): need(hashlib.sha256(master.read_bytes()).hexdigest()=='0dea51122d069c3d97922d14657189bba859f4a4747ca92a776f54004e2b98ed','official roundel master logo hash mismatch')
for size in (16,24,32,48,64,128,256,512): need((pkg/f'assets/icons/beespector-{size}.png').is_file(),f'missing {size}px icon')
for theme in ('dark','light'):
    for name,size in (('open',32),('selection_inspector',32),('find',24),('compare_now',24),('library_left',24),('documentation',24),('bpr_8',32),('bpr_16',32),('bpr_32',32)):
        need((pkg/f'assets/toolbar/{theme}/{name}-{size}.png').is_file(),f'missing toolbar icon {theme}/{name}-{size}.png')

# Suite Pythoine source component contract.
component_manifest=root/'suite-pythoine-component.json'
need(component_manifest.is_file(),'missing Suite Pythoine component manifest')
if component_manifest.is_file():
    cm=json.loads(component_manifest.read_text(encoding='utf-8'))
    need(cm.get('id')=='beespector' and cm.get('component_kind')=='reader','Suite component reader identity mismatch')
    need(cm.get('version')=='1.0.4','Suite component version mismatch')
    need(cm.get('extensions')==[],'Beespector must remain non-routable')
    need(cm.get('portable_command')==['main.py'],'portable command mismatch')
    need(cm.get('capabilities')=={'routing':False,'open':True,'create':False},'Suite capability mismatch')
    need(cm.get('tagline')=='Friendly. Fast. Focused.','Suite slogan mismatch')
    expected_distribution={
        'repository':REPOSITORY_URL, 'publisher':'brunonlinespace', 'publisher_id':'brunonlinespace',
        'desktop_id':DESKTOP_FILE_ID.removesuffix('.desktop'), 'appstream_id':APPSTREAM_ID,
        'project_license':'GPL-3.0-or-later', 'metadata_license':'CC0-1.0',
        'desktop_categories':['Utility','Viewer'], 'mime_types':['application/octet-stream'],
        'startup_wm_class':'beespector', 'summary':'Read-only binary, hexadecimal and file-inspection utility',
        'developer_name':'Bruno Machado', 'release_date':'2026-12-25',
        'packaging_requirements':{'runtime_resources':['beespector/LICENSE']},
    }
    for key,value in expected_distribution.items():
        need(cm.get(key)==value,f'distribution metadata mismatch: {key}')
    need((pkg/'LICENSE').is_file(),'application licence resource missing')
    need((root/cm.get('icon','')).is_file(),'declared PNG icon missing')
    if ident_path.is_file():
        need(hashlib.sha256(ident_path.read_bytes()).hexdigest()=='c4956eceec4fe3dd11364d468edcdfdc55029fc472b5768af768a842be38dfa5','locked identity.json changed')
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
