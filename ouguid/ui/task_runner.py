"""Run blocking service calls in a thread and deliver results on the Tk thread."""
import threading


class TaskRunner:
    def __init__(self, root, on_busy_change=None):
        self.root = root
        self.on_busy_change = on_busy_change or (lambda busy: None)
        self._busy = 0

    @property
    def busy(self):
        return self._busy > 0

    def _set_busy(self, delta):
        before = self.busy
        self._busy = max(0, self._busy + delta)
        if self.busy != before:
            self.on_busy_change(self.busy)

    def run(self, fn, callback, *args):
        """fn(*args) must return (ok, data). callback(ok, data) runs on the Tk thread."""
        self._set_busy(1)

        def worker():
            try:
                res = fn(*args)
            except Exception as ex:
                res = (False, str(ex))
            self.root.after(0, lambda: self._finish(callback, res))

        threading.Thread(target=worker, daemon=True).start()

    def _finish(self, callback, res):
        self._set_busy(-1)
        callback(*res)
