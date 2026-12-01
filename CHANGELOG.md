# Changelog

All notable changes to **PYTHON FLASK LAUNCHER** are documented in this file.

## [v1.1.0] - 2026-12-01
### Changed
- **Web Dashboard Port Updated (`:5959`):** Changed the embedded native Flask LAN Web Dashboard port from `:5900` to **`:5959`** (`http://<LAN-IP>:5959`) to prevent port conflicts with VNC Server / remote desktop services running on port `5900`.
- **Title Bar & System Tray Integration:** Updated the **Dashboard** button tooltip, tray menu shortcut, and About dialog URL indicator to reflect `:5959`.

### Added
- **Auto GitHub Push Automation (`push_github.bat`):** Added a one-click batch script preconfigured for `pesonacode` (`panconizaki@gmail.com`) to initialize, commit, and push updates directly to `https://github.com/pesonacode/python-flask-launcher`.
- **Clean `.gitignore`:** Excluded `build/`, `dist/`, `*.spec`, and virtual environment directories from repository commits.

---

## [v1.0.0] - 2026-12-01
### Added
- **5 × 2 Visual Launcher Grid:** Manage up to 10 Python Flask web applications across 2 rows of 5 interactive launcher cards.
- **Custom & Template Launcher Icons:** 5 built-in vector icon templates plus external image upload (`.png`, `.ico`, `.jpg`, `.webp`, `.bmp`).
- **Headless Process Execution:** Run and stop Flask servers without CMD windows (`CREATE_NO_WINDOW` and `taskkill /F /T`).
- **Native Flask LAN Web Dashboard:** Glassmorphism web directory with live status badges, LAN IP resolution, and one-click new-tab launch.
- **CPU-Optimized & Single-Instance Protection:** Zero idle polling overhead and `QLocalServer` single-instance guard.
