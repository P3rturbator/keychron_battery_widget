# Keychron Battery Widget & Offline Launcher

This application provides a system tray widget to display the battery percentage of Keychron M-series mice (currently Keychron M5) and includes an offline version of the Keychron Launcher web UI.

### Features
- **Battery Percentage in System Tray:** Displays the actual battery percentage directly on the tray icon.
- **Offline Keychron Launcher:** A built-in desktop window hosting the Keychron Launcher for mouse configuration, which can work offline using bundled assets.
- **Easy Access:** Right-click the tray icon to show/hide the launcher or simply click the tray icon.

### Currently supported devices:
- Keychron M5 (Wireless 2.4GHz mode)

### Requirements
- Python 3.9+
- Dependencies listed in `requirements.txt`

### Installation
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the application:
   ```bash
   python src/keychron_widget.py
   ```

### Building the Executable (Automated)
You can use the provided `build.py` script to automatically install dependencies and build the standalone executable:
```bash
python build.py
```
The resulting executable will be located in the `dist` folder.

### Manual Compilation (EXE)
To manually compile the application into a standalone Windows executable:
1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```
2. Run the following command:
   ```bash
   pyinstaller --noconsole --onefile --add-data "src/*.png;." --add-data "src/launcher;launcher" src/keychron_widget.py
   ```
   Note: On Windows, use `;` as a separator in `--add-data`. On Linux, use `:`.

---------------------
if you'd like for your keychron mouse/keyboard to be supported then open an issue following below instruction

1. run lsusb find your device and copy it's ID, also note bus number and device number
1. install wireshark
1. run modprobe usbmon and then run wireshark in elevated privilages via sudo
1. start monitoring usb0 in wireshark, to acctually see what's going on use filter usb.dst ~ "<bus number>.<device number>" or usb.src ~ "<bus number>.<device number>" replace numbers with outputs from lsusb
1. open keychron app, find an event in wireshark which has report in the event name, screenshot it and copy its byte representation
1. open keychron app once more with different battery level.
1. run modprobe -r usbmon to disable usb monitoring
