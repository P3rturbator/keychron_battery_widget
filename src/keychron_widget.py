import hid
import sys
import os
from PyQt6.QtCore import QTimer, Qt, QUrl
from PyQt6.QtWidgets import (QApplication, QSystemTrayIcon, QMenu, QMainWindow)
from PyQt6.QtGui import QAction, QIcon, QPainter, QPixmap, QFont, QColor
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile

path_to_main = os.path.dirname(os.path.realpath(__file__))

def get_path_to_remote_interface():
    devices = hid.enumerate(vid=0x3434, pid=0xd028)
    for device in devices:
        if device.get('interface_number') == 4:
            return device.get('path')
    return None

class ConfigWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Keychron Launcher (Offline)")
        self.resize(1280, 800)

        self.browser = QWebEngineView()

        # Configure for WebHID and other features
        profile = QWebEngineProfile.defaultProfile()
        # Handle permission requests (like WebHID)
        self.browser.page().permissionRequested.connect(self.handle_permission)

        launcher_path = os.path.abspath(os.path.join(path_to_main, "launcher", "index.html"))
        if os.path.exists(launcher_path):
            self.browser.setUrl(QUrl.fromLocalFile(launcher_path))
        else:
            # Fallback to online version if local not found
            self.browser.setUrl(QUrl("https://launcher.keychron.com/"))

        self.setCentralWidget(self.browser)

    def handle_permission(self, request):
        # Grant requested permissions (WebHID is often needed for Keychron Launcher)
        request.grant()

class BatteryTrayIcon(QSystemTrayIcon):
    def __init__(self, appin):
        super().__init__(appin)
        self.appin = appin
        self.battery_level = None
        self.config_window = ConfigWindow()

        self.set_icons_scheme(appin.styleHints().colorScheme())

        self.menu = QMenu()

        self.toggle_action = QAction("Show Launcher")
        self.toggle_action.triggered.connect(self.toggle_config_window)
        self.menu.addAction(self.toggle_action)

        self.menu.addSeparator()

        self.quit_action = QAction("Quit")
        self.quit_action.triggered.connect(appin.quit)
        self.menu.addAction(self.quit_action)

        self.setContextMenu(self.menu)
        self.activated.connect(self.on_tray_activated)
            
        self.update_status()
        self.setVisible(True)

        self.timer = QTimer()
        self.timer.setInterval(300000) # Update every 5 minutes
        self.timer.timeout.connect(self.update_status)
        self.timer.start()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_config_window()

    def toggle_config_window(self):
        if self.config_window.isVisible():
            self.config_window.hide()
            self.toggle_action.setText("Show Launcher")
        else:
            self.config_window.show()
            self.config_window.raise_()
            self.config_window.activateWindow()
            self.toggle_action.setText("Hide Launcher")

    def set_icons_scheme(self, scheme_color: Qt.ColorScheme):
        if scheme_color == Qt.ColorScheme.Light:
            self.base_icon = QIcon(os.path.join(path_to_main, 'battery5.png'))
            self.icon_wired = QIcon(os.path.join(path_to_main, 'usbicon.png'))
            self.charging_icon = QIcon(os.path.join(path_to_main, 'charging_bolt.png'))
            self.text_color = Qt.GlobalColor.black
        else:
            self.base_icon = QIcon(os.path.join(path_to_main, 'battery5White.png'))
            self.icon_wired = QIcon(os.path.join(path_to_main, 'usbiconWhite.png'))
            self.charging_icon = QIcon(os.path.join(path_to_main, 'charging_boltWhite.png'))
            self.text_color = Qt.GlobalColor.white
            
        self.update_status()

    def create_percentage_icon(self, level):
        # Create a pixmap and draw the percentage
        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Color based on level
        if level <= 20:
            color = QColor(Qt.GlobalColor.red)
        elif level <= 40:
            color = QColor(255, 165, 0) # Orange
        else:
            color = self.text_color

        painter.setPen(color)

        # Draw text - adjust font size to fit the tray
        font = QFont("Arial", 32, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, str(level))

        painter.end()
        return QIcon(pixmap)

    def set_battery_icon(self):
        if self.battery_level is not None:
            self.setIcon(self.create_percentage_icon(self.battery_level))
        else:
            self.setIcon(self.base_icon)

    def get_keychron_battery_status(self):
        try:
            path = get_path_to_remote_interface()
            if not path:
                raise hid.HIDException("Device not found")

            with hid.Device(vid=0x3434, pid=0xd028, path=path) as device:
                device.write(bytes.fromhex('b306' + '00' * 62))
                report = device.read(128, 1000)

                hex_data = report.hex()
                data_array = [hex_data[x:x+2] for x in range(0, len(hex_data), 2)]

                self.battery_level = int(data_array[20], 16)
                if self.battery_level > 100:
                    self.setToolTip('Battery is currently charging')
                    self.setIcon(self.charging_icon)
                else:
                    self.setToolTip(f'Battery level: {self.battery_level}%')
                    self.set_battery_icon()
        except Exception:
            if len(hid.enumerate(vid=0x3434, pid=0xd048)) > 0:
                self.setToolTip('Wired Connection')
                self.setIcon(self.icon_wired)
            else:
                self.setToolTip('Device couldn\'t be detected')
                self.setIcon(self.base_icon)
            self.battery_level = None

    def update_status(self):
        try:
            self.get_keychron_battery_status()    
        except Exception as e:
            print(f'unable to load data: {e}')

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    tray = BatteryTrayIcon(app)

    app.styleHints().colorSchemeChanged.connect(tray.set_icons_scheme)

    sys.exit(app.exec())
