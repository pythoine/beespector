from __future__ import annotations
import os, sys
from copy import deepcopy
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QObject, pyqtSignal, QThread, QUrl, QByteArray, QEvent, QSize, QCoreApplication
from PyQt6.QtGui import QAction, QActionGroup, QDesktopServices, QFont, QFontDatabase, QFontMetrics, QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication,QDialog,QFileDialog,QFontDialog,QHBoxLayout,QLabel,QLineEdit,QMainWindow,QMessageBox,
    QPushButton,QSizePolicy,QToolButton,QToolBar,QVBoxLayout,QWidget,QInputDialog,QProgressDialog,QSplitter,QMenu,QFrame)
from . import APP_NAME, APP_VERSION, APP_ID, APPSTREAM_ID, ORGANISATION, ORGANISATION_DOMAIN, REPOSITORY_URL, ISSUES_URL
from .byte_source import ByteSource, SourceChangedError, SOURCE_CHANGED_MESSAGE
from .search_engine import find_forward, find_backward, find_all, parse_hex_pattern, encode_text_pattern
from .signatures import identify_source
from .formatting import human_size
from .settings import load_settings, save_settings, config_path, DEFAULT_GLOBAL_SHORTCUTS, SHORTCUT_SEPARATOR
from .hex_view import HexView
from .colour_schemes import COLOUR_SCHEMES, COLOUR_SCHEME_ORDER, next_colour_scheme
from .analysis_tools import selection_interpretation, range_checksums, range_entropy, entropy_description, find_printable_strings, find_repeated_runs, export_range
from .bookmarks import BookmarkStore, source_fingerprint
from .jobs import Job, has_jobs
from .compare_engine import (compare_two, CompareResult, VisibleDifferenceProvider,
    find_next_difference_start, find_previous_difference_start)
from .dialogs import GoToDialog, ByteLibraryDialog, ByteLibraryWidget, FileInfoDialog, TextDialog, AboutDialog, SelectionInspectorDialog, OffsetResultsDialog, BookmarkDialog, SimpleReportDialog, KeyboardShortcutsDialog, GlobalToolbarShortcutDialog
from .command_bar import CommandBar
from .appearance import apply_linspectacles_theme, apply_retro_theme, retro_theme_resources, apply_dialog_appearance, install_dialog_theme_filter, uninstall_dialog_theme_filter, modern_divider_colour, ThemedComboBox, ShortcutSeparator
from .toolbar_icons import icon as toolbar_icon, theme_name as toolbar_theme_name

PROGRAM_ROOT=Path(__file__).resolve().parent
ICON_PATH=PROGRAM_ROOT/"assets"/"icons"/"beespector.png"
WINDOWS=[]
BOOKMARK_STORE=BookmarkStore()


def _open_sources():
    """All currently inspected sources, including both roles in every window."""
    for window in tuple(WINDOWS):
        for pane in (window._primary_pane,window._compared_pane):
            if pane is not None and pane.source is not None and not pane.source.closed:
                yield pane.source


class SearchWorker(QObject):
    done=pyqtSignal(object,object); failed=pyqtSignal(str)
    def __init__(self,source,pattern,start,direction): super().__init__(); self.source=source; self.pattern=pattern; self.start=start; self.direction=direction
    def run(self):
        try:
            if getattr(self,"cancelled",lambda:False)(): raise InterruptedError("Cancelled")
            with self.source.verified_clone() as s:
                cancel=lambda:getattr(self,"cancelled",lambda:False)() or QThread.currentThread().isInterruptionRequested()
                result=find_forward(s,self.pattern,self.start,cancelled=cancel) if self.direction=="forward" else find_backward(s,self.pattern,self.start,cancelled=cancel)
                if not cancel(): s.verify_unchanged()
            self.done.emit(result,len(self.pattern))
        except SourceChangedError as e:
            self.source.mark_invalid(); self.failed.emit(str(e))
        except Exception as e: self.failed.emit(str(e))


class AnalysisWorker(QObject):
    done=pyqtSignal(str,object); failed=pyqtSignal(str,str)
    def __init__(self,source,kind,args): super().__init__(); self.source=source; self.kind=kind; self.args=dict(args)
    def run(self):
        try:
            if getattr(self,"cancelled",lambda:False)(): raise InterruptedError("Cancelled")
            with self.source.verified_clone() as source:
                cancel=lambda:getattr(self,"cancelled",lambda:False)() or QThread.currentThread().isInterruptionRequested()
                if self.kind=="find_all": result=find_all(source,self.args["pattern"],self.args.get("start",0),max_results=self.args.get("max_results",10000),cancelled=cancel)
                elif self.kind=="strings": result=find_printable_strings(source,self.args.get("minimum",4),max_results=self.args.get("max_results",10000),cancelled=cancel)
                elif self.kind=="runs": result=find_repeated_runs(source,self.args.get("minimum",16),max_results=self.args.get("max_results",10000),cancelled=cancel)
                elif self.kind=="checksums": result=range_checksums(source,self.args["start"],self.args["length"],cancelled=cancel)
                elif self.kind=="entropy": result=range_entropy(source,self.args["start"],self.args["length"],cancelled=cancel)
                else: raise ValueError(f"Unknown analysis kind: {self.kind}")
                if not cancel(): source.verify_unchanged()
            self.done.emit(self.kind,result)
        except SourceChangedError as exc:
            self.source.mark_invalid(); self.failed.emit(self.kind,str(exc))
        except Exception as exc: self.failed.emit(self.kind,str(exc))


class CompareWorker(QObject):
    done=pyqtSignal(object); failed=pyqtSignal(str); progress=pyqtSignal(object,object)
    def __init__(self,primary_source,compared_source,index_limit):
        super().__init__(); self.primary_source=primary_source; self.compared_source=compared_source; self.index_limit=int(index_limit)
    def run(self):
        try:
            cancel=lambda:getattr(self,"cancelled",lambda:False)() or QThread.currentThread().isInterruptionRequested()
            if cancel(): raise InterruptedError("Cancelled")
            report=lambda done,total:self.progress.emit(int(done),int(total))
            a=b=None
            with self.primary_source.verified_clone() as a, self.compared_source.verified_clone() as b:
                result=compare_two(a,b,max_ranges=self.index_limit,cancelled=cancel,progress=report)
                if not cancel():
                    a.verify_unchanged(); b.verify_unchanged()
            self.done.emit(result)
        except SourceChangedError as exc:
            if exc.source is not None:
                if exc.source is a or exc.source is self.primary_source: self.primary_source.mark_invalid()
                if exc.source is b or exc.source is self.compared_source: self.compared_source.mark_invalid()
            self.failed.emit(str(exc))
        except Exception as exc: self.failed.emit(str(exc))


class SearchBar(QWidget):
    requested=pyqtSignal(str,str,str)
    findAllRequested=pyqtSignal(str,str)
    queryEdited=pyqtSignal(str,str)
    focusEntered=pyqtSignal()
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        lay=QHBoxLayout(self); lay.setContentsMargins(6,4,6,4); lay.setSpacing(6)
        self.mode=ThemedComboBox(self); self.mode.addItem("Text","text"); self.mode.addItem("Hex","hex"); self.mode.setToolTip("Search as UTF-8 text or hexadecimal bytes"); self.mode.setFixedSize(118,32)
        self.entry=QLineEdit(self); self.entry.setPlaceholderText("Find text (UTF-8)"); self.entry.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed); self.entry.setMinimumWidth(180); self.entry.setFixedHeight(32)
        self.prev=QToolButton(self); self.prev.setToolTip("Find previous")
        self.next=QToolButton(self); self.next.setToolTip("Find next")
        self.find_all=QToolButton(self); self.find_all.setToolTip("Find all matches in this file")
        for button in (self.prev,self.next,self.find_all):
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly); button.setAutoRaise(False); button.setFixedSize(32,32); button.setIconSize(QSize(24,24)); button.setProperty("beeGeometry","searchButton")
        self.mode.setProperty("beeGeometry","searchSelector"); self.entry.setProperty("beeGeometry","searchEntry")
        self.refresh_icons()
        lay.addWidget(self.mode); lay.addWidget(self.entry,1); lay.addWidget(self.prev); lay.addWidget(self.next); lay.addWidget(self.find_all)
        self.mode.currentIndexChanged.connect(self._changed); self.entry.textChanged.connect(self._changed); self.entry.installEventFilter(self); self.prev.clicked.connect(lambda:self._request("backward")); self.next.clicked.connect(lambda:self._request("forward")); self.find_all.clicked.connect(lambda:self.findAllRequested.emit(str(self.mode.currentData() or "text"),self.entry.text())); self._changed()
    def refresh_icons(self):
        self.mode.ensurePolished(); self.mode.setFixedSize(118,32)
        self.entry.ensurePolished(); self.entry.setMinimumWidth(180); self.entry.setFixedHeight(32)
        for button in (self.prev,self.next,self.find_all):
            button.ensurePolished(); button.setFixedSize(32,32); button.setIconSize(QSize(24,24))
        self.prev.setIcon(toolbar_icon("find_previous",24,self)); self.next.setIcon(toolbar_icon("find_next",24,self)); self.find_all.setIcon(toolbar_icon("find_all",24,self))

    def eventFilter(self,obj,event):
        if obj is self.entry and event.type()==QEvent.Type.FocusIn:
            self.focusEntered.emit()
        if obj is self.entry and event.type()==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
            direction="backward" if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else "forward"
            self._request(direction); return True
        return super().eventFilter(obj,event)

    def _update_placeholder(self):
        mode=str(self.mode.currentData() or "text"); self.entry.setPlaceholderText("Find text (UTF-8)" if mode=="text" else "Hex bytes: 89 50 4E 47")
    def _changed(self,*_):
        self._update_placeholder(); self.queryEdited.emit(str(self.mode.currentData() or "text"),self.entry.text())
    def _request(self,direction): self.requested.emit(str(self.mode.currentData() or "text"),self.entry.text(),direction)
    def focus_entry(self): self.entry.setFocus(); self.entry.selectAll()
    def state(self): return str(self.mode.currentData() or "text"), self.entry.text()
    def set_state(self,mode,text):
        old1=self.mode.blockSignals(True); old2=self.entry.blockSignals(True)
        try:
            idx=self.mode.findData(mode); self.mode.setCurrentIndex(idx if idx>=0 else 0); self.entry.setText(str(text or "")); self._update_placeholder()
        finally:
            self.mode.blockSignals(old1); self.entry.blockSignals(old2)


class ElidedPathLabel(QLabel):
    """Show only …/parent/file while keeping the complete path in a tooltip."""
    def __init__(self,parent=None):
        super().__init__(parent); self._path=""; self._display=""; self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
    def set_path(self,path):
        if not path:
            self._path=""; self._display="No file selected"; self.setToolTip(""); self._refresh(); return
        p=Path(path)
        self._path=str(p)
        parent=p.parent.name
        self._display=f"…/{parent}/{p.name}" if parent else f"…/{p.name}"
        self.setToolTip(self._path); self._refresh()
    def resizeEvent(self,event):
        super().resizeEvent(event); self._refresh()
    def _refresh(self):
        if not self._display: self.setText(""); return
        metrics=QFontMetrics(self.font()); self.setText(metrics.elidedText(self._display,Qt.TextElideMode.ElideLeft,max(40,self.width()-4)))


class FilePane(QWidget):
    """One inspected file plus its fixed per-file Action and Search surfaces."""
    def __init__(self, window, view: HexView, role="Primary", parent=None):
        super().__init__(parent)
        self.window=window
        self.view=view
        self.source=None
        self._source_stale=False
        self._signature_cached=False
        self._signature=None
        self.role=str(role)
        self.bookmark_fingerprint=None
        self.last_pattern=None
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        lay=QVBoxLayout(self); lay.setContentsMargins(0,0,0,0); lay.setSpacing(0)
        self.make_primary_action=window._pane_make_primary_toolbar_action(self)
        self.action_bar=CommandBar(window._pane_command_tabs_spec(self),collapsed=False,parent=self,max_rows=1,allow_collapse=False,button_pressed=lambda:window._activate_pane(self))
        self.action_bar.setObjectName(f"{self.role}ActionToolbar")
        self.action_bar.tabs.set_base_line_colour(modern_divider_colour(window))
        self.action_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.action_bar.customContextMenuRequested.connect(lambda pos:window._show_toolbar_context(self.action_bar.mapToGlobal(pos)))
        self.action_bar.tabChanged.connect(lambda _index:window._activate_pane(self))
        lay.addWidget(self.action_bar,0)
        self.search_bar=SearchBar(self)
        self.search_bar.setObjectName(f"{self.role}SearchBar")
        self.search_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.search_bar.customContextMenuRequested.connect(lambda pos:window._show_toolbar_context(self.search_bar.mapToGlobal(pos)))
        header=QWidget(self); hl=QHBoxLayout(header); hl.setContentsMargins(8,5,8,5); hl.setSpacing(5)
        self.role_label=QLabel(f"{self.role}:",header); self.role_label.setObjectName("FileRoleLabel")
        self.role_label.setTextFormat(Qt.TextFormat.RichText); self.role_label.setText(f"<b>{self.role}:</b>")
        self.path_label=ElidedPathLabel(header); self.path_label.set_path(None); self.path_label.setObjectName("FilePathLabel")
        hl.addWidget(self.role_label,0); hl.addWidget(self.path_label,1)
        lay.addWidget(header,0)
        self.header=header
        self.view.setParent(self); lay.addWidget(self.view,1)
        lay.addWidget(self.search_bar,0)
        self.search_bar.requested.connect(lambda mode,text,direction:window.search_from_pane(self,mode,text,direction))
        self.search_bar.findAllRequested.connect(lambda mode,text:window.find_all_from_pane(self,mode,text))
        self.view.cursorChanged.connect(lambda *_:window._pane_cursor_changed(self))
        self.view.selectionChanged.connect(lambda *_:window._pane_cursor_changed(self))
        self.view.sourceReadFailed.connect(window._source_read_failed)
        self.view.installEventFilter(window)

    def set_role(self, role):
        self.role=str(role)
        self.role_label.setText(f"<b>{self.role}:</b>")
        self.action_bar.setObjectName(f"{self.role}ActionToolbar")
        self.search_bar.setObjectName(f"{self.role}SearchBar")

    def set_source(self, source):
        self.source=source
        self._source_stale=False
        self._signature_cached=False; self._signature=None
        self.view.set_source(source)
        self.path_label.set_path(source.path if source else None)


class EqualLockedSplitter(QSplitter):
    """Two-pane comparison splitter locked to an exact 50:50 division.

    The comparison geometry is a presentation choice, not a user-resizable
    allocation.  The Library keeps its separate resizable outer splitter.
    """
    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setChildrenCollapsible(False)
        self.setOpaqueResize(False)
        self.setHandleWidth(3)

    def equalize(self):
        if self.count() != 2 or any(self.widget(i).isHidden() for i in range(2)):
            return
        extent = self.width() if self.orientation() == Qt.Orientation.Horizontal else self.height()
        available = max(2, int(extent) - int(self.handleWidth()))
        first = available // 2
        super().setSizes([first, available - first])
        handle = self.handle(1)
        if handle is not None:
            handle.setEnabled(False)
            handle.setCursor(Qt.CursorShape.ArrowCursor)

    def addWidget(self, widget):
        result = super().addWidget(widget)
        QTimer.singleShot(0, self.equalize)
        return result

    def insertWidget(self, index, widget):
        result = super().insertWidget(index, widget)
        QTimer.singleShot(0, self.equalize)
        return result

    def setOrientation(self, orientation):
        super().setOrientation(orientation)
        QTimer.singleShot(0, self.equalize)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.count() == 2:
            QTimer.singleShot(0, self.equalize)


class GlobalToolBar(QWidget):
    """Raised Tools/View/Help controls plus an independently visible shortcut strip."""
    def __init__(self, menus, parent=None):
        super().__init__(parent)
        self.setObjectName("GlobalToolbar")
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        lay=QHBoxLayout(self); lay.setContentsMargins(8,6,8,6); lay.setSpacing(6); lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.buttons=[]
        for text,menu in menus:
            button=QToolButton(self); button.setText(text); button.setMenu(menu)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            button.setAutoRaise(False); button.setFixedHeight(32); button.setMinimumWidth(68); button.setProperty("beeGeometry","globalMenu")
            button.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed)
            lay.addWidget(button); self.buttons.append(button)
        self.separator=QFrame(self); self.separator.setObjectName("ToolbarSeparator"); self.separator.setFrameShape(QFrame.Shape.VLine); self.separator.setFrameShadow(QFrame.Shadow.Sunken); self.separator.setFixedHeight(30); lay.addWidget(self.separator)
        self.shortcut_toolbar=QToolBar(self); self.shortcut_toolbar.setObjectName("GlobalShortcutStrip")
        self.shortcut_toolbar.setMovable(False); self.shortcut_toolbar.setFloatable(False); self.shortcut_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly); self.shortcut_toolbar.setIconSize(QSize(28,28)); self.shortcut_toolbar.setFixedHeight(32)
        self.shortcut_toolbar.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)
        lay.addWidget(self.shortcut_toolbar,0); lay.addStretch(1)
        self._menus_visible=True
        self._shortcuts_visible=True

    def set_shortcut_actions(self, actions):
        # Widget actions are owned by the strip, not by the persistent shortcut
        # inventory. Retire the old decorative separators on every rebuild.
        old_separators=[action for action in self.shortcut_toolbar.actions()
                        if action.property("beeShortcutSeparator")]
        self.shortcut_toolbar.clear()
        for action in old_separators: action.deleteLater()
        for action in actions:
            if action is None:
                separator=self.shortcut_toolbar.addWidget(ShortcutSeparator(self.shortcut_toolbar))
                separator.setProperty("beeShortcutSeparator",True)
                continue
            self.shortcut_toolbar.addAction(action)
            button=self.shortcut_toolbar.widgetForAction(action)
            if isinstance(button,QToolButton):
                button.setProperty("beeGeometry","globalShortcut"); button.ensurePolished(); button.setFixedSize(32,32); button.setIconSize(QSize(28,28)); button.setAutoRaise(False)
        for button in self.buttons:
            button.ensurePolished(); button.setFixedHeight(32); button.setMinimumWidth(68)
        self.shortcut_toolbar.setFixedHeight(32)
        self._sync_parts()

    def set_menu_buttons_visible(self, visible):
        self._menus_visible=bool(visible)
        for button in self.buttons: button.setVisible(self._menus_visible)
        self._sync_parts()

    def set_shortcuts_visible(self, visible):
        self._shortcuts_visible=bool(visible)
        self.shortcut_toolbar.setVisible(self._shortcuts_visible)
        self._sync_parts()

    def _sync_parts(self):
        self.separator.setVisible(self._menus_visible and self._shortcuts_visible and bool(self.shortcut_toolbar.actions()))
        self.setVisible(self._menus_visible or self._shortcuts_visible)


class BeespectorWindow(QMainWindow):
    def __init__(self, initial: str | None=None):
        super().__init__()
        self.settings=load_settings()
        # Theme is shared by windows in this process, not canvas settings.
        active=next((w for w in WINDOWS if not w._closing),None)
        if active is not None:
            for key in ("application_theme","retro_theme"):
                self.settings[key]=active.settings[key]
        self.retro_resources=retro_theme_resources()
        install_dialog_theme_filter()
        self._applying_shell_theme=False
        self._shell_theme_timer=QTimer(self); self._shell_theme_timer.setSingleShot(True)
        self._shell_theme_timer.timeout.connect(self._apply_queued_shell_theme)
        self.setProperty("beespectorShellTheme",self.settings["application_theme"])
        self.source:ByteSource|None=None
        self._compare_source:ByteSource|None=None
        self._search_thread=None; self._search_worker=None; self._search_target_pane=None
        self._analysis_thread=None; self._analysis_worker=None; self._analysis_target_pane=None
        self._compare_thread=None; self._compare_worker=None; self._compare_result=None; self._compare_diff_provider=None
        self._compare_page=None; self._compare_right=None; self._compare_splitter=None
        self._compare_panel_visible=False; self._syncing_pane_scroll=False; self._hidden_scroll=None
        self._compare_primary_label=None; self._compare_compared_label=None
        self._compare_state_label=None; self._compare_now_button=None
        self._external_warned=False; self._restoring_ui=True
        self.bookmark_store=BOOKMARK_STORE
        self._closing=False
        self._exporting=False
        self._close_poll=QTimer(self); self._close_poll.setSingleShot(True); self._close_poll.timeout.connect(self.close)
        self._primary_pane=None; self._compared_pane=None; self._active_pane=None
        self._pane_splitter=None; self._outer_splitter=None; self._content_widget=None
        self._library_sidebar=None; self._library_sidebar_width=max(240,min(420,int(self.settings.get("library_sidebar_width",320))))
        WINDOWS.append(self)
        self.setWindowTitle(APP_NAME); self.setObjectName("BeespectorWindow"); self.setProperty("componentId",APP_ID)
        self.resize(1120,720); self.setAcceptDrops(True)
        if ICON_PATH.exists(): self.setWindowIcon(QIcon(str(ICON_PATH)))

        # exp14 restores the real application QMenuBar while retaining the
        # raised Tools/View/Help Global Toolbar as an optional mirrored surface.
        self.view=HexView(self)
        self._apply_view_settings()
        self._make_status()
        self._make_actions()
        self._apply_toolbar_icons()
        self._make_toolbar_menus()
        self._make_dialogs()
        self._make_central()
        self._restore_ui()
        self._apply_shell_theme()
        self._restoring_ui=False
        self._capture_settings(); self._saved_settings=deepcopy(self.settings)
        self.timer=QTimer(self); self.timer.setInterval(2000); self.timer.timeout.connect(self._check_external); self.timer.start()
        if initial: QTimer.singleShot(0,lambda:None if self._closing else self.open_path(initial,self._primary_pane))

    def _make_central(self):
        self._primary_pane=FilePane(self,self.view,"Primary",self)
        self._active_pane=self._primary_pane
        self._pane_splitter=EqualLockedSplitter(Qt.Orientation.Horizontal,self)
        self._pane_splitter.addWidget(self._primary_pane)

        self._content_widget=QWidget(self); content_lay=QVBoxLayout(self._content_widget)
        content_lay.setContentsMargins(0,0,0,0); content_lay.setSpacing(6)
        self.global_toolbar=GlobalToolBar((("Tools",self.tools_menu),("View",self.view_menu),("Help",self.help_menu)),self._content_widget)
        self.global_toolbar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.global_toolbar.customContextMenuRequested.connect(lambda pos:self._show_toolbar_context(self.global_toolbar.mapToGlobal(pos)))
        self.global_toolbar.shortcut_toolbar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.global_toolbar.shortcut_toolbar.customContextMenuRequested.connect(lambda pos:self._show_toolbar_context(self.global_toolbar.shortcut_toolbar.mapToGlobal(pos)))
        self._refresh_global_shortcuts()
        content_lay.addWidget(self.global_toolbar,0)
        content_lay.addWidget(self._pane_splitter,1)

        self._library_sidebar=QFrame(self); self._library_sidebar.setObjectName("ByteLibrarySidebar"); self._library_sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True); self._library_sidebar.setFrameShape(QFrame.Shape.StyledPanel)
        lib_lay=QVBoxLayout(self._library_sidebar); lib_lay.setContentsMargins(0,0,0,0); lib_lay.setSpacing(0)
        lib_header=QWidget(self._library_sidebar); lib_header.setObjectName("ByteLibraryHeader"); lib_header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True); lib_header_lay=QHBoxLayout(lib_header); lib_header_lay.setContentsMargins(5,2,3,2); lib_header_lay.setSpacing(4)
        lib_title=QLabel("Byte Library",lib_header); lib_title.setObjectName("ByteLibraryTitle")
        self._library_close=QToolButton(lib_header); self._library_close.setText("×"); self._library_close.setToolTip("Close Byte Library"); self._library_close.setAccessibleName("Close Byte Library"); self._library_close.setAutoRaise(True); self._library_close.setFixedSize(26,26); self._library_close.clicked.connect(lambda:self.set_library_visible(False))
        lib_header_lay.addWidget(lib_title,1); lib_header_lay.addWidget(self._library_close,0)
        lib_lay.addWidget(lib_header,0); lib_lay.addWidget(self.library_side,1)
        self._library_sidebar.setMinimumWidth(240); self._library_sidebar.setMaximumWidth(420)

        self._outer_splitter=QSplitter(Qt.Orientation.Horizontal,self); self._outer_splitter.setObjectName("ByteLibraryWorkspaceSplitter"); self._outer_splitter.setChildrenCollapsible(False)
        self._outer_splitter.addWidget(self._content_widget); self._outer_splitter.addWidget(self._library_sidebar)
        self._outer_splitter.setStretchFactor(0,1); self._outer_splitter.setStretchFactor(1,0)
        self._outer_splitter.splitterMoved.connect(self._library_splitter_moved)
        self.setCentralWidget(self._outer_splitter)
        self._wire_pane(self._primary_pane)
        self._apply_compare_layout(save=False)
        self._apply_library_layout(save=False)
        self._apply_toolbar_visibility(save=False)
        self.next_tab_shortcut=QShortcut(QKeySequence("Ctrl+Tab"),self); self.next_tab_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut); self.next_tab_shortcut.activated.connect(lambda:self._active_pane.action_bar.next_tab() if self._active_pane else None)
        self.prev_tab_shortcut=QShortcut(QKeySequence("Ctrl+Shift+Tab"),self); self.prev_tab_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut); self.prev_tab_shortcut.activated.connect(lambda:self._active_pane.action_bar.previous_tab() if self._active_pane else None)

    def _new_hex_view(self,parent):
        view=HexView(parent)
        view.set_bytes_per_row(self.settings["bytes_per_row"]); view.set_show_ascii(self.settings["show_ascii"]); view.set_show_offset(self.settings["show_offset"]); view.set_show_column_identifiers(self.settings.get("show_column_identifiers",True)); view.set_colour_scheme(self.settings["colour_scheme"]); view.set_offset_mode(self.settings.get("offset_mode","hex")); view.set_display_font(self.view.display_font())
        return view

    def _pane_make_primary_toolbar_action(self,pane):
        proxy=QAction(self.a_make_primary.icon(),self.a_make_primary.text(),pane)
        proxy.setProperty("shortcutDisplay","Ctrl+Shift+P")
        proxy.triggered.connect(lambda _checked=False,p=pane:self._trigger_make_primary_for_pane(p))
        proxy.setEnabled(False)
        return proxy

    def _trigger_make_primary_for_pane(self,pane):
        if pane is None or pane is not self._compared_pane or pane.source is None: return
        self._activate_pane(pane); self._update_enabled()
        if self.a_make_primary.isEnabled(): self.a_make_primary.trigger()

    def _pane_command_tabs_spec(self,pane=None):
        make_primary=getattr(pane,"make_primary_action",self.a_make_primary)
        return [
            ("File",[[self.a_open,self.a_reload,None,self.a_info,self.a_open_folder,None,make_primary,self.a_detach,self.a_close,None,self.a_exit]]),
            ("Edit",[[self.a_select_all,None,self.a_copy,self.a_copy_compact,self.a_copy_escaped,self.a_copy_ascii,None,self.a_copy_offset,self.a_copy_offset_bytes,None,self.a_export]]),
            ("Inspect",[[self.a_goto,None,self.a_inspector,self.a_checksums,self.a_entropy,None,self.a_strings,self.a_runs,None,self.a_add_bookmark,self.a_bookmarks]]),
        ]

    def _wire_pane(self,pane):
        if not hasattr(pane,"info_d"):
            self._attach_pane_dialogs(pane)
        pane.search_bar.queryEdited.connect(lambda *_:self._activate_pane(pane))
        pane.search_bar.focusEntered.connect(lambda:self._activate_pane(pane))
        pane.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        pane.customContextMenuRequested.connect(lambda pos:self._show_toolbar_context(pane.mapToGlobal(pos)))
        pane.view.verticalScrollBar().valueChanged.connect(lambda value,p=pane:self._sync_pane_scroll(p,"vertical",value))
        pane.view.horizontalScrollBar().valueChanged.connect(lambda value,p=pane:self._sync_pane_scroll(p,"horizontal",value))

    def _sync_pane_scroll(self,pane,axis,value):
        if not self._compare_panel_visible or self._syncing_pane_scroll: return
        if pane is self._primary_pane: other=self._compared_pane
        elif pane is self._compared_pane: other=self._primary_pane
        else: return
        if other is None: return
        bar=other.view.verticalScrollBar() if axis=="vertical" else other.view.horizontalScrollBar()
        self._syncing_pane_scroll=True
        try: bar.setValue(value)
        finally: self._syncing_pane_scroll=False

    def _pane_cursor_changed(self,pane):
        self._activate_pane(pane,refresh=False)
        self._update_position()

    def _activate_pane(self,pane,refresh=True):
        if pane is None or pane not in (self._primary_pane,self._compared_pane): return
        # Worker results, signals and dialog activity cannot retarget keyboard
        # commands to a hidden file. Explicit Secondary commands reveal it.
        if pane is self._compared_pane and not self._compare_panel_visible: return
        self._active_pane=pane
        if refresh:
            self._update_enabled(); self._update_position()

    def _active_view(self):
        return self._active_pane.view if self._active_pane is not None else self.view

    def _active_source(self):
        return self._active_pane.source if self._active_pane is not None else self.source

    def _sync_role_aliases(self):
        if self._primary_pane is not None:
            self._primary_pane.set_role("Primary")
            self.view=self._primary_pane.view; self.source=self._primary_pane.source
        else:
            self.source=None
        if self._compared_pane is not None:
            self._compared_pane.set_role("Secondary")
            self._compare_right=self._compared_pane.view; self._compare_source=self._compared_pane.source
        else:
            self._compare_right=None; self._compare_source=None
        self._compare_primary_label=self._primary_pane.path_label if self._primary_pane else None
        self._compare_compared_label=self._compared_pane.path_label if self._compared_pane else None
        for pane in (self._primary_pane,self._compared_pane):
            if pane is not None and hasattr(pane,"info_d"): self._refresh_pane_dialog_titles(pane)

    def _make_compared_pane(self):
        if self._compared_pane is not None: return self._compared_pane
        pane=FilePane(self,self._new_hex_view(self._pane_splitter),"Secondary",self._pane_splitter)
        self._wire_pane(pane); self._compared_pane=pane; self._pane_splitter.addWidget(pane)
        self._compare_panel_visible=True
        self._sync_role_aliases(); self._apply_compare_layout(save=False); self._apply_toolbar_visibility(save=False)
        self._compare_page=self._content_widget
        self._set_compare_panel_visible(True)
        self._refresh_compare_geometry(); self._update_enabled()
        return pane

    def _refresh_compare_geometry(self):
        if self._primary_pane is None: return
        span=self._primary_pane.source.size if self._primary_pane.source else 0
        if self._compared_pane and self._compared_pane.source: span=max(span,self._compared_pane.source.size)
        self._primary_pane.view.set_logical_size_override(span if self._compared_pane else None)
        if self._compared_pane:
            self._compared_pane.view.set_logical_size_override(span)
        self._sync_role_aliases()
        self._update_window_title()

    def _update_window_title(self):
        if self._primary_pane and self._primary_pane.source:
            if self._compared_pane and self._compared_pane.source:
                self.setWindowTitle(f"{self._primary_pane.source.path.name} ↔ {self._compared_pane.source.path.name} — {APP_NAME}")
            else: self.setWindowTitle(f"{self._primary_pane.source.path.name} — {APP_NAME}")
        else: self.setWindowTitle(APP_NAME)

    def _library_splitter_moved(self,*_):
        if self.settings.get("library_layout","floating") in ("left","right") and self._library_sidebar.isVisible():
            self._library_sidebar_width=max(240,min(420,self._library_sidebar.width()))
            self.settings["library_sidebar_width"]=self._library_sidebar_width
            if not self._restoring_ui: self._save()

    def _compare_button_clicked(self):
        if self._compare_thread:
            self._cancel_compare(user_cancel=True)
        else:
            self.run_comparison()

    def _set_compare_state(self,text):
        label="Cancel" if self._compare_thread else "Compare Now"
        if hasattr(self,"a_compare_now"):
            self.a_compare_now.setText(label); self.a_compare_now.setEnabled(bool(self._compare_thread or (self.source and self._compare_source)))
        if text: self.statusBar().showMessage(str(text),3500)

    def _set_compare_panel_visible(self,visible):
        """Presentation only: retain both sources, jobs, dialogs and results."""
        pane=self._compared_pane
        visible=bool(visible and pane is not None)
        changed=visible!=self._compare_panel_visible or (pane is not None and pane.isHidden()==visible)
        self._compare_panel_visible=visible
        previous=self.a_compare_panel.blockSignals(True)
        try: self.a_compare_panel.setChecked(visible)
        finally: self.a_compare_panel.blockSignals(previous)
        if pane is not None and changed:
            # Resizing a splitter can clamp scrollbar ranges. Do not let that
            # overwrite the hidden pane's scroll state during the transition.
            primary=self._primary_pane.view
            vbar=primary.verticalScrollBar(); hbar=primary.horizontalScrollBar()
            row=primary._scroll_to_row(vbar.value()); horizontal=hbar.value()
            if not visible:
                self._hidden_scroll=(row,horizontal)
            elif self._hidden_scroll is not None:
                old_row,old_horizontal=self._hidden_scroll
                # Recover the prior position if expanding Primary merely
                # clamped its scroll range; otherwise follow its current view.
                if row==min(old_row,primary._scroll_to_row(vbar.maximum())): row=old_row
                if horizontal==min(old_horizontal,hbar.maximum()): horizontal=old_horizontal
            self._syncing_pane_scroll=True
            try:
                pane.setVisible(visible)
                if visible: self._pane_splitter.equalize()
                vbar.setValue(primary._row_to_scroll(row)); hbar.setValue(horizontal)
                if visible:
                    pane.view.verticalScrollBar().setValue(pane.view._row_to_scroll(row))
                    pane.view.horizontalScrollBar().setValue(horizontal)
                    self._hidden_scroll=None
            finally: self._syncing_pane_scroll=False
        if not visible:
            was_secondary=self._active_pane is pane and pane is not None
            self._active_pane=self._primary_pane
            if was_secondary and self._primary_pane is not None: self._primary_pane.view.setFocus()
        self._update_enabled(); self._update_position()

    def _ensure_compare_page(self):
        if self.source is None: return False
        if self._compared_pane is None: self._make_compared_pane()
        else: self._set_compare_panel_visible(True)
        return True

    def toggle_compared_panel(self,checked=False):
        if checked:
            if not self._ensure_compare_page():
                self._set_compare_panel_visible(False); QMessageBox.information(self,"Compare Panel","Open a primary file first."); return
            if self._compare_source is None: self.statusBar().showMessage("Compare panel ready — use Open Secondary File… to choose a second file",3000)
        else:
            self._set_compare_panel_visible(False)
            if self._compare_source is not None: self.statusBar().showMessage("Compare panel hidden — Secondary file remains loaded.",3000)

    def _open_new_window(self,path):
        w=BeespectorWindow(str(path)); w.show(); w.raise_(); w.activateWindow(); return w

    def _apply_view_settings(self):
        self.view.set_bytes_per_row(self.settings["bytes_per_row"]); self.view.set_show_ascii(self.settings["show_ascii"]); self.view.set_show_offset(self.settings["show_offset"]); self.view.set_show_column_identifiers(self.settings.get("show_column_identifiers",True)); self.view.set_colour_scheme(self.settings["colour_scheme"]); self.view.set_offset_mode(self.settings.get("offset_mode","hex"))
        font=QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        if self.settings.get("font_family"): font.setFamily(self.settings["font_family"])
        font.setPointSize(self.settings["font_size"]); requested=int(self.settings.get("font_weight",400)); allowed=[100,200,300,400,500,600,700,800,900]; font.setWeight(QFont.Weight(min(allowed,key=lambda value:abs(value-requested)))); font.setItalic(self.settings.get("font_italic",False)); self.view.set_display_font(font)

    def _act(self,text,slot,shortcut=None,checkable=False):
        a=QAction(text,self); a.triggered.connect(slot); a.setCheckable(checkable)
        # Menu indicators must not compete with action artwork. Toolbar icons remain intact.
        if checkable: a.setIconVisibleInMenu(False)
        if shortcut: a.setShortcut(QKeySequence(shortcut))
        return a

    def _make_actions(self):
        # Per-file File actions. Buttons live in both panes; whichever pane was
        # pressed becomes the action target before the shared QAction fires.
        self.a_open=self._act("Open…",self.open_dialog,"Ctrl+O")
        self.a_reload=self._act("Reload",self.reload_file,"Shift+F5")
        self.a_close=self._act("Close File",self.close_file,"Ctrl+W")
        self.a_info=self._act("File Information / Metadata…",self.show_info,"F4")
        self.a_open_folder=self._act("Open Containing Folder",self.open_containing_folder)
        self.a_make_primary=self._act("Make Primary",self.make_active_primary,"Ctrl+Shift+P")
        self.a_detach=self._act("Detach File",self.detach_file,"Ctrl+Shift+T")
        self.a_exit=self._act("Exit",self.close,"Ctrl+Q")

        # Per-file Edit / extraction.
        self.a_select_all=self._act("Select All",lambda:self._active_view().select_all(),"Ctrl+A")
        self.a_copy=self._act("Copy Hex",lambda:self._active_view().copy_selection("hex"),"Ctrl+C")
        self.a_copy_compact=self._act("Copy Compact Hex",lambda:self._active_view().copy_selection("compact"),"Ctrl+Shift+1")
        self.a_copy_escaped=self._act("Copy Escaped Bytes",lambda:self._active_view().copy_selection("escaped"),"Ctrl+Shift+2")
        self.a_copy_ascii=self._act("Copy ASCII",lambda:self._active_view().copy_selection("ascii"),"Ctrl+Shift+3")
        self.a_copy_offset=self._act("Copy Offset",lambda:self._active_view().copy_offset(),"Ctrl+Shift+4")
        self.a_copy_offset_bytes=self._act("Copy Offset + Bytes",lambda:self._active_view().copy_offset_and_bytes(),"Ctrl+Shift+5")
        self.a_export=self._act("Export Selection…",self.export_selection,"Ctrl+Shift+E")

        # Per-file Inspect. Find itself has a dedicated fixed bar per pane.
        self.a_inspector=self._act("Selection Inspector…",self.show_selection_inspector,"Ctrl+I")
        self.a_checksums=self._act("Selected Range Checksums…",self.show_selection_checksums,"Ctrl+X")
        self.a_entropy=self._act("Entropy…",self.show_entropy,"Ctrl+E")
        self.a_find=self._act("Find",self.focus_find,"Ctrl+F")
        self.a_next=self._act("Find Next",lambda:self.repeat_find("forward"))
        self.a_prev=self._act("Find Previous",lambda:self.repeat_find("backward"))
        self.a_goto=self._act("Go to Offset…",self.show_goto,"Ctrl+G")
        self.a_find_all=self._act("Find All Current Search…",self.find_all_current,"Ctrl+Shift+F")
        self.a_strings=self._act("Strings Finder…",self.show_strings,"Ctrl+Shift+S")
        self.a_runs=self._act("Repeated Byte Runs…",self.show_repeated_runs,"Ctrl+R")
        self.a_add_bookmark=self._act("Add Bookmark…",self.add_bookmark,"Ctrl+B")
        self.a_bookmarks=self._act("Manage Bookmarks…",self.show_bookmarks,"Ctrl+Shift+B")

        # Global View.
        self.a_status=self._act("Status Bar",self.toggle_status_bar,checkable=True); self.a_status.setChecked(bool(self.settings.get("status_bar_visible",True)))
        self.a_ascii=self._act("Show ASCII",self.toggle_ascii,"Ctrl+Alt+Shift+A",checkable=True); self.a_ascii.setChecked(self.settings["show_ascii"])
        self.a_offset=self._act("Show Offset",self.toggle_offset,"Ctrl+Alt+Shift+O",checkable=True); self.a_offset.setChecked(self.settings["show_offset"])
        self.a_columns=self._act("Show Column Identifiers",self.toggle_column_identifiers,"Ctrl+Alt+Shift+I",checkable=True); self.a_columns.setChecked(self.settings.get("show_column_identifiers",True))
        self.a_zoom_in=self._act("Increase Font Size",lambda:self.zoom(1),"Ctrl++")
        self.a_zoom_out=self._act("Decrease Font Size",lambda:self.zoom(-1),"Ctrl+-")
        self.a_zoom_reset=self._act("Reset Font Size",self.zoom_reset,"Ctrl+0")
        self.a_font=self._act("Display Font…",self.choose_font)
        self.a_custom_bpr=self._act("Custom…",self.custom_bpr)
        self.a_library=self._act("Byte Library",self.show_library,"F9",checkable=True); self.a_library.setChecked(bool(self.settings.get("library_visible",False)))
        self.a_cycle_library=self._act("Cycle Library Location",self.cycle_library_location,"Shift+F9")

        self.offset_mode_group=QActionGroup(self); self.offset_mode_group.setExclusive(True); self.offset_mode_actions={}
        for key,label,shortcut in (("hex","Hexadecimal","Ctrl+Alt+Shift+1"),("decimal","Decimal","Ctrl+Alt+Shift+2"),("both","Hex + Decimal","Ctrl+Alt+Shift+3")):
            a=self._act(label,lambda _=False,k=key:self.set_offset_mode(k),shortcut,checkable=True); a.setChecked(self.settings.get("offset_mode","hex")==key); self.offset_mode_group.addAction(a); self.offset_mode_actions[key]=a
        self.bpr_group=QActionGroup(self); self.bpr_group.setExclusive(True); self.bpr_actions={}
        for n in (8,16,32):
            shortcut={8:"Ctrl+1",16:"Ctrl+2",32:"Ctrl+3"}[n]; a=self._act(str(n),lambda _=False,x=n:self.set_bpr(x),shortcut,checkable=True); a.setChecked(n==self.settings["bytes_per_row"]); a.setToolTip(f"{n} bytes per row"); self.bpr_group.addAction(a); self.bpr_actions[n]=a
        self.colour_group=QActionGroup(self); self.colour_group.setExclusive(True); self.colour_actions={}
        for key,scheme in COLOUR_SCHEMES.items():
            a=self._act(scheme.label,lambda _=False,k=key:self.set_colour_scheme(k),checkable=True); a.setChecked(self.settings["colour_scheme"]==key); self.colour_group.addAction(a); self.colour_actions[key]=a
        self.a_next_colour=self._act("Next Colour Scheme",lambda _=False:self.cycle_colour_scheme(1),"F8")
        self.a_previous_colour=self._act("Previous Colour Scheme",lambda _=False:self.cycle_colour_scheme(-1),"Shift+F8")
        self.library_group=QActionGroup(self); self.library_group.setExclusive(True); self.library_actions={}
        for key,label in (("floating","Floating Only"),("left","Left Sidebar"),("right","Right Sidebar")):
            a=self._act(label,lambda checked=False,k=key:self.set_library_layout(k,checked),checkable=True); self.library_group.addAction(a); self.library_actions[key]=a
        self.drop_behavior_group=QActionGroup(self); self.drop_behavior_group.setExclusive(True); self.drop_behavior_actions={}
        for key,label in (("active","Opens on Active Window"),("new","Opens on New Window")):
            a=self._act(label,lambda _=False,k=key:self.set_drop_behavior(k),checkable=True); a.setChecked(self.settings.get("drop_behavior","active")==key); self.drop_behavior_group.addAction(a); self.drop_behavior_actions[key]=a

        # Global menus are restored in exp14. The raised Global Toolbar and its
        # shortcut strip can now be hidden independently; Menu Only remains a
        # complete interface because the QMenuBar mirrors the same actions.
        self.a_show_global_toolbar=self._act("Global Toolbar",lambda checked:self.set_toolbar_visibility("global",checked),"Ctrl+Alt+Shift+G",checkable=True); self.a_show_global_toolbar.setChecked(bool(self.settings.get("global_toolbar_visible",True)))
        self.a_show_shortcuts_bar=self._act("Shortcut Toolbar",lambda checked:self.set_toolbar_visibility("shortcuts",checked),"Ctrl+Alt+Shift+S",checkable=True); self.a_show_shortcuts_bar.setChecked(bool(self.settings.get("shortcuts_bar_visible",True)))
        self.a_show_action_toolbars=self._act("Action Toolbars",lambda checked:self.set_toolbar_visibility("actions",checked),"Ctrl+Alt+Shift+T",checkable=True); self.a_show_action_toolbars.setChecked(bool(self.settings.get("action_toolbars_visible",True)))
        self.a_show_search_bars=self._act("Search Bars",lambda checked:self.set_toolbar_visibility("search",checked),"Ctrl+Alt+Shift+F",checkable=True); self.a_show_search_bars.setChecked(bool(self.settings.get("search_bars_visible",True)))
        self.a_add_toolbar_shortcuts=self._act("Add More Shortcuts…",self.configure_global_toolbar_shortcuts)
        self.a_reset_toolbar_shortcuts=self._act("Reset Shortcut Toolbar",self.reset_global_toolbar_shortcuts)

        # Comparison layout is independent from semantic Primary/Compared role.
        self.a_switch_layout=self._act("Switch to Stacked",self.toggle_compare_layout,"Ctrl+F3")
        self.a_swap_panes=self._act("Swap Left ↔ Right",self.toggle_compare_swap,"Shift+F3")
        self.a_primary_left=self._act("Move Primary Left",lambda:self.move_primary_panel("left"),"Ctrl+H")
        self.a_primary_down=self._act("Move Primary Down",lambda:self.move_primary_panel("down"),"Ctrl+J")
        self.a_primary_up=self._act("Move Primary Up",lambda:self.move_primary_panel("up"),"Ctrl+K")
        self.a_primary_right=self._act("Move Primary Right",lambda:self.move_primary_panel("right"),"Ctrl+L")

        # Global Compare.
        self.a_compare_panel=self._act("Compare Panel",self.toggle_compared_panel,"F3",checkable=True)
        self.a_compare=self._act("Open Secondary File…",self.compare_dialog,"Ctrl+Shift+O")
        self.a_compare_now=self._act("Compare Now",self._compare_button_clicked,"F5")
        self.a_compare_index=self._act("Difference Index Limit…",self.configure_difference_index_limit)
        self.a_compare_prev=self._act("Previous Difference",self.previous_difference)
        self.a_compare_next=self._act("Next Difference",self.next_difference)
        self.a_compare_list=self._act("Differences…",self.show_differences,"Ctrl+D")
        self.a_compare_summary=self._act("Comparison Summary…",self.show_compare_summary,"Ctrl+S")
        self.a_compare_end=self._act("End Comparison",self.end_comparison,"Ctrl+Shift+W")

        # Global Help.
        self.a_docs=self._act("Documentation",self.show_docs,"F1")
        self.a_shortcuts=self._act("Keyboard Shortcuts",self.show_shortcuts,"Ctrl+Shift+/")
        self.a_github=self._act("GitHub Repository",lambda:QDesktopServices.openUrl(QUrl(REPOSITORY_URL)))
        self.a_issue=self._act("Report an Issue",lambda:QDesktopServices.openUrl(QUrl(ISSUES_URL)))
        self.a_about=self._act(f"About {APP_NAME}",self.show_about)
        # Shared file actions retain window shortcuts even when Action Toolbars are hidden.
        for action in (self.a_open,self.a_reload,self.a_close,self.a_info,self.a_open_folder,self.a_make_primary,self.a_detach,self.a_exit,self.a_select_all,self.a_copy,self.a_copy_compact,self.a_copy_escaped,self.a_copy_ascii,self.a_copy_offset,self.a_copy_offset_bytes,self.a_export,self.a_find,self.a_next,self.a_prev,self.a_find_all,self.a_goto,self.a_inspector,self.a_checksums,self.a_entropy,self.a_strings,self.a_runs,self.a_add_bookmark,self.a_bookmarks): self.addAction(action)

    def _set_action_icon(self, action, name):
        action.setProperty("toolbarIconName", name)
        action.setIcon(toolbar_icon(name,32,self))
        shortcut=action.shortcut().toString(QKeySequence.SequenceFormat.NativeText) if not action.shortcut().isEmpty() else ""
        action.setToolTip(f"{action.text()} ({shortcut})" if shortcut else action.text())

    def _apply_toolbar_icons(self):
        pairs=[
            (self.a_open,"open"),(self.a_reload,"reload"),(self.a_close,"close_file"),(self.a_info,"file_information"),(self.a_open_folder,"open"),(self.a_make_primary,"make_primary"),(self.a_detach,"drop_new"),(self.a_exit,"exit"),
            (self.a_select_all,"select_all"),(self.a_copy,"copy_hex"),(self.a_copy_compact,"copy_compact_hex"),(self.a_copy_escaped,"copy_escaped"),(self.a_copy_ascii,"copy_ascii"),(self.a_copy_offset,"copy_offset"),(self.a_copy_offset_bytes,"copy_offset_bytes"),(self.a_export,"export_selection"),
            (self.a_inspector,"selection_inspector"),(self.a_checksums,"checksums"),(self.a_entropy,"entropy"),(self.a_goto,"go_to_offset"),(self.a_strings,"strings"),(self.a_runs,"repeated_runs"),(self.a_add_bookmark,"add_bookmark"),(self.a_bookmarks,"bookmarks"),
            (self.a_find,"find"),(self.a_next,"find_next"),(self.a_prev,"find_previous"),(self.a_find_all,"find_all"),
            (self.a_status,"status_bar"),(self.a_ascii,"show_ascii"),(self.a_offset,"show_offset"),(self.a_columns,"column_ids"),(self.a_zoom_in,"zoom_in"),(self.a_zoom_out,"zoom_out"),(self.a_zoom_reset,"zoom_reset"),(self.a_font,"display_font"),(self.a_custom_bpr,"custom_bpr"),(self.a_library,"library"),(self.a_cycle_library,"library"),
            (self.library_actions["floating"],"library_floating"),(self.library_actions["left"],"library_left"),(self.library_actions["right"],"library_right"),
            (self.drop_behavior_actions["active"],"drop_active"),(self.drop_behavior_actions["new"],"drop_new"),
            (self.a_compare_panel,"compare_panel"),(self.a_compare,"open_compared"),(self.a_compare_now,"compare_now"),(self.a_compare_index,"difference_index"),(self.a_compare_prev,"previous_difference"),(self.a_compare_next,"next_difference"),(self.a_compare_list,"differences"),(self.a_compare_summary,"summary"),(self.a_compare_end,"end_comparison"),
            (self.a_docs,"documentation"),(self.a_shortcuts,"keyboard_shortcuts"),(self.a_github,"github"),(self.a_issue,"report_issue"),(self.a_about,"about"),
            (self.a_show_action_toolbars,"view"),(self.a_show_search_bars,"find"),
        ]
        for key,name in (("hex","offset_hex"),("decimal","offset_decimal"),("both","offset_both")): pairs.append((self.offset_mode_actions[key],name))
        for n in (8,16,32): pairs.append((self.bpr_actions[n],f"bpr_{n}"))
        for key,scheme in COLOUR_SCHEMES.items(): pairs.append((self.colour_actions[key],scheme.icon))
        pairs.extend(((self.a_next_colour,"find_next"),(self.a_previous_colour,"find_previous")))
        pairs.append((self.a_swap_panes,"swap_horizontal" if self.settings.get("compare_layout","side_by_side")=="side_by_side" else "swap_vertical"))
        pairs.extend(((self.a_primary_left,"swap_horizontal"),(self.a_primary_right,"swap_horizontal"),(self.a_primary_up,"swap_vertical"),(self.a_primary_down,"swap_vertical")))
        for action,name in pairs: self._set_action_icon(action,name)
        self._sync_compare_layout_action()

    def _global_shortcut_catalog(self):
        # Only window-global commands may be pinned. Pane-scoped File/Edit/
        # Inspect/Find actions remain attached to their own file pane.
        return [
            ("Tools",[
                ("compare_panel",self.a_compare_panel),("open_compared",self.a_compare),("compare_now",self.a_compare_now),("difference_index",self.a_compare_index),
                ("next_difference",self.a_compare_next),("previous_difference",self.a_compare_prev),("differences",self.a_compare_list),("comparison_summary",self.a_compare_summary),("end_comparison",self.a_compare_end),
                ("switch_layout",self.a_switch_layout),("swap_panes",self.a_swap_panes),("primary_left",self.a_primary_left),("primary_down",self.a_primary_down),("primary_up",self.a_primary_up),("primary_right",self.a_primary_right),
                ("byte_library",self.a_library),("cycle_library",self.a_cycle_library),("library_left",self.library_actions["left"]),("library_right",self.library_actions["right"]),("library_floating",self.library_actions["floating"]),
            ]),
            ("View",[
                ("status_bar",self.a_status),("action_toolbars",self.a_show_action_toolbars),("search_bars",self.a_show_search_bars),
                ("show_offset",self.a_offset),("show_ascii",self.a_ascii),("column_ids",self.a_columns),
                ("offset_hex",self.offset_mode_actions["hex"]),("offset_decimal",self.offset_mode_actions["decimal"]),("offset_both",self.offset_mode_actions["both"]),
                ("bpr_8",self.bpr_actions[8]),("bpr_16",self.bpr_actions[16]),("bpr_32",self.bpr_actions[32]),("bpr_custom",self.a_custom_bpr),
                *(("colour_"+key,self.colour_actions[key]) for key in COLOUR_SCHEME_ORDER),
                ("next_colour_scheme",self.a_next_colour),("previous_colour_scheme",self.a_previous_colour),
                ("drop_active",self.drop_behavior_actions["active"]),("drop_new",self.drop_behavior_actions["new"]),
                ("zoom_in",self.a_zoom_in),("zoom_out",self.a_zoom_out),("zoom_reset",self.a_zoom_reset),("display_font",self.a_font),
            ]),
            ("Help",[
                ("documentation",self.a_docs),("keyboard_shortcuts",self.a_shortcuts),("github",self.a_github),("report_issue",self.a_issue),("about",self.a_about),
            ]),
        ]

    def _global_action_map(self):
        return {action_id:action for _category,rows in self._global_shortcut_catalog() for action_id,action in rows}

    def _refresh_global_shortcuts(self):
        if not hasattr(self,"global_toolbar"): return
        mapping=self._global_action_map(); raw=self.settings.get("global_toolbar_shortcuts",list(DEFAULT_GLOBAL_SHORTCUTS))
        selected=[]; seen=set(); aliases={"side_by_side":"switch_layout","stacked":"switch_layout"}
        if isinstance(raw,list):
            for action_id in raw:
                action_id=aliases.get(str(action_id),str(action_id))
                if action_id in mapping and action_id not in seen: selected.append(action_id); seen.add(action_id)
                elif action_id==SHORTCUT_SEPARATOR and selected and selected[-1]!=SHORTCUT_SEPARATOR: selected.append(action_id)
        if selected and selected[-1]==SHORTCUT_SEPARATOR: selected.pop()
        self.settings["global_toolbar_shortcuts"]=selected
        self.global_toolbar.set_shortcut_actions([None if action_id==SHORTCUT_SEPARATOR else mapping[action_id] for action_id in selected])

    def configure_global_toolbar_shortcuts(self):
        dialog=GlobalToolbarShortcutDialog(self._global_shortcut_catalog(),self.settings.get("global_toolbar_shortcuts",[]),self)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            chosen=dialog.selected_ids(); old=self.settings["global_toolbar_shortcuts"]
            self.settings["global_toolbar_shortcuts"]=[x for x in old if x in chosen or x==SHORTCUT_SEPARATOR]+[x for x in chosen if x not in old]
            self._refresh_global_shortcuts(); self._save(force_shortcuts=True)

    def reset_global_toolbar_shortcuts(self):
        self.settings["global_toolbar_shortcuts"]=list(DEFAULT_GLOBAL_SHORTCUTS); self._refresh_global_shortcuts(); self._save(force_shortcuts=True); self.statusBar().showMessage("Shortcut Toolbar reset.",2500)

    def _pane_for_menu_role(self, role):
        return self._primary_pane if role=="primary" else self._compared_pane

    def _pane_proxy(self, menu, source_action, role):
        proxy=QAction(source_action.icon(),source_action.text(),menu)
        proxy.setCheckable(source_action.isCheckable())
        proxy.setIconVisibleInMenu(source_action.isIconVisibleInMenu())
        if not source_action.shortcut().isEmpty():
            proxy.setShortcut(source_action.shortcut()); proxy.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        proxy.triggered.connect(lambda _checked=False,r=role,a=source_action:self._trigger_pane_menu_action(r,a))
        if not hasattr(menu,"_pane_proxies"): menu._pane_proxies=[]
        menu._pane_proxies.append((proxy,source_action,role))
        menu.addAction(proxy); return proxy

    def _trigger_pane_menu_action(self, role, source_action):
        pane=self._pane_for_menu_role(role)
        if pane is None or (role=="compared" and pane.source is None): return
        if role=="compared": self._set_compare_panel_visible(True)
        self._activate_pane(pane); self._update_enabled()
        if source_action.isEnabled(): source_action.trigger()

    def _sync_pane_proxy_menu(self, menu, role):
        pane=self._pane_for_menu_role(role)
        available=bool(pane is not None and (role=="primary" or pane.source is not None))
        hidden_secondary=available and role=="compared" and not self._compare_panel_visible
        if hidden_secondary:
            # Compute explicit Secondary menu availability without revealing it
            # or leaving global shortcuts targeted at an invisible pane.
            self._active_pane=pane; self._update_enabled()
        elif available: self._activate_pane(pane); self._update_enabled()
        try:
            for proxy,source_action,_role in getattr(menu,"_pane_proxies",[]):
                proxy.setText(source_action.text()); proxy.setIcon(source_action.icon())
                proxy.setEnabled(available and source_action.isEnabled()); proxy.setChecked(source_action.isChecked())
        finally:
            if hidden_secondary:
                self._active_pane=self._primary_pane; self._update_enabled()

    def _add_file_actions(self, menu, role):
        self._pane_proxy(menu,self.a_open,role); self._pane_proxy(menu,self.a_reload,role); menu.addSeparator()
        self._pane_proxy(menu,self.a_info,role); self._pane_proxy(menu,self.a_open_folder,role); menu.addSeparator()
        if role=="compared": self._pane_proxy(menu,self.a_make_primary,role)
        self._pane_proxy(menu,self.a_detach,role); self._pane_proxy(menu,self.a_close,role)

    def _add_edit_actions(self, menu, role):
        self._pane_proxy(menu,self.a_select_all,role); menu.addSeparator()
        for action in (self.a_copy,self.a_copy_compact,self.a_copy_escaped,self.a_copy_ascii): self._pane_proxy(menu,action,role)
        menu.addSeparator()
        for action in (self.a_copy_offset,self.a_copy_offset_bytes): self._pane_proxy(menu,action,role)
        menu.addSeparator(); self._pane_proxy(menu,self.a_export,role)

    def _add_inspect_actions(self, menu, role):
        groups=((self.a_goto,), (self.a_find,self.a_next,self.a_prev,self.a_find_all), (self.a_inspector,self.a_checksums,self.a_entropy), (self.a_strings,self.a_runs), (self.a_add_bookmark,self.a_bookmarks))
        for index,group in enumerate(groups):
            if index: menu.addSeparator()
            for action in group: self._pane_proxy(menu,action,role)

    def _sync_compared_submenus(self):
        enabled=bool(self._compared_pane is not None and self._compared_pane.source is not None)
        for menu in (self.compared_file_menu,self.compared_edit_menu,self.compared_inspect_menu): menu.setEnabled(enabled)

    def _make_toolbar_menus(self):
        # exp14 restores a real QMenuBar. File/Edit/Inspect are Primary-first
        # menus and each ends with a Compared-file submenu. Tools/View/Help are
        # genuinely window-global and are also exposed by the raised Global
        # Toolbar so the two surfaces remain aligned.
        self.file_menu=QMenu("File",self); self.file_menu.aboutToShow.connect(lambda:self._sync_pane_proxy_menu(self.file_menu,"primary"))
        self._add_file_actions(self.file_menu,"primary")
        self.file_menu.addSeparator(); self.compared_file_menu=self.file_menu.addMenu("Secondary File")
        self.compared_file_menu.aboutToShow.connect(lambda:self._sync_pane_proxy_menu(self.compared_file_menu,"compared")); self._add_file_actions(self.compared_file_menu,"compared")
        self.file_menu.addSeparator(); self.file_menu.addAction(self.a_exit)

        self.edit_menu=QMenu("Edit",self); self.edit_menu.aboutToShow.connect(lambda:self._sync_pane_proxy_menu(self.edit_menu,"primary"))
        self._add_edit_actions(self.edit_menu,"primary")
        self.edit_menu.addSeparator(); self.compared_edit_menu=self.edit_menu.addMenu("Edit Secondary")
        self.compared_edit_menu.aboutToShow.connect(lambda:self._sync_pane_proxy_menu(self.compared_edit_menu,"compared")); self._add_edit_actions(self.compared_edit_menu,"compared")

        self.inspect_menu=QMenu("Inspect",self); self.inspect_menu.aboutToShow.connect(lambda:self._sync_pane_proxy_menu(self.inspect_menu,"primary"))
        self._add_inspect_actions(self.inspect_menu,"primary")
        self.inspect_menu.addSeparator(); self.compared_inspect_menu=self.inspect_menu.addMenu("Inspect Secondary")
        self.compared_inspect_menu.aboutToShow.connect(lambda:self._sync_pane_proxy_menu(self.compared_inspect_menu,"compared")); self._add_inspect_actions(self.compared_inspect_menu,"compared")

        self.tools_menu=QMenu("Tools",self)
        self.tools_menu.addAction(self.a_compare_panel); self.tools_menu.addAction(self.a_compare)
        self.tools_menu.addSeparator(); self.tools_menu.addAction(self.a_compare_now); self.tools_menu.addAction(self.a_compare_end)
        self.tools_menu.addSeparator()
        for action in (self.a_compare_next,self.a_compare_prev,self.a_compare_list,self.a_compare_summary): self.tools_menu.addAction(action)
        self.tools_menu.addSeparator()
        self.compare_settings_menu=self.tools_menu.addMenu("Compare Settings")
        self.compare_settings_menu.addAction(self.a_switch_layout); self.compare_settings_menu.addAction(self.a_swap_panes)
        self.compare_settings_menu.addSeparator(); self.compare_settings_menu.addAction(self.a_primary_left); self.compare_settings_menu.addAction(self.a_primary_right); self.compare_settings_menu.addAction(self.a_primary_up); self.compare_settings_menu.addAction(self.a_primary_down)
        self.compare_settings_menu.addSeparator(); self.compare_settings_menu.addAction(self.a_compare_index)
        self.tools_menu.addSeparator(); self.tools_menu.addAction(self.a_library)
        library_settings=self.tools_menu.addMenu("Library Settings")
        library_settings.addAction(self.library_actions["left"]); library_settings.addAction(self.library_actions["right"]); library_settings.addAction(self.library_actions["floating"])
        library_settings.addSeparator(); library_settings.addAction(self.a_cycle_library)

        self.view_menu=QMenu("View",self)
        self.application_theme_group=QActionGroup(self); self.application_theme_group.setExclusive(True)
        self.application_theme_actions={}
        for key,label in (("dark","Dark"),("light","Light")):
            action=self._act(label,lambda checked=False,k=key: checked and self.set_application_theme(k),checkable=True)
            self.application_theme_group.addAction(action); self.application_theme_actions[key]=action
        self.retro_theme_action=self._act("Chicago95/Raleigh",self.toggle_retro_theme,checkable=True)
        self.retro_theme_action.setEnabled(bool(self.retro_resources))
        self.retro_theme_action.setToolTip("Use Chicago95 in Light mode or Raleigh-derived Retro Dark.")
        self._sync_theme_actions()
        toolbars=self.view_menu.addMenu("Toolbars")
        toolbars.addAction(self.a_show_global_toolbar); toolbars.addAction(self.a_show_shortcuts_bar); toolbars.addSeparator()
        toolbars.addAction(self.a_add_toolbar_shortcuts); toolbars.addAction(self.a_reset_toolbar_shortcuts)
        toolbars.addSeparator(); toolbars.addAction(self.a_show_action_toolbars); toolbars.addAction(self.a_show_search_bars)
        self.view_menu.addAction(self.a_status); self.view_menu.addSeparator()
        self.view_menu.addAction(self.a_offset)
        self.offset_display_menu=self.view_menu.addMenu("Offset Display")
        for key in ("hex","decimal","both"): self.offset_display_menu.addAction(self.offset_mode_actions[key])
        self.view_menu.addAction(self.a_ascii); self.view_menu.addAction(self.a_columns)
        bpr=self.view_menu.addMenu("Bytes per Row")
        for n in (8,16,32): bpr.addAction(self.bpr_actions[n])
        bpr.addSeparator(); bpr.addAction(self.a_custom_bpr)
        self.view_menu.addSeparator()
        colours=self.view_menu.addMenu("Text Colours")
        for i,key in enumerate(COLOUR_SCHEME_ORDER):
            if i in (4,6): colours.addSeparator()
            colours.addAction(self.colour_actions[key])
        colours.addSeparator(); colours.addAction(self.a_next_colour); colours.addAction(self.a_previous_colour)
        self.view_menu.addAction(self.a_font)
        font_size=self.view_menu.addMenu("Font Size")
        font_size.addAction(self.a_zoom_reset); font_size.addSeparator(); font_size.addAction(self.a_zoom_in); font_size.addAction(self.a_zoom_out)
        self.view_menu.addSeparator()
        theme_menu=self.view_menu.addMenu("App Theme")
        for key in ("dark","light"): theme_menu.addAction(self.application_theme_actions[key])
        theme_menu.addSeparator(); theme_menu.addAction(self.retro_theme_action)
        drag_drop=self.view_menu.addMenu("App Drag-and-Drop"); drag_drop.addAction(self.drop_behavior_actions["active"]); drag_drop.addAction(self.drop_behavior_actions["new"])

        self.help_menu=QMenu("Help",self)
        self.help_menu.addAction(self.a_docs); self.help_menu.addAction(self.a_shortcuts); self.help_menu.addSeparator(); self.help_menu.addAction(self.a_github); self.help_menu.addAction(self.a_issue); self.help_menu.addSeparator(); self.help_menu.addAction(self.a_about)

        mb=self.menuBar(); mb.clear()
        for menu in (self.file_menu,self.edit_menu,self.inspect_menu,self.tools_menu,self.view_menu,self.help_menu): mb.addMenu(menu)
        self.offset_display_menu.setEnabled(self.a_offset.isChecked())
        self._sync_compared_submenus()

    def _show_toolbar_context(self,global_pos):
        menu=QMenu(self)
        menu.addAction(self.a_show_global_toolbar); menu.addAction(self.a_show_shortcuts_bar); menu.addSeparator()
        menu.addAction(self.a_show_action_toolbars); menu.addAction(self.a_show_search_bars); menu.addSeparator()
        menu.addAction(self.a_add_toolbar_shortcuts); menu.addAction(self.a_reset_toolbar_shortcuts)
        menu.exec(global_pos)

    def _sync_theme_actions(self):
        for key,action in self.application_theme_actions.items():
            action.blockSignals(True); action.setChecked(key==self.settings["application_theme"]); action.blockSignals(False)
        self.retro_theme_action.blockSignals(True)
        self.retro_theme_action.setChecked(bool(self.settings["retro_theme"] and self.retro_resources))
        self.retro_theme_action.blockSignals(False)

    def _refresh_theme_icons(self):
        self._apply_toolbar_icons()
        for pane in (self._primary_pane,self._compared_pane):
            if pane is not None:
                pane.make_primary_action.setIcon(self.a_make_primary.icon())
                pane.search_bar.refresh_icons()
                pane.action_bar.tabs.set_base_line_colour(modern_divider_colour(self))
                pane.action_bar.refresh_geometry()
        # Proxy action icons must refresh without invoking menu activation.
        for menu in self.findChildren(QMenu):
            for proxy,source_action,_role in getattr(menu,"_pane_proxies",[]):
                proxy.setIcon(source_action.icon())
        self._refresh_global_shortcuts()

    def _theme_dialog_bases(self):
        # Retained dialogs refresh on theme changes; the shared Show filter also
        # themes transient dialogs created after the last shell refresh.
        for dialog in self.findChildren(QDialog):
            apply_dialog_appearance(dialog,self)

    def _refresh_library_button_geometry(self):
        self.library_side.refresh_button_geometry()
        self.library_d.library.refresh_button_geometry()
        # The existing preferred sidebar width remains; raise the minimum only
        # when the effective font/style requires more space to show all labels.
        self._library_sidebar.layout().invalidate()
        minimum=max(240,self._library_sidebar.minimumSizeHint().width())
        self._library_sidebar.setMaximumWidth(max(420,minimum))
        self._library_sidebar.setMinimumWidth(minimum)

    def _refresh_library_close_icon(self):
        button=self._library_close
        icon=QIcon()
        if self.settings["retro_theme"] and self.retro_resources:
            if self.settings["application_theme"]=="dark":
                path=self.retro_resources["raleigh_root"]/"original/generic/16/window-close.png"
                size=QSize(16,16)
            else:
                path=self.retro_resources["root"]/"original/gtk-3.0/buttons/icon-close.png"
                size=QSize(10,11)
            icon=QIcon(str(path))
            if not icon.isNull(): button.setIconSize(size)
        button.setIcon(icon)
        button.setText("×" if icon.isNull() else "")

    def _apply_shell_theme(self):
        if self._closing or self._applying_shell_theme: return
        self._applying_shell_theme=True
        try:
            theme=self.settings["application_theme"]
            self.setProperty("beespectorShellTheme",theme)
            if self.settings["retro_theme"] and self.retro_resources:
                apply_retro_theme(self,theme,self.retro_resources)
            else:
                apply_linspectacles_theme(self,theme)
            self._refresh_library_close_icon()
            self._sync_theme_actions()
            self._theme_dialog_bases()
            self._refresh_library_button_geometry()
            self._refresh_theme_icons()
            self.about_d.apply_link_palette(theme,bool(self.settings["retro_theme"] and self.retro_resources))
        finally:
            self._applying_shell_theme=False

    def _apply_queued_shell_theme(self):
        if self._closing: return
        if QApplication.activePopupWidget() is not None:
            self._shell_theme_timer.start(20); return
        self._apply_shell_theme()

    def _change_shell_setting(self,key,value):
        if self._closing: return
        for window in tuple(WINDOWS):
            if window._closing: continue
            window.settings[key]=value
            window._sync_theme_actions()
            window._shell_theme_timer.start(0)
        try:
            # Write only the two theme keys; never publish unrelated window state.
            save_settings({k:self.settings[k] for k in ("application_theme","retro_theme")},baseline=self._saved_settings)
        except (OSError,ValueError) as exc:
            self.statusBar().showMessage(f"Configuration not saved: {exc}",5000)
            return
        for window in tuple(WINDOWS):
            if not window._closing:
                for k in ("application_theme","retro_theme"):
                    window._saved_settings[k]=window.settings[k]

    def set_application_theme(self,theme):
        if theme in ("dark","light"): self._change_shell_setting("application_theme",theme)

    def toggle_retro_theme(self,checked):
        if self.retro_resources: self._change_shell_setting("retro_theme",bool(checked))

    def _queue_host_appearance_refresh(self):
        if not getattr(self,"_restoring_ui",True) and not getattr(self,"_applying_shell_theme",True) and not self._closing:
            self._shell_theme_timer.start(0)

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange,QEvent.Type.StyleChange,QEvent.Type.FontChange):
            self._queue_host_appearance_refresh()

    def eventFilter(self,obj,event):
        if isinstance(obj,HexView):
            if event.type() in (QEvent.Type.FocusIn,QEvent.Type.MouseButtonPress):
                for pane in (self._primary_pane,self._compared_pane):
                    if pane is not None and pane.view is obj:
                        self._activate_pane(pane); break
            elif event.type()==QEvent.Type.ContextMenu:
                for pane in (self._primary_pane,self._compared_pane):
                    if pane is not None and pane.view is obj: self._activate_pane(pane)
                # Let HexView display its own Copy context menu.
        return super().eventFilter(obj,event)

    def _make_status(self):
        sb=self.statusBar(); self.sig_label=QLabel("No file"); self.pos_label=QLabel("Offset —"); self.size_label=QLabel(""); self.ro_label=QLabel("READ ONLY")
        sb.addWidget(self.sig_label,1); sb.addPermanentWidget(self.pos_label); sb.addPermanentWidget(self.size_label); sb.addPermanentWidget(self.ro_label)

    def _make_dialogs(self):
        # View / Compare / Help are genuinely window-global. File / Edit /
        # Inspect dialogs are created separately for each FilePane so opening a
        # tool for Compared can never retarget or overwrite Primary's dialog.
        self.library_d=ByteLibraryDialog(self); self.library_d.findRequested.connect(self.find_library_pattern); self.library_d.findAllRequested.connect(self.find_library_all); self.library_d.closed.connect(self._library_dialog_closed)
        self.library_d.addAction(self.a_library); self.library_d.addAction(self.a_cycle_library)
        self.library_side=ByteLibraryWidget(self); self.library_side.findRequested.connect(self.find_library_pattern); self.library_side.findAllRequested.connect(self.find_library_all)
        self.compare_results_d=OffsetResultsDialog(f"Differences — {APP_NAME}",self); self.compare_results_d.jumpRequested.connect(self.go_to_difference)
        self.compare_summary_d=SimpleReportDialog(f"Comparison Summary — {APP_NAME}",self)
        docs=(PROGRAM_ROOT/"docs"/"README.md").read_text(encoding="utf-8"); self.docs_d=TextDialog(f"Documentation — {APP_NAME}",docs,self)
        shortcut_groups=[
            ("File",[("Open",self.a_open),("File Information / Metadata",self.a_info),("Reload",self.a_reload),("Make Primary",self.a_make_primary),("Detach File",self.a_detach),("Close File",self.a_close),("Exit",self.a_exit)]),
            ("Edit",[("Select All",self.a_select_all),("Copy Hex",self.a_copy),("Copy Compact Hex",self.a_copy_compact),("Copy Escaped Bytes",self.a_copy_escaped),("Copy ASCII",self.a_copy_ascii),("Copy Offset",self.a_copy_offset),("Copy Offset + Bytes",self.a_copy_offset_bytes),("Export Selection",self.a_export)]),
            ("Inspect",[("Focus Search Bar",self.a_find),("Find Next (in Search Bar)",QKeySequence("Return")),("Find Previous (in Search Bar)",QKeySequence("Shift+Return")),("Go to Offset",self.a_goto),("Find All Current Search",self.a_find_all),("Strings Finder",self.a_strings),("Repeated Byte Runs",self.a_runs),("Selected Range Checksums",self.a_checksums),("Add Bookmark",self.a_add_bookmark),("Manage Bookmarks",self.a_bookmarks),("Selection Inspector",self.a_inspector),("Entropy",self.a_entropy)]),
            ("Tools",[("Compare Panel",self.a_compare_panel),("Open Secondary File",self.a_compare),("Compare Now",self.a_compare_now),("Differences",self.a_compare_list),("Comparison Summary",self.a_compare_summary),("End Comparison",self.a_compare_end),("Byte Library",self.a_library),("Cycle Library Location",self.a_cycle_library),("Switch Comparison Layout",self.a_switch_layout),("Swap Pane Positions",self.a_swap_panes),("Move Primary Left",self.a_primary_left),("Move Primary Down",self.a_primary_down),("Move Primary Up",self.a_primary_up),("Move Primary Right",self.a_primary_right)]),
            ("View",[("Global Toolbar",self.a_show_global_toolbar),("Action Toolbars",self.a_show_action_toolbars),("Shortcut Toolbar",self.a_show_shortcuts_bar),("Search Bars",self.a_show_search_bars),("Status Bar",self.a_status),("Show Offset",self.a_offset),("Hexadecimal Offset Display",self.offset_mode_actions["hex"]),("Decimal Offset Display",self.offset_mode_actions["decimal"]),("Hex + Decimal Offset Display",self.offset_mode_actions["both"]),("Show Column Identifiers",self.a_columns),("8 Bytes Per Row",self.bpr_actions[8]),("16 Bytes Per Row",self.bpr_actions[16]),("32 Bytes Per Row",self.bpr_actions[32]),("Show ASCII",self.a_ascii),("Increase Font Size",self.a_zoom_in),("Decrease Font Size",self.a_zoom_out),("Reset Font Size",self.a_zoom_reset),("Next Colour Scheme",self.a_next_colour),("Previous Colour Scheme",self.a_previous_colour),("Next Action Tab",self.next_tab_shortcut if hasattr(self,"next_tab_shortcut") else QKeySequence("Ctrl+Tab")),("Previous Action Tab",self.prev_tab_shortcut if hasattr(self,"prev_tab_shortcut") else QKeySequence("Ctrl+Shift+Tab"))]),
            ("Help",[("Documentation",self.a_docs),("Keyboard Shortcuts",self.a_shortcuts)]),
        ]; self.shortcuts_d=KeyboardShortcutsDialog(shortcut_groups,self)
        self.about_d=AboutDialog(ICON_PATH,config_path(),self)

    def _attach_pane_dialogs(self,pane):
        """Create retained File/Edit/Inspect dialogs owned by one file pane."""
        pane.goto_d=GoToDialog(pane); pane.goto_d.requested.connect(lambda off,p=pane:self._go_to_pane(p,off,center=True))
        pane.info_d=FileInfoDialog(pane,protected_sources=_open_sources,job_owner=self)
        pane.inspector_d=SelectionInspectorDialog(pane)
        pane.findall_d=OffsetResultsDialog(f"Find All — {APP_NAME}",pane); pane.findall_d.jumpRequested.connect(lambda off,p=pane:self._go_to_pane(p,off,center=True))
        pane.strings_d=OffsetResultsDialog(f"Strings Finder — {APP_NAME}",pane); pane.strings_d.jumpRequested.connect(lambda off,p=pane:self._go_to_pane(p,off,center=True))
        pane.runs_d=OffsetResultsDialog(f"Repeated Byte Runs — {APP_NAME}",pane); pane.runs_d.jumpRequested.connect(lambda off,p=pane:self._go_to_pane(p,off,center=True))
        pane.bookmarks_d=BookmarkDialog(pane); pane.bookmarks_d.jumpRequested.connect(lambda off,p=pane:self._go_to_pane(p,off,center=True)); pane.bookmarks_d.removeRequested.connect(lambda off,p=pane:self.remove_bookmark(p,off)); pane.bookmarks_d.clearRequested.connect(lambda p=pane:self.clear_bookmarks(p))
        pane.checksum_d=SimpleReportDialog(f"Selected Range Checksums — {APP_NAME}",pane)
        pane.entropy_d=SimpleReportDialog(f"Entropy — {APP_NAME}",pane)
        self._refresh_pane_dialog_titles(pane)
        if not self._restoring_ui: self._theme_dialog_bases()

    def _refresh_pane_dialog_titles(self,pane):
        if pane is None: return
        suffix=f"{pane.role} — {APP_NAME}"
        for attr,base in (("goto_d","Go to Offset"),("info_d","File Information"),("inspector_d","Selection Inspector"),("findall_d","Find All"),("strings_d","Strings Finder"),("runs_d","Repeated Byte Runs"),("bookmarks_d","Bookmarks"),("checksum_d","Selected Range Checksums"),("entropy_d","Entropy")):
            dialog=getattr(pane,attr,None)
            if dialog is not None: dialog.setWindowTitle(f"{base} — {suffix}")

    def _reset_pane_dialogs(self,pane,hide=True):
        if pane is None: return
        info=getattr(pane,"info_d",None)
        if info is not None: info.set_source(None)
        for attr in ("findall_d","strings_d","runs_d"):
            dialog=getattr(pane,attr,None)
            if dialog is not None: dialog.set_rows([],"")
        bookmarks=getattr(pane,"bookmarks_d",None)
        if bookmarks is not None: bookmarks.set_bookmarks([])
        inspector=getattr(pane,"inspector_d",None)
        if inspector is not None: inspector.set_values("—",{})
        for attr in ("checksum_d","entropy_d"):
            dialog=getattr(pane,attr,None)
            if dialog is not None: dialog.set_text("")
        if hide:
            for attr in ("goto_d","info_d","inspector_d","findall_d","strings_d","runs_d","bookmarks_d","checksum_d","entropy_d"):
                dialog=getattr(pane,attr,None)
                if dialog is not None: dialog.hide()

    def _shutdown_pane_dialogs(self,pane):
        if pane is None: return
        info=getattr(pane,"info_d",None)
        if info is not None: info.shutdown()

    def focus_find(self):
        pane=self._active_pane or self._primary_pane
        if pane is not None:
            if not pane.search_bar.isVisible(): self.set_toolbar_visibility("search",True)
            pane.search_bar.focus_entry()

    def search_from_pane(self,pane,mode,text,direction):
        if pane is None or pane.source is None or pane._source_stale or self._search_thread: return
        self._activate_pane(pane)
        pattern=self._pattern_for(mode,text)
        if not pattern: return
        pane.last_pattern=bytes(pattern)
        a,b=pane.view.selection_range(); start=b if direction=="forward" else a
        if pane.view.selection_range()==(0,1) and pane.view.cursor_offset==0: start=0
        self._launch_search_for(pane,pane.last_pattern,direction,start)

    def find_all_from_pane(self,pane,mode,text):
        if pane is None or pane.source is None: return
        self._activate_pane(pane); pattern=self._pattern_for(mode,text)
        if not pattern: return
        pane.last_pattern=bytes(pattern); self._launch_analysis("find_all",{"pattern":pane.last_pattern,"start":0},pane=pane)

    def _pattern_for(self,mode,text):
        try: return encode_text_pattern(text) if mode=="text" else parse_hex_pattern(text)
        except ValueError as exc: self.statusBar().showMessage(str(exc),4000); return None

    def _capture_settings(self):
        base_view=self._primary_pane.view if self._primary_pane else self.view
        font=base_view.display_font()
        self.settings.update({"bytes_per_row":base_view.bytes_per_row,"show_ascii":base_view.show_ascii,"show_offset":base_view.show_offset,"show_column_identifiers":base_view.show_column_identifiers,"font_family":font.family(),"font_size":base_view.font_size(),"font_weight":int(font.weight()),"font_italic":font.italic(),"colour_scheme":base_view.colour_scheme,"offset_mode":base_view.offset_mode,"status_bar_visible":not self.statusBar().isHidden(),"global_toolbar_visible":bool(self.a_show_global_toolbar.isChecked()),"shortcuts_bar_visible":bool(self.a_show_shortcuts_bar.isChecked()),"action_toolbars_visible":bool(self.a_show_action_toolbars.isChecked()),"search_bars_visible":bool(self.a_show_search_bars.isChecked()),"library_sidebar_width":int(self._library_sidebar_width),"library_visible":bool(self.settings.get("library_visible",False)),"compare_swapped":bool(self.settings.get("compare_swapped",False))})
        self.settings["window_geometry"]=bytes(self.saveGeometry()).hex()

    def _save(self,*,force_shortcuts=False):
        if self._restoring_ui: return
        try:
            self._capture_settings(); baseline=self._saved_settings
            if force_shortcuts: baseline=dict(baseline,global_toolbar_shortcuts=None)
            save_settings(self.settings,baseline=baseline); self._saved_settings=deepcopy(self.settings)
        except (OSError,ValueError) as exc: self.statusBar().showMessage(f"Configuration not saved: {exc}",5000)

    def _restore_ui(self):
        geom=self.settings.get("window_geometry","")
        try:
            if geom: self.restoreGeometry(QByteArray.fromHex(QByteArray(geom.encode("ascii"))))
        except Exception: pass
        status_visible=bool(self.settings.get("status_bar_visible",True)); self.statusBar().setVisible(status_visible); self.a_status.blockSignals(True); self.a_status.setChecked(status_visible); self.a_status.blockSignals(False)
        self._apply_toolbar_visibility(save=False); self._apply_compare_layout(save=False); self._apply_library_layout(save=False)

    def toggle_status_bar(self,checked):
        visible=bool(checked); self.statusBar().setVisible(visible); self.settings["status_bar_visible"]=visible
        self.a_status.blockSignals(True); self.a_status.setChecked(visible); self.a_status.blockSignals(False)
        if not self._restoring_ui: self._save()

    def set_toolbar_visibility(self,kind,visible):
        visible=bool(visible)
        if kind=="global": self.settings["global_toolbar_visible"]=visible; self.a_show_global_toolbar.setChecked(visible)
        elif kind=="shortcuts": self.settings["shortcuts_bar_visible"]=visible; self.a_show_shortcuts_bar.setChecked(visible)
        elif kind=="actions": self.settings["action_toolbars_visible"]=visible; self.a_show_action_toolbars.setChecked(visible)
        elif kind=="search": self.settings["search_bars_visible"]=visible; self.a_show_search_bars.setChecked(visible)
        else: return
        self._apply_toolbar_visibility(save=True)

    def _apply_toolbar_visibility(self,save=False):
        gv=bool(self.settings.get("global_toolbar_visible",True)); sv=bool(self.settings.get("shortcuts_bar_visible",True))
        av=bool(self.settings.get("action_toolbars_visible",True)); fv=bool(self.settings.get("search_bars_visible",True))
        if hasattr(self,"global_toolbar"):
            self.global_toolbar.set_menu_buttons_visible(gv); self.global_toolbar.set_shortcuts_visible(sv)
        for pane in (self._primary_pane,self._compared_pane):
            if pane is not None:
                pane.action_bar.setVisible(av); pane.search_bar.setVisible(fv)
        for action,value in ((self.a_show_global_toolbar,gv),(self.a_show_shortcuts_bar,sv),(self.a_show_action_toolbars,av),(self.a_show_search_bars,fv)):
            action.blockSignals(True); action.setChecked(value); action.blockSignals(False)
        if save and not self._restoring_ui: self._save()

    def move_primary_panel(self, direction):
        """Place semantic Primary on an explicit side using Vim-style directions."""
        mapping={
            "left":("side_by_side",False,"Primary moved left."),
            "right":("side_by_side",True,"Primary moved right."),
            "up":("stacked",False,"Primary moved up."),
            "down":("stacked",True,"Primary moved down."),
        }
        if direction not in mapping:
            return
        layout,swapped,message=mapping[direction]
        self.settings["compare_layout"]=layout
        self.settings["compare_swapped"]=swapped
        self._apply_compare_layout(save=True)
        self.statusBar().showMessage(message,2000)

    def set_compare_layout(self,layout):
        if layout not in ("side_by_side","stacked"): return
        self.settings["compare_layout"]=layout
        self._apply_compare_layout(save=True)

    def toggle_compare_layout(self,checked=False):
        self.set_compare_layout("stacked" if self.settings.get("compare_layout","side_by_side")=="side_by_side" else "side_by_side")

    def _sync_compare_layout_action(self):
        stacked=self.settings.get("compare_layout","side_by_side")=="stacked"
        self.a_switch_layout.setText("Switch to Side by Side" if stacked else "Switch to Stacked")
        self._set_action_icon(self.a_switch_layout,"side_by_side" if stacked else "stacked")

    def toggle_compare_swap(self,checked=False):
        self.settings["compare_swapped"]=not self.settings.get("compare_swapped",False); self._apply_compare_layout(save=True)

    def _apply_compare_layout(self,save=False):
        if not self._pane_splitter: return
        layout=self.settings.get("compare_layout","side_by_side")
        if layout not in ("side_by_side","stacked"): layout="side_by_side"
        self._sync_compare_layout_action()
        self._pane_splitter.setOrientation(Qt.Orientation.Horizontal if layout=="side_by_side" else Qt.Orientation.Vertical)
        swapped=bool(self.settings.get("compare_swapped",False))
        self.a_swap_panes.setText("Swap Left ↔ Right" if layout=="side_by_side" else "Swap Top ↔ Bottom")
        self._set_action_icon(self.a_swap_panes,"swap_horizontal" if layout=="side_by_side" else "swap_vertical")
        if self._compared_pane is not None:
            first=self._compared_pane if swapped else self._primary_pane
            second=self._primary_pane if swapped else self._compared_pane
            if self._pane_splitter.widget(0) is not first: self._pane_splitter.insertWidget(0,first)
            if self._pane_splitter.widget(1) is not second: self._pane_splitter.insertWidget(1,second)
            self._compared_pane.setVisible(self._compare_panel_visible)
            self._pane_splitter.equalize()
        if save and not self._restoring_ui: self._save()

    def _sync_library_actions(self):
        layout=self.settings.get("library_layout","floating")
        visible=bool(self.settings.get("library_visible",False))
        self.a_library.blockSignals(True); self.a_library.setChecked(visible); self.a_library.setText("Byte Library"); self.a_library.blockSignals(False)
        for key,a in self.library_actions.items():
            a.blockSignals(True); a.setChecked(key==layout); a.blockSignals(False)

    def set_library_visible(self,visible):
        self.settings["library_visible"]=bool(visible)
        self._apply_library_layout(save=True)

    def set_library_layout(self,layout,checked=False):
        if layout not in ("floating","left","right"): return
        if layout in ("left","right"):
            self.settings["library_last_sidebar"]=layout
        self.settings["library_layout"]=layout; self.settings["library_visible"]=True
        self._apply_library_layout(save=True)

    def cycle_library_location(self,checked=False):
        current=self.settings.get("library_layout","floating")
        if current in ("left","right"):
            self.set_library_layout("floating")
        else:
            self.set_library_layout("right" if self.settings.get("library_last_sidebar","right")=="left" else "left")

    def _apply_library_layout(self,save=False,show=False):
        if not hasattr(self,"_library_sidebar") or self._library_sidebar is None: return
        layout=self.settings.get("library_layout","floating")
        if layout not in ("floating","left","right"): layout="floating"
        visible=bool(self.settings.get("library_visible",False))
        if not visible:
            self._library_sidebar.hide(); self.library_d.hide()
        elif layout=="floating":
            self._library_sidebar.hide(); self.library_d.show(); self.library_d.raise_(); self.library_d.activateWindow()
        else:
            self.library_d.hide(); self._library_sidebar.show()
            if layout=="left":
                self._outer_splitter.insertWidget(0,self._library_sidebar); self._outer_splitter.insertWidget(1,self._content_widget)
                width=max(240,min(420,self._library_sidebar_width)); total=max(self.width(),width+500); self._outer_splitter.setSizes([width,max(400,total-width)])
            else:
                self._outer_splitter.insertWidget(0,self._content_widget); self._outer_splitter.insertWidget(1,self._library_sidebar)
                width=max(240,min(420,self._library_sidebar_width)); total=max(self.width(),width+500); self._outer_splitter.setSizes([max(400,total-width),width])
        self._sync_library_actions()
        if save and not self._restoring_ui: self._save()

    def open_dialog(self):
        pane=self._active_pane or self._primary_pane
        path,_=QFileDialog.getOpenFileName(None,"Open Binary / File")
        if path: self.open_path(path,pane)

    def open_path(self,path,pane=None,*,verified_source=None):
        pane=pane or self._active_pane or self._primary_pane
        if pane is None: return
        self._cancel_search(); self._cancel_analysis(); self._cancel_compare()
        try: new=verified_source if verified_source is not None else ByteSource(path)
        except Exception as e: QMessageBox.warning(self,"Cannot Open File",str(e)); return
        other=self._compared_pane if pane is self._primary_pane else self._primary_pane
        if other and other.source and (other.source.same_file(new.path) or other.source.same_source(new)):
            new.close(); QMessageBox.information(self,"Open File","The same file cannot occupy both comparison panes."); return
        try: new.verify_unchanged(); fingerprint=source_fingerprint(new); new.verify_unchanged()
        except Exception as exc: new.close(); QMessageBox.warning(self,"Cannot Open File",str(exc)); return
        self._reset_pane_dialogs(pane)
        if pane is self._primary_pane: self._hidden_scroll=None
        old=pane.source; pane._source_stale=False; pane.set_source(new); pane.bookmark_fingerprint=fingerprint; pane.last_pattern=None
        if old: old.close()
        self._activate_pane(pane,refresh=False); self._clear_compare_result(); self._sync_role_aliases(); self._refresh_compare_geometry(); self._external_warned=False
        if hasattr(pane,"info_d"):
            pane.info_d.set_source(new)
        self._refresh_bookmarks(pane); self._update_enabled(); self._update_position()

    def open_containing_folder(self):
        pane=self._active_pane or self._primary_pane
        if pane and pane.source:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(pane.source.path.parent)))

    def reload_file(self):
        pane=self._active_pane or self._primary_pane
        if pane and pane.source: self.open_path(str(pane.source.original_path),pane)

    def close_file(self):
        pane=self._active_pane or self._primary_pane
        if pane is None: return
        self._close_pane_file(pane)

    def _close_pane_file(self,pane):
        if pane is self._compared_pane and pane is not None:
            # Close the file, not the panel; keep its current visibility.
            self._clear_compared_data()
            return
        self._cancel_search(); self._cancel_analysis(); self._cancel_compare(); self._clear_compare_result()
        if self._compared_pane is not None:
            self._compare_panel_visible=False; self._hidden_scroll=None
            # Closing the semantic Primary while a real Compared file exists
            # promotes the remaining file to Primary even if it was hidden.
            # An empty comparison pane is never promoted accidentally.
            if pane is self._primary_pane and self._compared_pane.source is not None:
                if pane.source: pane.source.close()
                pane.set_source(None); old=pane; remaining=self._compared_pane
                self._shutdown_pane_dialogs(old); old.setParent(None); old.deleteLater(); self._primary_pane=remaining; self._compared_pane=None; self._active_pane=remaining
            else:
                # Primary closed while the Compared slot is empty: close the
                # empty slot and leave the existing Primary pane present/empty.
                empty=self._compared_pane; self._shutdown_pane_dialogs(empty); empty.setParent(None); empty.deleteLater(); self._compared_pane=None
                if pane.source: pane.source.close()
                pane.set_source(None); pane.bookmark_fingerprint=None; pane.last_pattern=None; self._reset_pane_dialogs(pane); self._active_pane=pane
            self._compare_page=None
            self.a_compare_panel.blockSignals(True); self.a_compare_panel.setChecked(False); self.a_compare_panel.blockSignals(False)
            self._primary_pane.show()
            self._sync_role_aliases()
            if self._primary_pane:
                self._primary_pane.view.set_logical_size_override(None); self._primary_pane.view.set_difference_provider(None); self._primary_pane.view.set_difference_ranges([])
            self._apply_compare_layout(save=False)
        else:
            if pane.source: pane.source.close()
            pane.set_source(None); pane.bookmark_fingerprint=None; pane.last_pattern=None; self._reset_pane_dialogs(pane); self._sync_role_aliases()
        self._refresh_compare_geometry(); self._update_enabled(); self._update_position()

    def detach_file(self):
        """Move the active comparison file into a new normal Beespector window."""
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None or self._compared_pane is None or self._primary_pane is None:
            return
        if self._primary_pane.source is None or self._compared_pane.source is None:
            return
        original=pane.source
        try: pane.source.verify_unchanged(); clone=pane.source.verified_clone()
        except Exception as exc:
            self.statusBar().showMessage(SOURCE_CHANGED_MESSAGE,5000); QMessageBox.warning(self,"Detach File",str(exc)); return
        path=str(pane.source.path)
        start,end=pane.view.selection_range(); hscroll=pane.view.horizontalScrollBar().value(); mode,text=pane.search_bar.state()
        w=BeespectorWindow(); w.show(); w.raise_(); w.activateWindow()
        w.open_path(path,w._primary_pane,verified_source=clone)
        if w._primary_pane and w._primary_pane.source is clone:
            try:
                if pane.source is not original: raise ValueError(SOURCE_CHANGED_MESSAGE)
                original.verify_unchanged(); clone.verify_unchanged()
            except Exception as exc:
                w.close(); QMessageBox.warning(self,"Detach File",str(exc)); return
            if end>start: w._primary_pane.view.set_selection(start,end-start)
            else: w._primary_pane.view.set_cursor(start)
            w._primary_pane.view.center_on_offset(start)
            w._primary_pane.view.horizontalScrollBar().setValue(hscroll)
            w._primary_pane.search_bar.set_state(mode,text)
            if pane is self._compared_pane: self.end_comparison()
            else: self._close_pane_file(pane)
            self.statusBar().showMessage("File detached to a new Beespector window.",3000)
        else:
            clone.close()
            try: w.close()
            except Exception: pass
            QMessageBox.warning(self,"Detach File","The file could not be opened in a new Beespector window, so it was left in place.")

    def make_active_primary(self):
        pane=self._active_pane
        if pane is None or self._compared_pane is None: return
        if pane is self._primary_pane:
            self.statusBar().showMessage("This file is already Primary.",2500); return
        self._cancel_compare(); self._clear_compare_result()
        self._primary_pane,self._compared_pane=self._compared_pane,self._primary_pane
        # Semantic role changes must not silently move the physical panes;
        # invert the placement flag so the same widgets stay where the user
        # put them while Primary/Compared labels exchange.
        self.settings["compare_swapped"]=not bool(self.settings.get("compare_swapped",False))
        self._sync_role_aliases(); self._active_pane=self._primary_pane; self._refresh_compare_geometry(); self._apply_compare_layout(save=False)
        self.statusBar().showMessage("Primary file changed — run Compare Now to calculate a new result.",4000); self._update_enabled(); self._update_position()

    def _update_enabled(self):
        active=self._active_pane or self._primary_pane; has=bool(active and active.source); primary_has=self.source is not None
        for a in (self.a_select_all,self.a_copy,self.a_copy_compact,self.a_copy_escaped,self.a_copy_ascii,self.a_reload,self.a_close,self.a_info,self.a_open_folder,self.a_find,self.a_next,self.a_prev,self.a_find_all,self.a_goto,self.a_strings,self.a_runs,self.a_add_bookmark,self.a_bookmarks,self.a_export,self.a_inspector,self.a_checksums,self.a_entropy,self.a_copy_offset,self.a_copy_offset_bytes): a.setEnabled(has)
        can_make_primary=bool(active is self._compared_pane and self._compared_pane and self._compared_pane.source and self._primary_pane and self._primary_pane.source)
        self.a_make_primary.setEnabled(can_make_primary)
        for pane in (self._primary_pane,self._compared_pane):
            if pane is not None and hasattr(pane,"make_primary_action"):
                pane.make_primary_action.setEnabled(bool(pane is self._compared_pane and pane.source and self._primary_pane and self._primary_pane.source))
        self.a_detach.setEnabled(bool(has and self._compared_pane is not None and self._primary_pane and self._primary_pane.source and self._compared_pane.source))
        self.a_compare.setEnabled(primary_has); self.a_compare_panel.setEnabled(primary_has)
        loaded=self._compare_source is not None; compared=self._compare_result is not None; running=self._compare_thread is not None
        self.a_compare_now.setEnabled(bool(loaded or running))
        for a in (self.a_compare_prev,self.a_compare_next,self.a_compare_list,self.a_compare_summary): a.setEnabled(compared and not running)
        self.a_compare_end.setEnabled(self._compared_pane is not None)
        if hasattr(self,"compared_file_menu"): self._sync_compared_submenus()

    def show_info(self):
        pane=self._active_pane or self._primary_pane
        if pane and pane.source and not pane._source_stale:
            pane.info_d.set_source(pane.source); self._refresh_pane_dialog_titles(pane); pane.info_d.show(); pane.info_d.raise_(); pane.info_d.activateWindow()
    def show_goto(self):
        pane=self._active_pane or self._primary_pane
        if pane and pane.source:
            self._refresh_pane_dialog_titles(pane); pane.goto_d.show(); pane.goto_d.raise_(); pane.goto_d.activateWindow()
    def show_library(self,checked=False):
        self.set_library_visible(bool(checked))

    def _library_dialog_closed(self):
        if self.settings.get("library_layout","floating")=="floating" and self.settings.get("library_visible",False):
            self.settings["library_visible"]=False; self._sync_library_actions(); self._save()
    def find_library_pattern(self,pattern):
        pane=self._active_pane or self._primary_pane
        if pane and pane.source: pane.last_pattern=bytes(pattern); self._launch_search_for(pane,pane.last_pattern,"forward",0)
    def find_library_all(self,pattern):
        pane=self._active_pane or self._primary_pane
        if pane and pane.source: pane.last_pattern=bytes(pattern); self._launch_analysis("find_all",{"pattern":bytes(pattern),"start":0},pane=pane)
    def show_docs(self): self.docs_d.show(); self.docs_d.raise_(); self.docs_d.activateWindow()
    def show_shortcuts(self): self.shortcuts_d.show(); self.shortcuts_d.raise_(); self.shortcuts_d.activateWindow(); self.shortcuts_d.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
    def show_about(self): self.about_d.show(); self.about_d.raise_(); self.about_d.activateWindow()
    def _all_views(self):
        return [pane.view for pane in (self._primary_pane,self._compared_pane) if pane is not None]

    def set_drop_behavior(self,mode):
        if mode not in ("active","new"): return
        self.settings["drop_behavior"]=mode
        for key,a in self.drop_behavior_actions.items(): a.blockSignals(True); a.setChecked(key==mode); a.blockSignals(False)
        self._save()
    def set_bpr(self,n):
        n=max(1,min(64,int(n)))
        for view in self._all_views(): view.set_bytes_per_row(n)
        for value,a in self.bpr_actions.items(): a.blockSignals(True); a.setChecked(value==n); a.blockSignals(False)
        self._save()
    def custom_bpr(self):
        value,ok=QInputDialog.getInt(self,"Custom Bytes per Row","Bytes per row:",self.view.bytes_per_row,1,64,1)
        if ok: self.set_bpr(value)
    def toggle_ascii(self,checked):
        for view in self._all_views(): view.set_show_ascii(checked)
        self._save()
    def toggle_offset(self,checked):
        for view in self._all_views(): view.set_show_offset(checked)
        self.offset_display_menu.setEnabled(bool(checked)); self._save()
    def toggle_column_identifiers(self,checked):
        for view in self._all_views(): view.set_show_column_identifiers(checked)
        self._save()
    def set_offset_mode(self,mode):
        for view in self._all_views(): view.set_offset_mode(mode)
        self.settings["offset_mode"]=mode
        for key,a in self.offset_mode_actions.items(): a.blockSignals(True); a.setChecked(key==mode); a.blockSignals(False)
        for pane in (self._primary_pane,self._compared_pane):
            if pane is None: continue
            for attr in ("findall_d","strings_d","runs_d","bookmarks_d"):
                d=getattr(pane,attr,None)
                if d is not None: d.set_offset_mode(mode)
            self._refresh_bookmarks(pane)
        self._update_position(); self._save()
    def cycle_colour_scheme(self,direction):
        self.set_colour_scheme(next_colour_scheme(self.settings["colour_scheme"],direction))

    def set_colour_scheme(self,scheme):
        if scheme not in COLOUR_SCHEMES:
            return
        for view in self._all_views(): view.set_colour_scheme(scheme)
        self.settings["colour_scheme"]=scheme
        for key,a in self.colour_actions.items(): a.blockSignals(True); a.setChecked(key==scheme); a.blockSignals(False)
        self._save()

    def zoom(self,d):
        size=self.view.font_size()+d
        for view in self._all_views(): view.set_font_size(size)
        self._save()
    def zoom_reset(self):
        for view in self._all_views(): view.set_font_size(11)
        self._save()
    def choose_font(self):
        dialog=QFontDialog(self.view.display_font(),None); dialog.setWindowTitle(f"Display Font — {APP_NAME}")
        try: dialog.setOption(QFontDialog.FontDialogOption.MonospacedFonts,True)
        except Exception: pass
        if dialog.exec()==QDialog.DialogCode.Accepted:
            font=dialog.selectedFont()
            for view in self._all_views(): view.set_display_font(font)
            self._save()
    def _go_to_pane(self,pane,offset,center=False):
        if pane is None or pane.source is None: return
        offset=int(offset)
        if pane.source.size<=0: return
        if offset>=pane.source.size: QMessageBox.information(self,"Offset Outside File",f"Maximum offset is 0x{pane.source.size-1:X}."); return
        if pane is self._compared_pane: self._set_compare_panel_visible(True)
        pane.view.set_cursor(offset)
        if center: pane.view.center_on_offset(offset)
        self._activate_pane(pane)

    def _status_offset(self,offset):
        view=self._active_view(); mode=view.offset_mode
        if mode=="decimal": return str(int(offset))
        if mode=="both": return f"0x{int(offset):X} ({int(offset)})"
        return f"0x{int(offset):X}"

    def show_selection_inspector(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        if not self._update_inspector(pane): return
        self._refresh_pane_dialog_titles(pane); pane.inspector_d.show(); pane.inspector_d.raise_(); pane.inspector_d.activateWindow()
    def _update_inspector_if_visible(self):
        pane=self._active_pane or self._primary_pane
        if pane is not None and hasattr(pane,"inspector_d") and pane.inspector_d.isVisible(): self._update_inspector(pane)
    def _update_inspector(self,pane=None):
        pane=pane or self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        a,b=pane.view.selection_range(); length=b-a
        try: data=pane.source.read(a,min(length,256))
        except SourceChangedError:
            self._source_read_failed(pane.source); return False
        pane.inspector_d.set_values(self._status_offset(a),selection_interpretation(data,length))
        return True

    def find_all_current(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        mode,text=pane.search_bar.state(); pattern=self._pattern_for(mode,text)
        if not pattern: self.focus_find(); return
        pane.last_pattern=bytes(pattern); self._launch_analysis("find_all",{"pattern":bytes(pattern),"start":0},pane=pane)
    def show_strings(self): self._launch_analysis("strings",{"minimum":4},pane=self._active_pane)
    def show_repeated_runs(self): self._launch_analysis("runs",{"minimum":16},pane=self._active_pane)
    def show_selection_checksums(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        a,b=pane.view.selection_range(); self._launch_analysis("checksums",{"start":a,"length":b-a},pane=pane)
    def show_entropy(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        a,b=pane.view.selection_range(); length=b-a
        if length <= 1: a=0; length=pane.source.size
        self._launch_analysis("entropy",{"start":a,"length":length},pane=pane)

    def _launch_analysis(self,kind,args,pane=None):
        pane=pane or self._active_pane or self._primary_pane
        if pane is None or pane.source is None or pane._source_stale or self._analysis_thread: return
        self._analysis_target_pane=pane; self._analysis_source=pane.source; self._analysis_context={"kind":kind,**dict(args)}; self.statusBar().showMessage(f"Analysing {pane.role}…")
        worker=AnalysisWorker(pane.source,kind,args); job=Job(self,worker,self._analysis_done,self._analysis_failed,self._analysis_clear); self._analysis_thread=job; self._analysis_worker=worker; job.start()
    def _analysis_done(self,kind,result):
        self.statusBar().clearMessage(); pane=self._analysis_target_pane or self._active_pane or self._primary_pane
        source=getattr(self,"_analysis_source",None)
        if pane is None or source is None or pane.source is not source: return
        try: source.verify_unchanged()
        except Exception as exc: self._analysis_failed(kind,str(exc)); return
        self._activate_pane(pane,refresh=False)
        if kind=="find_all":
            rows=[(int(off),"Match") for off in (result or [])]; pane.findall_d.set_offset_mode(pane.view.offset_mode); pane.findall_d.set_rows(rows,f"{len(rows):,} match{'es' if len(rows)!=1 else ''} in {pane.role} (maximum 10,000)"); self._refresh_pane_dialog_titles(pane); pane.findall_d.show(); pane.findall_d.raise_()
        elif kind=="strings":
            rows=[]
            for off,total_length,data in (result or []):
                text=data.decode("ascii","replace"); preview=text if len(text)<=120 else text[:117]+"…"
                if total_length > len(data): preview += "…"
                rows.append((int(off),f"{total_length:,} bytes  {preview}"))
            pane.strings_d.set_offset_mode(pane.view.offset_mode); pane.strings_d.set_rows(rows,f"{len(rows):,} printable ASCII string{'s' if len(rows)!=1 else ''} in {pane.role} (minimum 4 bytes; maximum 10,000)"); self._refresh_pane_dialog_titles(pane); pane.strings_d.show(); pane.strings_d.raise_()
        elif kind=="runs":
            rows=[(int(off),f"{length:,} × {value:02X}") for off,value,length in (result or [])]; pane.runs_d.set_offset_mode(pane.view.offset_mode); pane.runs_d.set_rows(rows,f"{len(rows):,} repeated-byte run{'s' if len(rows)!=1 else ''} in {pane.role} (minimum 16 bytes)"); self._refresh_pane_dialog_titles(pane); pane.runs_d.show(); pane.runs_d.raise_()
        elif kind=="checksums":
            if result is None: return
            ctx=getattr(self,"_analysis_context",{}); a=int(ctx.get("start",0)); length=int(ctx.get("length",0)); text=f"{pane.role}: {pane.source.path.name if pane.source else ''}\nRange: {self._status_offset(a)} — {self._status_offset(max(a,a+length-1))}\nLength: {length:,} bytes\n\n"+"\n".join(f"{k}: {v}" for k,v in result.items()); pane.checksum_d.set_text(text); self._refresh_pane_dialog_titles(pane); pane.checksum_d.show(); pane.checksum_d.raise_()
        elif kind=="entropy":
            if result is None: return
            ctx=getattr(self,"_analysis_context",{}); a=ctx.get("start",0); length=ctx.get("length",0); value=float(result); text=f"{pane.role}: {pane.source.path.name if pane.source else ''}\nRange start: {self._status_offset(a)}\nLength: {length:,} bytes\nEntropy: {value:.4f} bits/byte\n\n{entropy_description(value)}\n\nHigh entropy does not prove encryption; compressed data can look similar."; pane.entropy_d.set_text(text); self._refresh_pane_dialog_titles(pane); pane.entropy_d.show(); pane.entropy_d.raise_()
    def _analysis_failed(self,kind,msg):
        if msg==SOURCE_CHANGED_MESSAGE:
            self._check_external(); self.statusBar().showMessage(SOURCE_CHANGED_MESSAGE,5000); return
        self.statusBar().showMessage("Analysis failed",3000); QMessageBox.warning(self,"Analysis Failed",msg)
    def _analysis_clear(self):
        self._analysis_thread=None; self._analysis_worker=None; self._analysis_target_pane=None; self._analysis_source=None
    def _cancel_analysis(self):
        job=self._analysis_thread
        if job: job.cancel()
        self._analysis_clear()

    def add_bookmark(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None or pane.source.size==0 or pane.bookmark_fingerprint is None: return
        label,ok=QInputDialog.getText(self,"Add Bookmark",f"Label for {self._status_offset(pane.view.cursor_offset)} in {pane.role} (optional):")
        if not ok: return
        try: self.bookmark_store.add(pane.bookmark_fingerprint,pane.source.size,pane.view.cursor_offset,label)
        except (OSError,ValueError) as exc: QMessageBox.warning(self,"Bookmark Not Saved",str(exc)); return
        self._refresh_bookmarks(pane); self.statusBar().showMessage("Bookmark saved without storing the source path",3000)
    def _refresh_bookmarks(self,pane=None):
        pane=pane or self._active_pane or self._primary_pane
        if pane is None or not hasattr(pane,"bookmarks_d"): return
        if pane.source is None or pane.bookmark_fingerprint is None: pane.bookmarks_d.set_bookmarks([]); return
        try: rows=self.bookmark_store.list(pane.bookmark_fingerprint,pane.source.size)
        except (OSError,ValueError) as exc: self.statusBar().showMessage(f"Bookmarks unavailable: {exc}",5000); rows=[]
        pane.bookmarks_d.set_offset_mode(pane.view.offset_mode); pane.bookmarks_d.set_bookmarks(rows)
    def show_bookmarks(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        self._refresh_bookmarks(pane); self._refresh_pane_dialog_titles(pane); pane.bookmarks_d.show(); pane.bookmarks_d.raise_(); pane.bookmarks_d.activateWindow()
    def remove_bookmark(self,pane,offset):
        if pane and pane.source and pane.bookmark_fingerprint is not None:
            try: self.bookmark_store.remove(pane.bookmark_fingerprint,pane.source.size,int(offset))
            except (OSError,ValueError) as exc: QMessageBox.warning(self,"Bookmark Not Removed",str(exc)); return
            self._refresh_bookmarks(pane)
    def clear_bookmarks(self,pane):
        if pane and pane.bookmark_fingerprint is not None:
            try: self.bookmark_store.clear(pane.bookmark_fingerprint)
            except (OSError,ValueError) as exc: QMessageBox.warning(self,"Bookmarks Not Cleared",str(exc)); return
            self._refresh_bookmarks(pane)

    def export_selection(self):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        origin=pane.source
        start,end=pane.view.selection_range(); length=end-start
        if length <= 0: return
        target,_=QFileDialog.getSaveFileName(None,"Export Selected Bytes")
        if not target or pane not in (self._primary_pane,self._compared_pane) or pane.source is not origin: return
        progress=QProgressDialog(f"Exporting selected bytes from {pane.role}…","Cancel",0,1000,self); progress.setWindowModality(Qt.WindowModality.WindowModal); progress.setMinimumDuration(300); progress.setAutoReset(False); progress.setAutoClose(False)
        def on_progress(done,total):
            progress.setValue(1000 if total==0 else int((done/total)*1000)); QApplication.processEvents()
            if pane not in (self._primary_pane,self._compared_pane) or pane.source is not origin:
                raise InterruptedError("Source no longer bound")
        self._exporting=True
        try:
            export_range(origin,start,length,target,progress=on_progress,cancelled=progress.wasCanceled,protected_sources=_open_sources)
            progress.setValue(1000); self.statusBar().showMessage(f"Exported {length:,} bytes from {pane.role}",4000)
        except InterruptedError: self.statusBar().showMessage("Export cancelled",2500)
        except SourceChangedError: self._source_read_failed(origin)
        except Exception as exc: QMessageBox.warning(self,"Export Failed",str(exc))
        finally: self._exporting=False; progress.close()

    def compare_dialog(self):
        if not self.source: return
        path,_=QFileDialog.getOpenFileName(None,"Open Secondary File")
        if path: self._load_compared(path)

    def configure_difference_index_limit(self):
        current=int(self.settings.get("compare_index_limit",10000))
        value,ok=QInputDialog.getInt(self,"Difference Index Limit","Pre-indexed difference ranges (0 = Unlimited):",current,0,2_000_000_000,1000)
        if not ok: return
        if value==0 or value>500_000:
            desc="Unlimited indexing can consume very large amounts of memory." if value==0 else f"Indexing up to {value:,} ranges can consume substantial memory."
            answer=QMessageBox.warning(self,"Large Difference Index",desc+"\n\nExact comparison counts, highlighting and Next/Previous navigation do not require a large index. Continue at your own risk?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
            if answer!=QMessageBox.StandardButton.Yes: return
        self.settings["compare_index_limit"]=int(value); self._save()
        label="Unlimited" if value==0 else f"{value:,} ranges"
        self.statusBar().showMessage(f"Difference pre-index limit: {label}. Applies to the next Compare Now run.",5000)

    def _clear_compare_result(self):
        self._compare_result=None; self._compare_diff_provider=None
        if hasattr(self,"compare_results_d"):
            self.compare_results_d.set_rows([], "No valid comparison.")
            self.compare_summary_d.set_text("No valid comparison. Compare again after reloading changed files.")
        self.view.set_difference_provider(None); self.view.set_difference_ranges([])
        if self._compare_right is not None:
            self._compare_right.set_difference_provider(None); self._compare_right.set_difference_ranges([])

    def _clear_compared_data(self):
        self._cancel_search(); self._cancel_analysis(); self._cancel_compare(); self._clear_compare_result()
        pane=self._compared_pane
        if pane is not None:
            if pane.source: pane.source.close()
            self._syncing_pane_scroll=True
            try: pane.set_source(None)
            finally: self._syncing_pane_scroll=False
            pane.bookmark_fingerprint=None; pane.last_pattern=None; pane._source_stale=False
            pane.search_bar.set_state("text",""); self._reset_pane_dialogs(pane)
        self._active_pane=self._primary_pane; self._hidden_scroll=None
        if self._primary_pane is not None: self._primary_pane.view.setFocus()
        self._sync_role_aliases(); self._refresh_compare_geometry()
        self._set_compare_state("No Secondary file loaded."); self._update_enabled(); self._update_position()

    def _load_compared(self,path):
        if not self.source: return
        try:
            resolved=Path(path).expanduser().resolve()
            if self.source.same_file(resolved):
                QMessageBox.information(self,"Open Secondary File","Choose a different file to compare."); return
        except OSError: resolved=Path(path)
        try: secondary=ByteSource(path)
        except Exception as exc: QMessageBox.warning(self,"Cannot Open Secondary File",str(exc)); return
        if self.source.same_source(secondary):
            secondary.close(); QMessageBox.information(self,"Open Secondary File","Choose a different file to compare."); return
        try: fingerprint=source_fingerprint(secondary); secondary.verify_unchanged()
        except Exception as exc: secondary.close(); QMessageBox.warning(self,"Cannot Open Secondary File",str(exc)); return
        if not self._ensure_compare_page(): secondary.close(); return
        self._cancel_search(); self._cancel_analysis(); self._cancel_compare(); self._clear_compare_result(); pane=self._compared_pane
        old=pane.source; pane._source_stale=False; pane.set_source(secondary); pane.bookmark_fingerprint=fingerprint; pane.last_pattern=None
        if old: old.close()
        self._reset_pane_dialogs(pane); pane.info_d.set_source(secondary); self._refresh_bookmarks(pane)
        self._sync_role_aliases(); self._refresh_compare_geometry(); self._set_compare_state("Secondary file loaded — comparison not run.")
        self._update_enabled(); self.statusBar().showMessage("Secondary file loaded. Press Compare Now when ready.",4000)

    def run_comparison(self):
        if not self.source or not self._compare_source or self._compare_thread: return
        self._set_compare_panel_visible(True)
        if self.source.changed_on_disk() or self._compare_source.changed_on_disk():
            QMessageBox.warning(self,"Files Changed on Disk","Primary or Secondary has changed on disk since it was loaded. Reload/reopen the changed file before comparing so the displayed bytes and whole-file result describe the same file state.")
            self._set_compare_state("Comparison not run — reload/reopen file changed on disk.")
            return
        self._clear_compare_result()
        limit=int(self.settings.get("compare_index_limit",10000))
        worker=CompareWorker(self.source,self._compare_source,limit)
        self._compare_job_sources=(self.source,self._compare_source)
        job=Job(self,worker,self._compare_done,self._compare_failed,self._compare_clear,self._compare_progress)
        self._compare_thread=job; self._compare_worker=worker; self._set_compare_state("Comparing… 0%") ; self._update_enabled(); self.statusBar().showMessage("Comparing bytes at matching offsets…"); job.start()

    def _compare_progress(self,done,total):
        if not self._compare_thread: return
        percent=100 if int(total)<=0 else max(0,min(100,int((int(done)/int(total))*100)))
        self._set_compare_state(f"Comparing… {percent}%")

    def _compare_done(self,result):
        if getattr(self,"_compare_job_sources",None)!=(self.source,self._compare_source): return
        self.statusBar().clearMessage()
        if result is None:
            self._clear_compare_result(); self._set_compare_state("Comparison cancelled — Secondary file remains loaded."); self._update_enabled(); return
        if not self.source or not self._compare_source or self.source.changed_on_disk() or self._compare_source.changed_on_disk():
            self._clear_compare_result(); self._set_compare_state("Comparison discarded — a loaded file changed on disk."); self._update_enabled()
            QMessageBox.warning(self,"Comparison Discarded","Primary or Secondary changed on disk while the comparison was running. No result was accepted; reload/reopen the changed file and compare again.")
            return
        self._compare_result=result
        self._compare_diff_provider=VisibleDifferenceProvider(self.source,self._compare_source)
        self.view.set_difference_provider(self._compare_diff_provider)
        if self._compare_right is not None: self._compare_right.set_difference_provider(self._compare_diff_provider)
        self.view.set_difference_ranges([])
        if self._compare_right is not None: self._compare_right.set_difference_ranges([])
        self._set_compare_state(f"Comparison ready — {result.range_count:,} difference range{'s' if result.range_count!=1 else ''}.")
        self._update_enabled(); self.statusBar().showMessage(f"Comparison ready: {result.range_count:,} difference range{'s' if result.range_count!=1 else ''}",4000)

    def _compare_failed(self,msg):
        if msg==SOURCE_CHANGED_MESSAGE:
            self._check_external(); self.statusBar().showMessage(SOURCE_CHANGED_MESSAGE,5000); self._clear_compare_result(); self._set_compare_state("Comparison discarded — reload/reopen file changed on disk."); self._update_enabled(); return
        self.statusBar().showMessage("Comparison failed",3000); self._clear_compare_result(); self._set_compare_state("Comparison failed — Secondary file remains loaded."); self._update_enabled(); QMessageBox.warning(self,"Comparison Failed",msg)
    def _compare_clear(self):
        self._compare_thread=None; self._compare_worker=None; self._compare_job_sources=None
        self._set_compare_state(""); self._update_enabled()
    def _cancel_compare(self,user_cancel=False):
        job=self._compare_thread
        if not job: return
        job.cancel(); self._compare_clear(); self._clear_compare_result()
        if user_cancel:
            self._set_compare_state("Comparison cancelled — Secondary file remains loaded."); self.statusBar().showMessage("Comparison cancelled",3000)
        self._update_enabled()

    def end_comparison(self):
        self._set_compare_panel_visible(False); self._hidden_scroll=None
        self._cancel_search(); self._cancel_analysis(); self._cancel_compare(); self._clear_compare_result()
        pane=self._compared_pane
        if pane is None:
            self.a_compare_panel.blockSignals(True); self.a_compare_panel.setChecked(False); self.a_compare_panel.blockSignals(False); return
        if pane.source: pane.source.close()
        pane.set_source(None); self._shutdown_pane_dialogs(pane); pane.setParent(None); pane.deleteLater(); self._compared_pane=None; self._compare_page=None
        self._active_pane=self._primary_pane; self._sync_role_aliases()
        if self._primary_pane: self._primary_pane.view.set_logical_size_override(None)
        self.a_compare_panel.blockSignals(True); self.a_compare_panel.setChecked(False); self.a_compare_panel.blockSignals(False)
        self._refresh_compare_geometry(); self._update_enabled(); self._update_position()

    def _populate_compare_results(self):
        result=self._compare_result
        if result is None: return
        labels={"changed":"changed","only_primary":"only in primary","only_compared":"only in secondary"}
        rows=[(r.start,f"{r.length:,} bytes — {labels.get(r.state,r.state)}") for r in result.ranges]
        if result.truncated:
            suffix=f"; pre-indexed {len(rows):,} of {result.range_count:,} exact ranges — increase Compare → Difference Index Limit… at your own risk"
        else:
            suffix=""
        self.compare_results_d.set_offset_mode(self.view.offset_mode); self.compare_results_d.set_rows(rows,f"{result.range_count:,} exact difference range{'s' if result.range_count!=1 else ''}{suffix}")

    def _compare_summary_text(self):
        r=self._compare_result
        if r is None: return "No completed comparison is active."
        similarity=100.0 if r.compared_span==0 else (r.identical_bytes/r.compared_span)*100.0
        lines=[f"Primary size:  {r.primary_size:,} bytes",f"Secondary size: {r.compared_size:,} bytes","",f"Identical bytes at matching offsets: {r.identical_bytes:,}",f"Different / missing bytes:          {r.different_bytes:,}",f"Difference ranges:                  {r.range_count:,}",f"Similarity at matching offsets:     {similarity:.4f}%"]
        if r.first_difference is not None: lines += ["",f"First difference: {self._status_offset(r.first_difference)}",f"Last difference:  {self._status_offset(r.last_difference)}"]
        if r.truncated:
            limit="Unlimited" if r.index_limit==0 else f"{r.index_limit:,}"
            lines += ["",f"Pre-indexed ranges: {len(r.ranges):,} of {r.range_count:,} (configured limit: {limit}).","Counts, visible highlighting and Next/Previous navigation remain exact beyond the pre-index."]
        else:
            lines += ["",f"Pre-indexed ranges: {len(r.ranges):,} (complete)."]
        if r.identical: lines += ["","Files are byte-for-byte identical."]
        else: lines += ["","Comparison is exact-offset based. Inserted/deleted bytes are not realigned."]
        return "\n".join(lines)

    def _comparison_valid(self):
        if self._compare_result is None or not self.source or not self._compare_source: return False
        if self.source.changed_on_disk() or self._compare_source.changed_on_disk():
            self._check_external(); self._clear_compare_result(); self._update_enabled(); self.statusBar().showMessage(SOURCE_CHANGED_MESSAGE,5000); return False
        return True

    def show_compare_summary(self):
        if not self._comparison_valid(): return
        self.compare_summary_d.set_text(self._compare_summary_text()); self.compare_summary_d.show(); self.compare_summary_d.raise_()
    def show_differences(self):
        if not self._comparison_valid(): return
        self._populate_compare_results(); self.compare_results_d.show(); self.compare_results_d.raise_()
    def go_to_difference(self,offset):
        if not self._comparison_valid(): return
        offset=int(offset)
        if self.source and offset < self.source.size: self.view.set_cursor(offset); self.view.center_on_offset(offset)
        if self._compare_right is not None and self._compare_source and offset < self._compare_source.size:
            self._compare_right.set_cursor(offset); self._compare_right.center_on_offset(offset)
    def next_difference(self):
        if not self._comparison_valid(): return
        r=self._compare_result; cur=self._active_view().cursor_offset
        for item in r.ranges:
            if item.start>cur: self.go_to_difference(item.start); return
        if not r.truncated and r.ranges:
            self.go_to_difference(r.ranges[0].start); return
        try: found=find_next_difference_start(self.source,self._compare_source,cur,wrap=True)
        except SourceChangedError as exc: self._source_read_failed(exc.source); return
        if found is not None: self.go_to_difference(found)
    def previous_difference(self):
        if not self._comparison_valid(): return
        r=self._compare_result; cur=self._active_view().cursor_offset
        if not r.truncated or not r.ranges or cur<=r.ranges[-1].start:
            for item in reversed(r.ranges):
                if item.start<cur: self.go_to_difference(item.start); return
            if not r.truncated and r.ranges: self.go_to_difference(r.ranges[-1].start); return
        try: found=find_previous_difference_start(self.source,self._compare_source,cur,wrap=True)
        except SourceChangedError as exc: self._source_read_failed(exc.source); return
        if found is not None: self.go_to_difference(found)

    def _launch_search_for(self,pane,pattern,direction,start):
        if pane is None or pane.source is None or pane._source_stale or self._search_thread: return
        self._search_target_pane=pane; self._search_source=pane.source; self.statusBar().showMessage(f"Searching {pane.role}…")
        worker=SearchWorker(pane.source,bytes(pattern),int(start),direction); job=Job(self,worker,self._search_done,self._search_failed,self._search_clear); self._search_thread=job; self._search_worker=worker; job.start()
    def repeat_find(self,direction):
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None: return
        mode,text=pane.search_bar.state(); pattern=self._pattern_for(mode,text)
        if pattern: pane.last_pattern=bytes(pattern)
        if not pane.last_pattern: self.focus_find(); return
        a,b=pane.view.selection_range(); start=b if direction=="forward" else a; self._launch_search_for(pane,pane.last_pattern,direction,start)
    def _search_done(self,result,length):
        pane=self._search_target_pane; source=getattr(self,"_search_source",None)
        if pane is None or source is None or pane.source is not source: return
        try: source.verify_unchanged()
        except Exception as exc: self._search_failed(str(exc)); return
        if result is None: self.statusBar().showMessage(f"Pattern not found in {pane.role}",3000)
        else:
            pane.view.set_selection(int(result),int(length)); pane.view.center_on_offset(int(result)); self._activate_pane(pane); self.statusBar().showMessage(f"{pane.role} match at 0x{int(result):X}",3000)
    def _search_failed(self,msg):
        if msg==SOURCE_CHANGED_MESSAGE:
            self._check_external(); self.statusBar().showMessage(SOURCE_CHANGED_MESSAGE,5000); return
        self.statusBar().showMessage("Search failed",3000); QMessageBox.warning(self,"Search Failed",msg)
    def _search_clear(self):
        self._search_thread=None; self._search_worker=None; self._search_target_pane=None; self._search_source=None
    def _cancel_search(self):
        job=self._search_thread
        if job: job.cancel()
        self._search_clear()

    def _update_position(self,*_):
        if self._closing: return
        pane=self._active_pane or self._primary_pane
        if pane is None or pane.source is None:
            self.sig_label.setText("No file"); self.size_label.clear(); self.pos_label.setText("Offset —"); return
        a,b=pane.view.selection_range(); count=max(0,b-a)
        try:
            pane.source.verify_unchanged()
            if not pane._signature_cached:
                pane._signature=identify_source(pane.source)
                pane.source.verify_unchanged()
                pane._signature_cached=True
        except SourceChangedError:
            self._source_read_failed(pane.source)
            self.sig_label.setText(f"{pane.role} changed on disk — Reload required")
            self.size_label.clear(); self.pos_label.setText("Offset —")
            return
        sig=pane._signature; self.sig_label.setText(f"{pane.role} — Likely: {sig.name}" if sig else f"{pane.role} — Likely type: unknown")
        self.size_label.setText(human_size(pane.source.size)); self.pos_label.setText(f"{pane.role} | Offset {self._status_offset(pane.view.cursor_offset)} | Selected {count:,} byte{'s' if count!=1 else ''}"); self._update_inspector_if_visible()
    def _source_read_failed(self, source):
        if self._closing or source is None: return
        pane=next((p for p in (self._primary_pane,self._compared_pane)
                   if p is not None and p.source is source),None)
        if pane is None or pane._source_stale: return
        source.mark_invalid()
        pane._source_stale=True
        pane._signature_cached=False; pane._signature=None
        pane.bookmark_fingerprint=None; pane.last_pattern=None
        pane.view.invalidate_source_data()
        self._reset_pane_dialogs(pane)
        self._cancel_search(); self._cancel_analysis(); self._cancel_compare()
        self._clear_compare_result(); self._update_enabled()
        self.sig_label.setText(f"{pane.role} changed on disk — Reload required")
        self.statusBar().showMessage(SOURCE_CHANGED_MESSAGE,5000)
        self._external_warned=True

    def _check_external(self):
        changed=[]
        for pane in (self._primary_pane,self._compared_pane):
            if pane is not None and pane.source is not None and (pane._source_stale or pane.source.changed_on_disk()):
                changed.append(pane.role)
                self._source_read_failed(pane.source)
        if changed:
            self.sig_label.setText(f"{' / '.join(changed)} changed on disk — Reload required")
        elif self._external_warned:
            self._external_warned=False; self._update_position()

    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls() and len(event.mimeData().urls())==1 and event.mimeData().urls()[0].isLocalFile(): event.acceptProposedAction()
    def dropEvent(self,event):
        path=event.mimeData().urls()[0].toLocalFile(); mods=event.modifiers(); mode=self.settings.get("drop_behavior","active")
        if mods & Qt.KeyboardModifier.ControlModifier:
            if self.source: self._load_compared(path)
            else:
                self.open_path(path,self._primary_pane)
                if self.source: self._ensure_compare_page(); self.statusBar().showMessage("Opened dropped file as Primary; Ctrl+Drop another file to load Secondary",4500)
        else:
            if mods & Qt.KeyboardModifier.ShiftModifier: mode="new" if mode=="active" else "active"
            if mode=="new": self._open_new_window(path)
            else: self.open_path(path,self._primary_pane)
        event.acceptProposedAction()
    def closeEvent(self,event):
        if self._exporting:
            event.ignore(); return
        if not self._closing:
            self._closing=True; self._shell_theme_timer.stop(); self.timer.stop(); self._cancel_search(); self._cancel_analysis(); self._cancel_compare(); self._clear_compare_result()
            for pane in (self._primary_pane,self._compared_pane):
                self._shutdown_pane_dialogs(pane)
        if has_jobs(self):
            event.ignore(); self.setEnabled(False); self.statusBar().showMessage("Waiting for cancelled file operations to finish…")
            if not self._close_poll.isActive(): self._close_poll.start(100)
            return
        self._close_poll.stop(); self._save()
        seen=set()
        for pane in (self._primary_pane,self._compared_pane):
            if pane is not None:
                self._shutdown_pane_dialogs(pane)
            if pane is not None and pane.source is not None and id(pane.source) not in seen:
                seen.add(id(pane.source)); pane.source.close(); pane.set_source(None)
        self.source=None; self._compare_source=None
        try: WINDOWS.remove(self)
        except ValueError: pass
        if not WINDOWS:
            uninstall_dialog_theme_filter()
        # Only an accepted close (after completion-owned jobs have drained)
        # retires the window and its QObject children. Do not leave closed
        # top-level wrappers for QApplication's destructor to clean up.
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        super().closeEvent(event)


def main(argv=None):
    args=list(argv or []); app=QApplication([sys.argv[0],*args]); app.setApplicationName(APP_NAME); app.setApplicationDisplayName(APP_NAME); app.setApplicationVersion(APP_VERSION); app.setOrganizationName(ORGANISATION); app.setOrganizationDomain(ORGANISATION_DOMAIN); app.setDesktopFileName(APPSTREAM_ID)
    if ICON_PATH.exists(): app.setWindowIcon(QIcon(str(ICON_PATH)))
    # QApplication strips its recognised flags and their values. Respect -- for filenames.
    paths=[]; positional_only=False
    for arg in app.arguments()[1:]:
        if not positional_only and arg=="--":
            positional_only=True; continue
        if positional_only or not arg.startswith("-"): paths.append(arg)
    try:
        for path in paths or [None]:
            w=BeespectorWindow(path); w._update_enabled(); w.show()
        # WINDOWS owns the live windows; do not keep an extra local reference
        # to the last-created window until QApplication's destructor runs.
        del w
        return app.exec()
    finally:
        uninstall_dialog_theme_filter()
        # Qt posts deletion on accepted window close and filter retirement.
        # Flush only DeferredDelete events while QApplication is still alive.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
