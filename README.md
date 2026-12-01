<div align="center">
  <img src="assets/app_icon.png" alt="PYTHON FLASK LAUNCHER Logo" width="96" height="96" />
  <h1>PYTHON FLASK LAUNCHER</h1>
  <p>
    <strong>A CPU-optimized, single-instance headless Windows desktop launcher grid with a native LAN Web Dashboard (<code>:5959</code>) for Python Flask web applications.</strong>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PyQt6" />
    <img src="https://img.shields.io/badge/Dashboard-Flask%20%3A5959-2DD4BF?style=for-the-badge&logo=flask&logoColor=black" alt="Dashboard Port 5959" />
  </p>
</div>

---

## 🚀 Overview

**PYTHON FLASK LAUNCHER** replaces cluttered Command Prompt (`CMD`) windows and repetitive folder navigation with a sleek **5 × 2 Visual Launcher Grid** (up to **10 Flask web projects**). Built with a **Dark Purple–Mint Capsule UI**, it runs your Flask servers silently in the background, hosts a native **Glassmorphism LAN Web Dashboard** on port **`:5959`**, and stays neatly tucked into your Windows System Tray.

---

## ✨ Key Features

- **5 × 2 Launcher Icon Grid (Up to 10 Projects):** Organize up to 10 Flask web apps across 2 clean rows of 5 visual launcher tiles.
- **Native LAN Web Dashboard (`http://<LAN-IP>:5959`):**
  - Click the **`Dashboard`** button in the title bar or System Tray menu to open the glassmorphism web directory.
  - Access all registered Flask projects and their live `RUNNING` / `STOPPED` status from any device on your local network, with one-click new-tab hyperlinks.
- **Custom & Built-in Launcher Icons:**
  - Choose from **5 crisp built-in vector templates** (*Python Core*, *Flask Web*, *REST API*, *Data & DB*, and *Admin Portal*).
  - Or upload any **custom external icon** (`.png`, `.ico`, `.jpg`, `.webp`, `.bmp`).
- **Zero CMD Windows (Headless Execution):** Starts Flask servers silently (`CREATE_NO_WINDOW`) and terminates the entire child process tree cleanly (`taskkill /F /T`) when stopped.
- **Auto Virtual Environment (`venv`) Detection:** Automatically detects local `venv`, `.venv`, or `env` interpreters inside each project folder, falling back seamlessly to your global Windows Python installation.
- **CPU-Optimized & Single-Instance Protection:** Zero idle CPU overhead and prevents duplicate `.exe` instances.

---

## 🛠️ Quick Start (Run from Source)

1. **Clone this repository:**
   ```bash
   git clone https://github.com/pesonacode/python-flask-launcher.git
   cd python-flask-launcher
   ```

2. **Install required packages:**
   ```bash
   python -m pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python main.py
   ```

---

## 📦 Build Standalone Windows `.exe`

1. Double-click **`build_exe.bat`**, or run:
   ```bash
   python -m PyInstaller --noconfirm --clean --onefile --windowed --icon="assets\app_icon.ico" --add-data="assets;assets" --name="PYTHON FLASK LAUNCHER" main.py
   ```
2. Your executable will be generated at **`dist\PYTHON FLASK LAUNCHER.exe`**.

---

## 🔄 Auto Push Updates to GitHub

Double-click **`push_github.bat`** to automatically stage, commit, and push repository changes to `https://github.com/pesonacode/python-flask-launcher`.

---

## 👨‍💻 Author

**Created by PesonaCode • GitHub 2026**  
🔗 [github.com/pesonacode](https://github.com/pesonacode)
