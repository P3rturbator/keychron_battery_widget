import hid
import sys
import os
from PyQt6.QtCore import QTimer, Qt, QUrl
from PyQt6.QtWidgets import (QApplication, QSystemTrayIcon, QMenu, QMainWindow)
from PyQt6.QtGui import QAction, QIcon, QPainter, QPixmap, QFont, QColor
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings

# Handle PyInstaller path for bundled assets
if getattr(sys, 'frozen', False):
    path_to_main = sys._MEIPASS
else:
    path_to_main = os.path.dirname(os.path.realpath(__file__))

KEYCHRON_VID = 0x3434
# Known PIDs for mice (wireless/dongle mode usually)
SUPPORTED_PIDS = [0xd028, 0xd049, 0xd046]
# Known PIDs for mice (wired mode)
WIRED_PIDS = [0xd048]

def get_keychron_remote_interface():
    try:
        # We use vendor_id/product_id for compatibility with hidapi
        devices = hid.enumerate(vendor_id=KEYCHRON_VID)
        for device in devices:
            # Keychron mice typically use interface 4 for remote commands/battery
            if device.get('interface_number') == 4:
                return device
    except Exception as e:
        print(f"Error during hid.enumerate: {e}")
    return None

class ConfigWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Keychron Launcher (Offline)")
        self.resize(1280, 800)

        self.browser = QWebEngineView()

        # Configure settings for local file access and translations
        settings = self.browser.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)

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

        # Ensure icons are loaded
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

        if self.icon().isNull():
            self.setIcon(self.base_icon)
            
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
        device = None
        try:
            device_info = get_keychron_remote_interface()
            if not device_info:
                raise Exception("Device remote interface not found")

            path = device_info.get('path')

            device = hid.device()
            device.open_path(path)

            # Battery report request for Keychron mice
            device.write(bytes.fromhex('b306' + '00' * 62))
            report = device.read(128, 1000)

            if not report:
                raise Exception("No report received from device")

            # report is usually a list of integers with hidapi
            # Index 20 is the battery level
            if len(report) > 20:
                self.battery_level = report[20]
                if self.battery_level > 100:
                    self.setToolTip('Battery is currently charging')
                    self.setIcon(self.charging_icon)
                else:
                    self.setToolTip(f'Battery level: {self.battery_level}%')
                    self.set_battery_icon()
            else:
                raise Exception("Report too short")

        except Exception as e:
            # Fallback for wired connection or undetected device
            all_devices = []
            try:
                all_devices = hid.enumerate(vendor_id=KEYCHRON_VID)
            except:
                pass

            is_wired = any(d.get('product_id') in WIRED_PIDS for d in all_devices)

            if is_wired:
                self.setToolTip('Wired Connection')
                self.setIcon(self.icon_wired)
            else:
                self.setToolTip(f'Device couldn\'t be detected')
                self.setIcon(self.base_icon)
            self.battery_level = None
        finally:
            if device:
                device.close()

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
