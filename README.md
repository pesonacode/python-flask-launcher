<div align="center">
  <img src="assets/app_icon.png" alt="PYTHON FLASK LAUNCHER Logo" width="96" height="96" />
  <h1>PYTHON FLASK LAUNCHER</h1>
  <p>
    <strong>A CPU-optimized, single-instance headless Windows desktop launcher grid for Python Flask web applications.</strong>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PyQt6" />
    <img src="https://img.shields.io/badge/License-MIT-8B5CF6?style=for-the-badge" alt="License" />
  </p>
</div>
<img width="1083" height="872" alt="Screenshot_851" src="https://github.com/user-attachments/assets/6a9cd2cc-a109-4a04-a8d8-fc90f6b7027f" />

---

## 🚀 Overview

**PYTHON FLASK LAUNCHER** replaces cluttered Command Prompt (`CMD`) windows and repetitive folder navigation with a sleek **5 × 2 Visual Launcher Grid** (up to **10 Flask web projects**). Built with a **Dark Purple–Mint Capsule UI**, it runs your Flask servers silently in the background, monitors live output on demand, and stays neatly tucked into your Windows System Tray.

---

## ✨ Key Features

- **5 × 2 Launcher Icon Grid (Up to 10 Projects):** Organize up to 10 Flask web apps across 2 clean rows of 5 visual launcher tiles.
- **Custom & Built-in Launcher Icons:**
  - Choose from **5 crisp built-in vector templates** (*Python Core*, *Flask Web*, *REST API*, *Data & DB*, and *Admin Portal*).
  - Or upload any **custom external icon** (`.png`, `.ico`, `.jpg`, `.webp`, `.bmp`) — automatically cropped and stored safely in `%APPDATA%\PythonFlaskLauncher\custom_icons`.
- **Zero CMD Windows (Headless Execution):** Starts Flask servers silently (`CREATE_NO_WINDOW`) and terminates the entire child process tree cleanly (`taskkill /F /T`) when stopped.
- **Auto Virtual Environment (`venv`) Detection:** Automatically detects local `venv`, `.venv`, or `env` interpreters inside each project folder, falling back seamlessly to your global Windows Python installation.
- **One-Click Globe Browser Launch:** Automatically detects local server URLs (e.g., `http://127.0.0.1:5000`) and reveals a **Globe Icon Button** to open your web app immediately in your default browser.
- **CPU-Optimized Architecture:**
  - Zero polling loops (`0%` idle CPU overhead) using OS-level blocking pipe threads.
  - Live console streaming is only active while the **Logs** modal is open.
- **Single-Instance Protection:** Prevents duplicate `.exe` instances — launching the app again automatically restores the active window from the System Tray.
- **Minimize to System Tray:** Hides cleanly to the Windows System Tray while keeping your active Flask servers running in the background.

---

## 📂 Project Structure

```text
Python_Flask_Launcher/
├── assets/
│   ├── app_icon.ico              # Multi-resolution Windows executable icon
│   └── app_icon.png              # Application logo & title bar emblem
├── sample_flask_project/
│   └── app.py                    # Sample Flask app for quick testing
├── build_exe.bat                 # One-click PyInstaller build script
├── main.py                       # Complete standalone PyQt6 application
├── requirements.txt              # Python dependencies
└── README.md                     # Documentation



   ```


## 🛠️ Quick Start (Run from Source)

1. **Clone this repository:**
   ```bash
   git clone [https://github.com/pesonacode/python-flask-launcher.git](https://github.com/pesonacode/python-flask-launcher.git)
   cd python-flask-launcher
2. **Install required packages:**
   ```bash
   python -m pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python main.py
   ```


