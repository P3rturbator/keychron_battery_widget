import os
import sys
import subprocess
import platform

def run_command(command):
    print(f"Running: {command}")
    subprocess.check_call(command, shell=True)

def main():
    # 1. Install dependencies
    print("Installing dependencies from requirements.txt...")
    run_command(f"{sys.executable} -m pip install -r requirements.txt")

    print("Installing pyinstaller...")
    run_command(f"{sys.executable} -m pip install pyinstaller")

    # 2. Build the app
    print("Building the application with PyInstaller...")

    # Path separator for --add-data differs between Windows and Linux/Mac
    separator = ";" if platform.system() == "Windows" else ":"

    # Define data files to bundle
    png_data = f"src/*.png{separator}."
    launcher_data = f"src/launcher{separator}launcher"

    # Use sys.executable -m PyInstaller to ensure we use the correct environment
    # Add --hidden-import hid and --collect-all hidapi for robust bundling
    pyinstaller_cmd = [
        f"\"{sys.executable}\"",
        "-m",
        "PyInstaller",
        "--noconsole",
        "--onefile",
        "--hidden-import hid",
        "--collect-all hidapi",
        f"--add-data \"{png_data}\"",
        f"--add-data \"{launcher_data}\"",
        "src/keychron_widget.py"
    ]

    try:
        run_command(" ".join(pyinstaller_cmd))
        print("\nBuild completed successfully!")
        print(f"The executable can be found in the '{os.path.join(os.getcwd(), 'dist')}' folder.")
    except subprocess.CalledProcessError as e:
        print(f"\nBuild failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
