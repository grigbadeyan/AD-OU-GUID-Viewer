"""OU GUID Viewer — entry point."""
import sys

from ouguid.ui.main_window import MainWindow


def main():
    if sys.platform == "win32":
        try:  # own taskbar group + icon when run with python.exe
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OUGuidViewer.App")
        except Exception:
            pass
    MainWindow().mainloop()


if __name__ == "__main__":
    main()
