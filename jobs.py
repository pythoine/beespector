"""GUI-thread result gates and completion-owned QThreads.

Cancellation revokes the job's delivery token immediately. A retired job remains
owned here until QThread.finished, even if its pane/dialog has been deleted.
"""
from threading import Event
from PyQt6.QtCore import QObject, QThread, Qt, QTimer, pyqtSlot

_JOBS = set()


def has_jobs(owner):
    return any(job.owner is owner for job in _JOBS)


class Job(QObject):
    def __init__(self, owner, worker, done, failed, clear, progress=None):
        super().__init__()
        self.owner = owner
        self.worker = worker
        self.cancelled = Event()
        worker.cancelled = self.cancelled.is_set
        self.thread = QThread()
        self._finish_poll = QTimer(self)
        self._finish_poll.setSingleShot(True)
        self._finish_poll.timeout.connect(self.finished)
        self._done = done
        self._failed = failed
        self._clear = clear
        self._progress = progress
        self.active = True
        worker.moveToThread(self.thread)
        self.thread.started.connect(worker.run)
        worker.done.connect(self.deliver, Qt.ConnectionType.QueuedConnection)
        worker.failed.connect(self.fail, Qt.ConnectionType.QueuedConnection)
        worker.done.connect(self.thread.quit)
        worker.failed.connect(self.thread.quit)
        if progress is not None:
            worker.progress.connect(self.report, Qt.ConnectionType.QueuedConnection)
        self.thread.finished.connect(worker.deleteLater)
        self.thread.finished.connect(self.finished, Qt.ConnectionType.QueuedConnection)
        _JOBS.add(self)

    def start(self):
        self.thread.start()

    def deliver(self, *args):
        if self.active and not self.thread.isInterruptionRequested():
            self._done(*args)

    def fail(self, *args):
        if self.active and not self.thread.isInterruptionRequested():
            self._failed(*args)

    def report(self, *args):
        if self.active and not self.thread.isInterruptionRequested():
            self._progress(*args)

    def cancel(self):
        self.active = False
        self.cancelled.set()
        self._done = self._failed = self._clear = self._progress = None
        self.thread.requestInterruption()
        # Worker completion quits the event loop. Do not prematurely quit a
        # thread that has not yet entered its started slot.

    @pyqtSlot()
    def finished(self):
        if not self.thread.wait(0):
            self._finish_poll.start(10)
            return
        try:
            if self.active and self._clear is not None:
                self._clear()
        finally:
            self.active = False
            self._done = self._failed = self._clear = self._progress = None
            _JOBS.discard(self)
            self.thread.deleteLater()
            self.deleteLater()
