from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt, QSize, QPoint, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QTabBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class SwipeTabBar(QTabBar):
    """Compact tab strip with wheel and touch-swipe navigation.

    Wheel events are handled *only* by this tab strip. Command buttons live in
    separate widgets below it, so scrolling over a command can never change
    tabs accidentally.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setExpanding(False)
        self.setMovable(False)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.TextElideMode.ElideNone)
        self.setDrawBase(True)
        self._base_line_colour = None
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        self._touch_start: tuple[float,float] | None = None
        self._touch_last: tuple[float,float] | None = None
        self._touch_swiped = False
        self._pixel_wheel_accum = 0.0

    def set_base_line_colour(self, colour):
        # Modern theme uses the donor border colour; Retro retains native base painting.
        self._base_line_colour = QColor(colour) if colour else None
        self.setDrawBase(self._base_line_colour is None)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._base_line_colour is None:
            return
        painter = QPainter(self)
        painter.setPen(self._base_line_colour)
        y = self.height() - 1
        current = self.tabRect(self.currentIndex()) if self.currentIndex() >= 0 else None
        if current is None or not current.isValid():
            painter.drawLine(0, y, self.width()-1, y)
        else:
            if current.left() > 0:
                painter.drawLine(0, y, current.left()-1, y)
            if current.right() < self.width()-1:
                painter.drawLine(current.right()+1, y, self.width()-1, y)
        painter.end()

    def _cycle(self, step: int) -> bool:
        if self.count() < 2:
            return False
        self.setCurrentIndex((self.currentIndex() + int(step)) % self.count())
        return True

    def wheelEvent(self, event):
        # Wheel/trackpad motion over the tab labels always changes the active
        # tab.  This is intentionally independent of visual overflow: File /
        # Edit / Inspect commonly all fit, but the labels are still a direct
        # navigation surface.  Events over command buttons never arrive here.
        angle = event.angleDelta()
        delta = angle.y() or angle.x()
        if delta:
            if self._cycle(-1 if delta > 0 else 1):
                event.accept()
                return
        pixel = event.pixelDelta()
        pd = pixel.y() or pixel.x()
        if pd:
            self._pixel_wheel_accum += float(pd)
            if abs(self._pixel_wheel_accum) >= 24.0:
                step = -1 if self._pixel_wheel_accum > 0 else 1
                self._pixel_wheel_accum = 0.0
                if self._cycle(step):
                    event.accept()
                    return
        event.ignore()

    def event(self, event):
        et = event.type()
        if et == QEvent.Type.TouchBegin:
            points = event.points()
            if points:
                pos=points[0].position(); self._touch_start=(float(pos.x()),float(pos.y())); self._touch_last=self._touch_start; self._touch_swiped=False
                event.accept(); return True
        elif et == QEvent.Type.TouchUpdate and self._touch_start is not None:
            points=event.points()
            if points:
                pos=points[0].position(); self._touch_last=(float(pos.x()),float(pos.y())); dx=float(pos.x())-self._touch_start[0]
                if abs(dx) >= 42.0:
                    if self._cycle(-1 if dx > 0 else 1):
                        self._touch_start=(float(pos.x()),float(pos.y())); self._touch_swiped=True
                    event.accept(); return True
                # Keep the gesture ourselves so Qt does not synthesize an
                # imprecise mouse click while a finger is still moving.
                event.accept(); return True
        elif et == QEvent.Type.TouchEnd and self._touch_start is not None:
            points=event.points()
            if points:
                p=points[0].position(); end=(float(p.x()),float(p.y()))
            else:
                end=self._touch_last
            start=self._touch_start; swiped=self._touch_swiped; self._touch_start=None; self._touch_last=None; self._touch_swiped=False
            if end is not None and not swiped:
                dx=end[0]-start[0]; dy=end[1]-start[1]
                if abs(dx) < 18.0 and abs(dy) < 18.0:
                    index=self.tabAt(QPoint(int(end[0]),int(end[1])))
                    if index >= 0:
                        self.setCurrentIndex(index); self.tabBarClicked.emit(index)
                        event.accept(); return True
            event.accept(); return True
        elif et == QEvent.Type.TouchCancel:
            self._touch_start=None; self._touch_last=None; self._touch_swiped=False
            event.accept(); return True
        return super().event(event)



class CommandPage(QScrollArea):
    """Fixed command rows with non-overlay horizontal overflow scrolling."""

    def __init__(self, rows, parent=None, max_rows=2, button_pressed=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setWidgetResizable(False)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        body = QWidget(self)
        grid = QGridLayout(body)
        grid.setContentsMargins(8, 6, 8, 6)
        grid.setHorizontalSpacing(5)
        grid.setVerticalSpacing(4)
        grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        max_rows=max(1,min(2,int(max_rows)))
        for row_index, entries in enumerate(rows[:max_rows]):
            col = 0
            for entry in entries:
                if entry is None:
                    sep = QFrame(body)
                    sep.setObjectName("ToolbarSeparator")
                    sep.setFrameShape(QFrame.Shape.VLine)
                    sep.setFrameShadow(QFrame.Shadow.Sunken)
                    sep.setFixedHeight(44)
                    grid.addWidget(sep, row_index, col, Qt.AlignmentFlag.AlignVCenter)
                    col += 1
                    continue
                if isinstance(entry, tuple):
                    action, label = entry
                else:
                    action, label = entry, None
                button = QToolButton(body)
                button.setDefaultAction(action)
                if label:
                    button.setText(label)
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
                button.setAutoRaise(False)
                button.setProperty("beeGeometry","actionButton")
                button.ensurePolished()
                button.setFixedSize(52, 52)
                button.setIconSize(QSize(32, 32))
                shortcut = str(action.property("shortcutDisplay") or (action.shortcut().toString() if hasattr(action, "shortcut") else ""))
                button.setToolTip(f"{action.text()} ({shortcut})" if shortcut else action.text())
                button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                if button_pressed is not None:
                    button.pressed.connect(button_pressed)
                grid.addWidget(button, row_index, col)
                col += 1

        self.setWidget(body)
        self._body = body
        self._max_rows=max_rows
        self.refresh_geometry()

    def refresh_geometry(self):
        for button in self._body.findChildren(QToolButton):
            button.ensurePolished(); button.setFixedSize(52, 52); button.setIconSize(QSize(32, 32))
        grid=self._body.layout(); grid.invalidate(); grid.activate()
        self._body.setFixedSize(grid.sizeHint())
        self._update_overflow_height()

    def _update_overflow_height(self, reserve=None):
        extent = max(self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent), self.horizontalScrollBar().sizeHint().height())
        if reserve is None: reserve = self._body.width() > self.width()
        height = self._body.height() + (extent if reserve else 0)
        if self.height()!=height or self.minimumHeight()!=height: self.setFixedHeight(height)

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.StyleChange and hasattr(self,"_body"):
            self._update_overflow_height()


class CommandBar(QWidget):
    collapsedChanged = pyqtSignal(bool)
    tabChanged = pyqtSignal(int)

    def __init__(self, tabs, collapsed=False, parent=None, max_rows=2, allow_collapse=True, button_pressed=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.tabs = SwipeTabBar(self)
        self.stack = QStackedWidget(self)
        lay.addWidget(self.tabs, 0)
        lay.addWidget(self.stack, 0)

        self._allow_collapse=bool(allow_collapse)
        for name, rows in tabs:
            self.tabs.addTab(name)
            self.stack.addWidget(CommandPage(rows, self.stack, max_rows=max_rows, button_pressed=button_pressed))

        self.tabs.currentChanged.connect(self._current_changed)
        self.tabs.tabBarClicked.connect(self._tab_clicked)
        self.tabs.tabBarDoubleClicked.connect(self._tab_double_clicked)
        self._collapsed = False
        self.set_collapsed(bool(collapsed), emit=False)

    def refresh_geometry(self):
        for i in range(self.stack.count()): self.stack.widget(i).refresh_geometry()
        self._sync_overflow_heights()

    def _sync_overflow_heights(self):
        pages=[self.stack.widget(i) for i in range(self.stack.count())]
        reserve=any(p._body.width()>self.stack.width() for p in pages)
        for page in pages: page._update_overflow_height(reserve)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self._sync_overflow_heights()

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.StyleChange and hasattr(self,"stack"):
            self._sync_overflow_heights()

    @property
    def collapsed(self) -> bool:
        return self._collapsed

    def _current_changed(self, index):
        if index >= 0:
            self.stack.setCurrentIndex(index)
            self._sync_overflow_heights()
            self.tabChanged.emit(index)

    def _tab_clicked(self, index):
        if self._allow_collapse and index >= 0 and self._collapsed:
            self.set_collapsed(False)

    def _tab_double_clicked(self, index):
        if self._allow_collapse and index >= 0 and index == self.tabs.currentIndex():
            self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool, emit=True):
        collapsed = bool(collapsed) if self._allow_collapse else False
        if self._collapsed == collapsed and self.stack.isVisible() == (not collapsed):
            return
        self._collapsed = collapsed
        self.stack.setVisible(not collapsed)
        self.updateGeometry()
        if emit:
            self.collapsedChanged.emit(collapsed)

    def next_tab(self):
        if self.tabs.count() > 1:
            self.tabs.setCurrentIndex((self.tabs.currentIndex() + 1) % self.tabs.count())

    def previous_tab(self):
        if self.tabs.count() > 1:
            self.tabs.setCurrentIndex((self.tabs.currentIndex() - 1) % self.tabs.count())
