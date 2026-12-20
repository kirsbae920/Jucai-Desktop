from PySide6.QtCore import QRect, QSettings, QTimer, Qt
from PySide6.QtGui import QGuiApplication

def fit(rect, area):
    """Keep the title bar reachable after a DPI or monitor change."""
    box = area.adjusted(10, 38, -10, -12)
    width = min(max(1050, rect.width()), box.width())
    height = min(max(700, rect.height()), box.height())
    return QRect(max(box.x(), min(rect.x(), box.right()-width+1)),
                 max(box.y(), min(rect.y(), box.bottom()-height+1)), width, height)

class WindowState:
    def __init__(self, window):
        self.win = window
        self.cfg = QSettings()
        self.cfg.beginGroup("DesktopWindow")
        rect = self.cfg.value("normal", QRect(), type=QRect)
        monitors = QGuiApplication.screens()
        screen = max(monitors, key=lambda s: self.overlap(rect, s.availableGeometry()))
        if not rect.isValid() or not rect.intersects(screen.availableGeometry()):
            screen = QGuiApplication.primaryScreen()
            rect = QRect(0, 0, 1440, 900)
            rect.moveCenter(screen.availableGeometry().center())
        window.setScreen(screen)
        self.set_limits(screen)
        self.normal = fit(rect,screen.availableGeometry())
        window.setGeometry(self.normal)
        self.maximized = self.cfg.value("maximized", False, type=bool)
        self.timer = QTimer(window)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.remember)
        for sig in (window.xChanged,window.yChanged,window.widthChanged,window.heightChanged):
            sig.connect(lambda *_: self.timer.start(220))
        window.windowStateChanged.connect(self.state_changed)
        window.screenChanged.connect(self.set_limits)
        QGuiApplication.instance().aboutToQuit.connect(self.save)
        if self.maximized:
            window.showMaximized()
        else:
            window.show()

    @staticmethod
    def overlap(rect, area):
        part = rect.intersected(area)
        return part.width()*part.height()

    def set_limits(self,screen):
        if screen:
            area=screen.availableGeometry()
            self.win.setMinimumWidth(min(1050,area.width()-20))
            self.win.setMinimumHeight(min(700,area.height()-50))

    def state_changed(self, state):
        self.timer.stop()
        if state==Qt.WindowMaximized:
            self.maximized=True
        elif state==Qt.WindowNoState:
            self.maximized=False
            self.timer.start(220)

    def remember(self):
        if self.win.windowState()==Qt.WindowNoState and self.win.isVisible():
            self.normal=self.win.geometry()

    def save(self):
        self.remember()
        self.cfg.setValue("normal",self.normal)
        self.cfg.setValue("maximized",self.maximized)
        self.cfg.sync()
