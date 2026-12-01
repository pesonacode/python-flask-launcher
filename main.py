import base64
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import uuid
import webbrowser
from collections import deque
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template_string, request
from werkzeug.serving import make_server

from PyQt6.QtCore import QBuffer, QIODevice, QObject, QPoint, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSystemTrayIcon,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

APP_NAME = "PYTHON FLASK LAUNCHER"
SINGLE_INSTANCE_KEY = "PesonaCode_PythonFlaskLauncher_SingleInstance_2026"
MAX_SLOTS = 10
GRID_COLUMNS = 5
DASHBOARD_PORT = 5959


# ==============================================================================
# 1. NETWORK & SINGLE-INSTANCE HELPERS
# ==============================================================================
def get_local_lan_ip() -> str:
    """Detect primary LAN IPv4 address so other PCs on the local network can reach the dashboard."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        hostname_ip = socket.gethostbyname(socket.gethostname())
        if hostname_ip and not hostname_ip.startswith("127."):
            return hostname_ip
    except Exception:
        pass
    return "127.0.0.1"


class SingleInstanceGuard(QObject):
    """Ensure only one instance of PYTHON FLASK LAUNCHER runs at a time."""

    activate_requested = pyqtSignal()

    def __init__(self, key: str):
        super().__init__()
        self.key = key
        self.server: Optional[QLocalServer] = None

    def try_acquire_or_notify(self) -> bool:
        sock = QLocalSocket()
        sock.connectToServer(self.key)
        if sock.waitForConnected(250):
            sock.write(b"SHOW")
            sock.flush()
            sock.waitForBytesWritten(250)
            sock.disconnectFromServer()
            return False

        QLocalServer.removeServer(self.key)
        self.server = QLocalServer(self)
        self.server.newConnection.connect(self._on_new_connection)
        self.server.listen(self.key)
        return True

    def _on_new_connection(self):
        if not self.server:
            return
        client = self.server.nextPendingConnection()
        if client:
            client.waitForReadyRead(200)
            client.readAll()
            client.disconnectFromServer()
            client.deleteLater()
            self.activate_requested.emit()


# ==============================================================================
# 2. VECTOR ICONS (APP ICON, GLOBE BROWSER ICON, & 5 BUILT-IN TEMPLATES)
# ==============================================================================
def resource_path(relative_path: str) -> str:
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def create_app_pixmap(size: int = 128) -> QPixmap:
    """Main App Icon: Emerald green rounded box with white Python emblem."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    u = size / 100.0
    margin = 5.0 * u
    radius = 23.0 * u

    box_rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    painter.setBrush(QBrush(QColor("#10B981")))
    painter.setPen(QPen(QColor("#059669"), max(1.5, 1.8 * u)))
    painter.drawRoundedRect(box_rect, radius, radius)

    inner_m = margin + 2.2 * u
    inner_rect = QRectF(inner_m, inner_m, size - 2 * inner_m, size - 2 * inner_m)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor(255, 255, 255, 55), max(1.0, 1.0 * u)))
    painter.drawRoundedRect(inner_rect, radius - 2 * u, radius - 2 * u)

    white = QColor("#FFFFFF")
    green = QColor("#10B981")

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(white))
    painter.drawRoundedRect(QRectF(33 * u, 19 * u, 31 * u, 16 * u), 8 * u, 8 * u)
    painter.drawRoundedRect(QRectF(33 * u, 25 * u, 16 * u, 23 * u), 7 * u, 7 * u)
    painter.drawRoundedRect(QRectF(20 * u, 36 * u, 44 * u, 14 * u), 7 * u, 7 * u)
    painter.drawRoundedRect(QRectF(20 * u, 36 * u, 15 * u, 27 * u), 7 * u, 7 * u)

    painter.setBrush(QBrush(green))
    painter.drawRoundedRect(QRectF(34 * u, 48 * u, 32 * u, 4.5 * u), 2 * u, 2 * u)

    painter.setBrush(QBrush(white))
    painter.drawRoundedRect(QRectF(36 * u, 50 * u, 44 * u, 14 * u), 7 * u, 7 * u)
    painter.drawRoundedRect(QRectF(65 * u, 37 * u, 15 * u, 27 * u), 7 * u, 7 * u)
    painter.drawRoundedRect(QRectF(51 * u, 52 * u, 16 * u, 23 * u), 7 * u, 7 * u)
    painter.drawRoundedRect(QRectF(36 * u, 65 * u, 31 * u, 16 * u), 8 * u, 8 * u)

    painter.setBrush(QBrush(green))
    eye_d = 5.2 * u
    painter.drawEllipse(QRectF(41 * u - eye_d / 2, 26.8 * u - eye_d / 2, eye_d, eye_d))
    painter.drawEllipse(QRectF(59 * u - eye_d / 2, 73.2 * u - eye_d / 2, eye_d, eye_d))

    painter.end()
    return pixmap


def create_globe_icon(size: int = 18, color_hex: str = "#2DD4BF") -> QIcon:
    """Render clean vector globe icon for Open Browser button."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    pen = QPen(QColor(color_hex), max(1.3, size * 0.09))
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    m = size * 0.14
    d = size - 2 * m
    cx = size / 2.0
    cy = size / 2.0

    painter.drawEllipse(QRectF(m, m, d, d))
    painter.drawEllipse(QRectF(cx - d * 0.24, m, d * 0.48, d))
    painter.drawLine(QPoint(int(round(m)), int(round(cy))), QPoint(int(round(size - m)), int(round(cy))))

    painter.end()
    return QIcon(pixmap)


def get_app_icon() -> QIcon:
    icon_png = resource_path(os.path.join("assets", "app_icon.png"))
    if os.path.exists(icon_png):
        icon = QIcon(icon_png)
        if not icon.isNull():
            return icon
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(create_app_pixmap(sz))
    return icon


BUILTIN_TEMPLATES = [
    ("tpl_python", "Python Core"),
    ("tpl_flask", "Flask Web"),
    ("tpl_api", "REST API"),
    ("tpl_database", "Data & DB"),
    ("tpl_dashboard", "Admin Portal"),
]


def render_template_pixmap(template_id: str, size: int = 64) -> QPixmap:
    """Render one of 5 built-in crisp vector launcher icons."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    u = size / 100.0
    m = 4.0 * u
    rad = 22.0 * u
    rect = QRectF(m, m, size - 2 * m, size - 2 * m)

    palettes = {
        "tpl_python": ("#10B981", "#059669"),
        "tpl_flask": ("#8B5CF6", "#6D28D9"),
        "tpl_api": ("#06B6D4", "#0E7490"),
        "tpl_database": ("#EC4899", "#BE185D"),
        "tpl_dashboard": ("#F59E0B", "#B45309"),
    }
    bg_hex, border_hex = palettes.get(template_id, ("#8B5CF6", "#6D28D9"))

    painter.setBrush(QBrush(QColor(bg_hex)))
    painter.setPen(QPen(QColor(border_hex), max(1.5, 2.0 * u)))
    painter.drawRoundedRect(rect, rad, rad)

    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor(255, 255, 255, 65), max(1.0, 1.2 * u)))
    painter.drawRoundedRect(QRectF(m + 2 * u, m + 2 * u, size - 2 * m - 4 * u, size - 2 * m - 4 * u), rad - 2 * u, rad - 2 * u)

    white = QColor("#FFFFFF")
    bg_color = QColor(bg_hex)

    if template_id == "tpl_python":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(white))
        painter.drawRoundedRect(QRectF(33 * u, 20 * u, 31 * u, 15 * u), 7 * u, 7 * u)
        painter.drawRoundedRect(QRectF(33 * u, 26 * u, 16 * u, 22 * u), 7 * u, 7 * u)
        painter.drawRoundedRect(QRectF(21 * u, 36 * u, 43 * u, 14 * u), 7 * u, 7 * u)
        painter.drawRoundedRect(QRectF(21 * u, 36 * u, 15 * u, 26 * u), 7 * u, 7 * u)

        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(QRectF(34 * u, 48 * u, 32 * u, 4.5 * u), 2 * u, 2 * u)

        painter.setBrush(QBrush(white))
        painter.drawRoundedRect(QRectF(36 * u, 50 * u, 43 * u, 14 * u), 7 * u, 7 * u)
        painter.drawRoundedRect(QRectF(64 * u, 38 * u, 15 * u, 26 * u), 7 * u, 7 * u)
        painter.drawRoundedRect(QRectF(51 * u, 52 * u, 16 * u, 22 * u), 7 * u, 7 * u)
        painter.drawRoundedRect(QRectF(36 * u, 65 * u, 31 * u, 15 * u), 7 * u, 7 * u)

        painter.setBrush(QBrush(bg_color))
        painter.drawEllipse(QRectF(39 * u, 24.5 * u, 4.8 * u, 4.8 * u))
        painter.drawEllipse(QRectF(56.5 * u, 70.5 * u, 4.8 * u, 4.8 * u))

    elif template_id == "tpl_flask":
        pen = QPen(white, 4.2 * u, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPoint(int(40 * u), int(23 * u)), QPoint(int(60 * u), int(23 * u)))

        path = QPainterPath()
        path.moveTo(44 * u, 23 * u)
        path.lineTo(44 * u, 40 * u)
        path.lineTo(25 * u, 72 * u)
        path.quadTo(23 * u, 77 * u, 29 * u, 77 * u)
        path.lineTo(71 * u, 77 * u)
        path.quadTo(77 * u, 77 * u, 75 * u, 72 * u)
        path.lineTo(56 * u, 40 * u)
        path.lineTo(56 * u, 23 * u)
        painter.drawPath(path)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(255, 255, 255, 190)))
        liq = QPainterPath()
        liq.moveTo(34 * u, 58 * u)
        liq.lineTo(66 * u, 58 * u)
        liq.lineTo(73 * u, 72 * u)
        liq.lineTo(27 * u, 72 * u)
        liq.closeSubpath()
        painter.drawPath(liq)

    elif template_id == "tpl_api":
        pen = QPen(white, 5.2 * u, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPoint(int(36 * u), int(34 * u)), QPoint(int(22 * u), int(50 * u)))
        painter.drawLine(QPoint(int(22 * u), int(50 * u)), QPoint(int(36 * u), int(66 * u)))
        painter.drawLine(QPoint(int(64 * u), int(34 * u)), QPoint(int(78 * u), int(50 * u)))
        painter.drawLine(QPoint(int(78 * u), int(50 * u)), QPoint(int(64 * u), int(66 * u)))
        painter.drawLine(QPoint(int(55 * u), int(29 * u)), QPoint(int(45 * u), int(71 * u)))

    elif template_id == "tpl_database":
        pen = QPen(white, 3.8 * u)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor(255, 255, 255, 45)))
        painter.drawEllipse(QRectF(25 * u, 22 * u, 50 * u, 16 * u))

        arc_path = QPainterPath()
        arc_path.moveTo(25 * u, 30 * u)
        arc_path.lineTo(25 * u, 68 * u)
        arc_path.arcTo(QRectF(25 * u, 60 * u, 50 * u, 16 * u), 180, 180)
        arc_path.lineTo(75 * u, 30 * u)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(arc_path)

        mid_arc = QPainterPath()
        mid_arc.arcMoveTo(QRectF(25 * u, 42 * u, 50 * u, 16 * u), 180)
        mid_arc.arcTo(QRectF(25 * u, 42 * u, 50 * u, 16 * u), 180, 180)
        painter.drawPath(mid_arc)

    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(white))
        painter.drawRoundedRect(QRectF(24 * u, 24 * u, 23 * u, 23 * u), 6 * u, 6 * u)
        painter.drawRoundedRect(QRectF(53 * u, 24 * u, 23 * u, 23 * u), 6 * u, 6 * u)
        painter.drawRoundedRect(QRectF(24 * u, 53 * u, 23 * u, 23 * u), 6 * u, 6 * u)
        painter.setBrush(QBrush(QColor(255, 255, 255, 185)))
        painter.drawRoundedRect(QRectF(53 * u, 53 * u, 23 * u, 23 * u), 6 * u, 6 * u)

    painter.end()
    return pixmap


def get_launcher_pixmap(icon_type: str, icon_value: str, size: int = 64) -> QPixmap:
    """Load custom external icon (rounded clipped) or built-in template pixmap."""
    if icon_type == "custom" and icon_value and os.path.isfile(icon_value):
        src = QPixmap(icon_value)
        if not src.isNull():
            scaled = src.scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = max(0, (scaled.width() - size) // 2)
            y = max(0, (scaled.height() - size) // 2)
            cropped = scaled.copy(x, y, size, size)

            out = QPixmap(size, size)
            out.fill(Qt.GlobalColor.transparent)
            painter = QPainter(out)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            clip = QPainterPath()
            margin = size * 0.04
            rad = size * 0.22
            clip.addRoundedRect(QRectF(margin, margin, size - 2 * margin, size - 2 * margin), rad, rad)
            painter.setClipPath(clip)
            painter.drawPixmap(0, 0, cropped)
            painter.setClipping(False)
            painter.setPen(QPen(QColor(255, 255, 255, 65), 1.5))
            painter.drawRoundedRect(QRectF(margin, margin, size - 2 * margin, size - 2 * margin), rad, rad)
            painter.end()
            return out

    tpl_id = icon_value if icon_value in dict(BUILTIN_TEMPLATES) else "tpl_python"
    return render_template_pixmap(tpl_id, size)


def pixmap_to_data_uri(pixmap: QPixmap) -> str:
    """Convert a QPixmap into a base64 PNG data URI for the native web dashboard."""
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    pixmap.save(buffer, "PNG")
    b64 = base64.b64encode(bytes(buffer.data())).decode("ascii")
    buffer.close()
    return f"data:image/png;base64,{b64}"


# ==============================================================================
# 3. CPU-OPTIMIZED HEADLESS FLASK PROCESS MANAGER
# ==============================================================================
def get_app_storage_dir() -> str:
    appdata = os.environ.get("APPDATA")
    if appdata:
        folder = os.path.join(appdata, "PythonFlaskLauncher")
    else:
        folder = os.path.join(os.path.expanduser("~"), ".python_flask_launcher")
    os.makedirs(folder, exist_ok=True)
    return folder


def get_data_file_path() -> str:
    return os.path.join(get_app_storage_dir(), "projects.json")


def find_python_executable(project_dir: str) -> Optional[str]:
    venv_candidates = [
        os.path.join(project_dir, "venv", "Scripts", "python.exe"),
        os.path.join(project_dir, ".venv", "Scripts", "python.exe"),
        os.path.join(project_dir, "env", "Scripts", "python.exe"),
        os.path.join(project_dir, "venv", "bin", "python"),
        os.path.join(project_dir, ".venv", "bin", "python"),
    ]
    for candidate in venv_candidates:
        if os.path.isfile(candidate):
            return candidate

    if not getattr(sys, "frozen", False) and sys.executable and os.path.isfile(sys.executable):
        return sys.executable

    which_py = shutil.which("python")
    if which_py and os.path.isfile(which_py) and "WindowsApps" not in which_py:
        return which_py

    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        out = subprocess.check_output(
            ["py", "-0p"], stderr=subprocess.DEVNULL, creationflags=flags, text=True, timeout=3
        )
        for line in out.splitlines():
            for part in line.strip().split():
                if part.lower().endswith("python.exe") and os.path.isfile(part):
                    return part
    except Exception:
        pass

    local_app = os.environ.get("LOCALAPPDATA", "")
    for root in (os.path.join(local_app, "Programs", "Python"), "C:\\"):
        if os.path.isdir(root):
            try:
                for entry in sorted(os.listdir(root), reverse=True):
                    if entry.lower().startswith("python"):
                        exe_path = os.path.join(root, entry, "python.exe")
                        if os.path.isfile(exe_path):
                            return exe_path
            except Exception:
                pass

    return which_py


@dataclass
class FlaskProject:
    id: str
    name: str
    folder_path: str
    py_file: str
    icon_type: str = "template"
    icon_value: str = "tpl_python"


class FlaskLauncherManager(QObject):
    """Lightweight, low-CPU process manager for up to 10 Flask web apps."""

    status_changed = pyqtSignal(str, bool)      # project_id, is_running
    log_received = pyqtSignal(str, str)         # project_id, line
    url_detected = pyqtSignal(str, str)         # project_id, url
    error_occurred = pyqtSignal(str, str)       # project_id, message

    URL_REGEX = re.compile(r"(https?://(?:127\.0\.0\.1|localhost|0\.0\.0\.0|\d+\.\d+\.\d+\.\d+):\d+)")

    def __init__(self):
        super().__init__()
        self.data_file = get_data_file_path()
        self.projects: List[FlaskProject] = []
        self.processes: Dict[str, subprocess.Popen] = {}
        self.logs: Dict[str, deque] = {}
        self.detected_urls: Dict[str, str] = {}
        self._stopping_ids: set = set()
        self._active_log_project_id: Optional[str] = None
        self.load_projects()

    def set_active_log_viewer(self, project_id: Optional[str]):
        self._active_log_project_id = project_id

    def load_projects(self):
        if not os.path.exists(self.data_file):
            self.projects = []
            return
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                raw = json.load(f)
            loaded = []
            for item in raw[:MAX_SLOTS]:
                loaded.append(
                    FlaskProject(
                        id=item.get("id", str(uuid.uuid4())[:8]),
                        name=item.get("name", "Flask App"),
                        folder_path=item.get("folder_path", ""),
                        py_file=item.get("py_file", "app.py"),
                        icon_type=item.get("icon_type", "template"),
                        icon_value=item.get("icon_value", "tpl_python"),
                    )
                )
            self.projects = loaded
            for p in self.projects:
                self.logs.setdefault(p.id, deque(maxlen=400))
        except Exception:
            self.projects = []

    def save_projects(self):
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump([asdict(p) for p in self.projects], f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.error_occurred.emit("", f"Failed to save launcher configuration:\n{e}")

    def add_project(
        self,
        name: str,
        folder_path: str,
        py_file: str,
        icon_type: str = "template",
        icon_value: str = "tpl_python",
    ) -> Optional[FlaskProject]:
        if len(self.projects) >= MAX_SLOTS:
            self.error_occurred.emit(
                "",
                f"Launcher grid is full ({MAX_SLOTS}/{MAX_SLOTS} slots used).\n"
                "Please remove an existing launcher icon before adding a new one.",
            )
            return None

        proj = FlaskProject(
            id=str(uuid.uuid4())[:8],
            name=name.strip(),
            folder_path=os.path.normpath(folder_path.strip()),
            py_file=py_file.strip(),
            icon_type=icon_type,
            icon_value=icon_value,
        )
        self.projects.append(proj)
        self.logs[proj.id] = deque(maxlen=400)
        self.save_projects()
        return proj

    def remove_project(self, project_id: str):
        if self.is_running(project_id):
            self.stop_project(project_id)
        self.projects = [p for p in self.projects if p.id != project_id]
        self.logs.pop(project_id, None)
        self.detected_urls.pop(project_id, None)
        self.save_projects()

    def get_project(self, project_id: str) -> Optional[FlaskProject]:
        for p in self.projects:
            if p.id == project_id:
                return p
        return None

    def is_running(self, project_id: str) -> bool:
        proc = self.processes.get(project_id)
        if proc is None:
            return False
        if proc.poll() is None:
            return True
        self.processes.pop(project_id, None)
        return False

    def running_count(self) -> int:
        return sum(1 for p in self.projects if self.is_running(p.id))

    def get_logs(self, project_id: str) -> str:
        buf = self.logs.get(project_id)
        return "\n".join(buf) if buf else ""

    def clear_logs(self, project_id: str):
        if project_id in self.logs:
            self.logs[project_id].clear()

    def get_lan_accessible_url(self, project_id: str, client_host: str = "") -> str:
        """
        Convert detected 127.0.0.1/localhost URL into a LAN-reachable URL for remote clients
        on the local network (using the request's Host IP or detected LAN IP).
        """
        raw_url = self.detected_urls.get(project_id, "")
        if not raw_url:
            return ""
        try:
            parsed = urlparse(raw_url)
            port = parsed.port
            host = parsed.hostname or "127.0.0.1"
            if host in ("127.0.0.1", "localhost", "0.0.0.0"):
                target_host = client_host if (client_host and client_host not in ("127.0.0.1", "localhost")) else get_local_lan_ip()
                return f"{parsed.scheme}://{target_host}:{port}"
            return raw_url
        except Exception:
            return raw_url

    def start_project(self, project_id: str) -> bool:
        proj = self.get_project(project_id)
        if not proj:
            return False
        if self.is_running(project_id):
            return True

        if not os.path.isdir(proj.folder_path):
            self.error_occurred.emit(project_id, f"Project folder not found:\n{proj.folder_path}")
            return False

        target_script = (
            proj.py_file
            if os.path.isabs(proj.py_file)
            else os.path.join(proj.folder_path, proj.py_file)
        )
        if not os.path.isfile(target_script):
            self.error_occurred.emit(project_id, f"Python script not found:\n{target_script}")
            return False

        python_exe = find_python_executable(proj.folder_path)
        if not python_exe:
            self.error_occurred.emit(
                project_id,
                "Python interpreter not found in project venv or system PATH.\n"
                "Please install Python or create a virtual environment (venv) inside the project folder.",
            )
            return False

        self.logs.setdefault(project_id, deque(maxlen=400))
        self.logs[project_id].append(f"[LAUNCHER] Starting: {os.path.basename(target_script)}")
        self.logs[project_id].append(f"[LAUNCHER] Python: {python_exe}")
        self.logs[project_id].append("-" * 50)

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"

        creationflags = 0
        if os.name == "nt":
            creationflags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP

        try:
            proc = subprocess.Popen(
                [python_exe, "-u", target_script],
                cwd=proj.folder_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                env=env,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
            )
            self.processes[project_id] = proc
            self.detected_urls.pop(project_id, None)
            self.status_changed.emit(project_id, True)

            t = threading.Thread(
                target=self._monitor_process,
                args=(project_id, proc),
                daemon=True,
            )
            t.start()
            return True
        except Exception as e:
            self.error_occurred.emit(project_id, f"Failed to start Flask script:\n{e}")
            return False

    def _monitor_process(self, project_id: str, proc: subprocess.Popen):
        try:
            if proc.stdout:
                for raw_line in iter(proc.stdout.readline, ""):
                    line = raw_line.rstrip("\r\n")
                    if not line:
                        continue
                    self.logs.setdefault(project_id, deque(maxlen=400)).append(line)
                    if self._active_log_project_id == project_id:
                        self.log_received.emit(project_id, line)
                    if project_id not in self.detected_urls:
                        match = self.URL_REGEX.search(line)
                        if match:
                            url = match.group(1).replace("0.0.0.0", "127.0.0.1")
                            self.detected_urls[project_id] = url
                            self.url_detected.emit(project_id, url)
        except Exception:
            pass
        finally:
            rc = proc.poll()
            self.processes.pop(project_id, None)
            self.detected_urls.pop(project_id, None)
            was_stopped = project_id in self._stopping_ids
            self._stopping_ids.discard(project_id)
            msg = (
                "[LAUNCHER] Server stopped by user."
                if was_stopped
                else f"[LAUNCHER] Process exited (code: {rc})."
            )
            self.logs.setdefault(project_id, deque(maxlen=400)).append(msg)
            if self._active_log_project_id == project_id:
                self.log_received.emit(project_id, msg)
            self.status_changed.emit(project_id, False)

    def stop_project(self, project_id: str):
        proc = self.processes.get(project_id)
        if not proc:
            self.status_changed.emit(project_id, False)
            return

        self._stopping_ids.add(project_id)
        pid = proc.pid
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    timeout=5,
                )
            else:
                proc.terminate()
                proc.wait(timeout=3)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        finally:
            self.processes.pop(project_id, None)
            self.detected_urls.pop(project_id, None)
            self.status_changed.emit(project_id, False)

    def stop_all(self):
        for pid in list(self.processes.keys()):
            self.stop_project(pid)


# ==============================================================================
# 4. NATIVE FLASK LAN WEB DASHBOARD (PORT :5900 • CLEAN GLASSMORPHISM UI)
# ==============================================================================
DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PYTHON FLASK LAUNCHER • Web Dashboard</title>
  <link rel="icon" type="image/png" href="{{ app_icon_uri }}" />
  <style>
    :root {
      --bg-base: #0a0814;
      --glass-surface: rgba(24, 19, 48, 0.56);
      --glass-surface-hover: rgba(34, 27, 66, 0.72);
      --glass-border: rgba(255, 255, 255, 0.11);
      --glass-border-active: rgba(45, 212, 191, 0.45);
      --text-primary: #f8f7ff;
      --text-secondary: #9f98c4;
      --mint: #2dd4bf;
      --emerald: #10b981;
      --rose: #f43f5e;
      --violet: #8b5cf6;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    body {
      min-height: 100vh;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      color: var(--text-primary);
      background-color: var(--bg-base);
      background-image:
        radial-gradient(circle at 15% 18%, rgba(139, 92, 246, 0.24), transparent 42%),
        radial-gradient(circle at 85% 82%, rgba(45, 212, 191, 0.18), transparent 45%);
      padding: 36px 24px 56px;
      display: flex;
      justify-content: center;
    }

    .shell {
      width: 100%;
      max-width: 1120px;
      display: flex;
      flex-direction: column;
      gap: 28px;
    }

    /* Top Glass Header */
    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 18px 26px;
      background: var(--glass-surface);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border: 1px solid var(--glass-border);
      border-radius: 24px;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
    }

    .brand img {
      width: 40px;
      height: 40px;
      border-radius: 12px;
    }

    .brand-title {
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 1.2px;
      color: #ffffff;
    }

    .brand-sub {
      font-size: 12px;
      color: var(--text-secondary);
      margin-top: 2px;
    }

    .meta-group {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    .pill {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid var(--glass-border);
      color: var(--text-primary);
    }

    .pill-mint {
      background: rgba(45, 212, 191, 0.14);
      border-color: rgba(45, 212, 191, 0.35);
      color: var(--mint);
    }

    /* 5-Column Launcher Grid on Desktop, Responsive on Mobile/Tablet */
    .grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 18px;
    }

    @media (max-width: 1024px) {
      .grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 640px) {
      .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }

    .card {
      position: relative;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      padding: 22px 16px 18px;
      background: var(--glass-surface);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border: 1px solid var(--glass-border);
      border-radius: 24px;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.28);
      transition: transform 0.18s ease, background 0.18s ease, border-color 0.18s ease;
    }

    .card:hover {
      transform: translateY(-3px);
      background: var(--glass-surface-hover);
    }

    .card.is-running {
      border-color: var(--glass-border-active);
    }

    .launcher-icon {
      width: 68px;
      height: 68px;
      border-radius: 18px;
      margin-bottom: 14px;
      object-fit: cover;
      box-shadow: 0 8px 20px rgba(0, 0, 0, 0.35);
    }

    .project-name {
      font-size: 14.5px;
      font-weight: 800;
      color: #ffffff;
      width: 100%;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-bottom: 10px;
    }

    .status-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.5px;
      margin-bottom: 10px;
    }

    .status-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
    }

    .status-running {
      background: rgba(16, 185, 129, 0.16);
      color: #34d399;
      border: 1px solid rgba(16, 185, 129, 0.38);
    }
    .status-running .status-dot {
      background: #10b981;
      box-shadow: 0 0 8px #10b981;
    }

    .status-stopped {
      background: rgba(244, 63, 94, 0.14);
      color: #fda4af;
      border: 1px solid rgba(244, 63, 94, 0.32);
    }
    .status-stopped .status-dot {
      background: #f43f5e;
    }

    .url-text {
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 11.5px;
      color: var(--text-secondary);
      min-height: 18px;
      margin-bottom: 14px;
      word-break: break-all;
    }

    .url-text.active {
      color: var(--mint);
    }

    .open-btn {
      margin-top: auto;
      width: 100%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 7px;
      padding: 9px 14px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 800;
      text-decoration: none;
      background: linear-gradient(135deg, #2dd4bf, #10b981);
      color: #042f2e;
      box-shadow: 0 6px 16px rgba(16, 185, 129, 0.25);
      transition: opacity 0.15s ease, transform 0.15s ease;
    }

    .open-btn:hover {
      opacity: 0.94;
      transform: scale(1.02);
    }

    .open-btn.disabled {
      pointer-events: none;
      background: rgba(255, 255, 255, 0.06);
      color: #5b5480;
      border: 1px solid rgba(255, 255, 255, 0.06);
      box-shadow: none;
    }

    .empty-state {
      grid-column: 1 / -1;
      padding: 56px 24px;
      text-align: center;
      background: var(--glass-surface);
      backdrop-filter: blur(18px);
      border: 1px dashed var(--glass-border);
      border-radius: 24px;
      color: var(--text-secondary);
      font-size: 14px;
    }

    .footer {
      text-align: center;
      font-size: 11.5px;
      color: #6e6794;
    }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <img src="{{ app_icon_uri }}" alt="Logo" />
        <div>
          <div class="brand-title">PYTHON FLASK LAUNCHER</div>
          <div class="brand-sub">Local Network Service Directory • Port :{{ port }}</div>
        </div>
      </div>
      <div class="meta-group">
        <span class="pill">Host: {{ host_ip }}:{{ port }}</span>
        <span class="pill pill-mint" id="activeBadge">0 / 10 RUNNING</span>
      </div>
    </header>

    <main class="grid" id="projectGrid"></main>

    <footer class="footer">
      Created by PesonaCode • GitHub 2026
    </footer>
  </div>

  <script>
    const gridEl = document.getElementById("projectGrid");
    const badgeEl = document.getElementById("activeBadge");

    function renderCards(items) {
      const runningTotal = items.filter(p => p.is_running).length;
      badgeEl.textContent = `${runningTotal} / 10 RUNNING`;

      if (!items.length) {
        gridEl.innerHTML = `<div class="empty-state">No Flask projects registered in PYTHON FLASK LAUNCHER yet.</div>`;
        return;
      }

      gridEl.innerHTML = items.map(p => {
        const statusCls = p.is_running ? "status-running" : "status-stopped";
        const statusLabel = p.is_running ? "RUNNING" : "STOPPED";
        const cardCls = p.is_running ? "card is-running" : "card";
        const hasUrl = p.is_running && p.url;
        const urlDisplay = hasUrl ? p.url : (p.is_running ? "Starting server..." : "Offline");

        return `
          <article class="${cardCls}">
            <img class="launcher-icon" src="${p.icon_uri}" alt="${p.name}" />
            <div class="project-name" title="${p.name}">${p.name}</div>
            <div class="status-badge ${statusCls}">
              <span class="status-dot"></span>
              <span>${statusLabel}</span>
            </div>
            <div class="url-text ${hasUrl ? "active" : ""}">${urlDisplay}</div>
            <a class="open-btn ${hasUrl ? "" : "disabled"}"
               href="${hasUrl ? p.url : "#"}"
               target="_blank"
               rel="noopener noreferrer">
              <span>Open App</span>
              <span>↗</span>
            </a>
          </article>
        `;
      }).join("");
    }

    async function refreshStatus() {
      try {
        const res = await fetch("/api/projects", { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        renderCards(data.projects || []);
      } catch (err) {
        // Silent retry on next interval
      }
    }

    refreshStatus();
    setInterval(refreshStatus, 2500);
  </script>
</body>
</html>
"""


class NativeDashboardServer(threading.Thread):
    """Embedded native Flask web dashboard listening on 0.0.0.0:5900 in a background thread."""

    def __init__(self, manager: FlaskLauncherManager, port: int = DASHBOARD_PORT):
        super().__init__(daemon=True)
        self.manager = manager
        self.port = port
        self._server = None
        self._icon_cache: Dict[str, str] = {}
        self._app_icon_uri = pixmap_to_data_uri(create_app_pixmap(64))

        self.flask_app = Flask("PythonFlaskLauncherDashboard")
        log = logging.getLogger("werkzeug")
        log.setLevel(logging.ERROR)

        self._register_routes()

    def _get_cached_icon_uri(self, proj: FlaskProject) -> str:
        cache_key = f"{proj.id}:{proj.icon_type}:{proj.icon_value}"
        if cache_key not in self._icon_cache:
            pm = get_launcher_pixmap(proj.icon_type, proj.icon_value, 72)
            self._icon_cache[cache_key] = pixmap_to_data_uri(pm)
        return self._icon_cache[cache_key]

    def _register_routes(self):
        @self.flask_app.route("/")
        def dashboard_home():
            host_header = request.host.split(":")[0] if request.host else get_local_lan_ip()
            if host_header in ("127.0.0.1", "localhost", "0.0.0.0"):
                host_header = get_local_lan_ip()
            return render_template_string(
                DASHBOARD_HTML,
                app_icon_uri=self._app_icon_uri,
                host_ip=host_header,
                port=self.port,
            )

        @self.flask_app.route("/api/projects")
        def api_projects():
            client_host = request.host.split(":")[0] if request.host else ""
            items = []
            for p in self.manager.projects:
                running = self.manager.is_running(p.id)
                url = self.manager.get_lan_accessible_url(p.id, client_host) if running else ""
                items.append(
                    {
                        "id": p.id,
                        "name": p.name,
                        "is_running": running,
                        "url": url,
                        "icon_uri": self._get_cached_icon_uri(p),
                    }
                )
            return jsonify({"projects": items})

    def run(self):
        try:
            self._server = make_server("0.0.0.0", self.port, self.flask_app, threaded=True)
            self._server.serve_forever()
        except Exception:
            pass

    def shutdown(self):
        if self._server:
            try:
                self._server.shutdown()
            except Exception:
                pass


# ==============================================================================
# 5. DARK PURPLE-MINT CAPSULE & LAUNCHER GRID DESKTOP UI
# ==============================================================================
APP_STYLESHEET = """
QWidget {
    font-family: "Segoe UI", "Inter", sans-serif;
    color: #F3F0FF;
}

QMessageBox {
    background-color: #15112B;
    border: 1.5px solid #372E66;
}
QMessageBox QLabel {
    color: #F3F0FF;
    font-size: 12.5px;
    background: transparent;
}
QMessageBox QPushButton {
    background-color: #8B5CF6;
    color: #FFFFFF;
    border: 1px solid #A78BFA;
    border-radius: 14px;
    padding: 5px 18px;
    min-width: 74px;
    min-height: 28px;
    font-size: 12px;
    font-weight: 700;
}
QMessageBox QPushButton:hover {
    background-color: #2DD4BF;
    color: #042F2E;
    border: 1px solid #99F6E4;
}

#MainContainer {
    background-color: #0D0B1A;
    border: 1.5px solid #262044;
    border-radius: 24px;
}

#TitleBar {
    background-color: #131026;
    border-top-left-radius: 23px;
    border-top-right-radius: 23px;
    border-bottom: 1px solid #251F42;
}

#AppTitle {
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 1.5px;
    color: #FFFFFF;
}

#AppSubtitleBadge {
    background-color: rgba(45, 212, 191, 0.16);
    color: #2DD4BF;
    border: 1px solid rgba(45, 212, 191, 0.45);
    border-radius: 11px;
    padding: 2px 10px;
    font-size: 10.5px;
    font-weight: 800;
}

QPushButton#DashboardBtn {
    background-color: rgba(45, 212, 191, 0.22);
    color: #5EEAD4;
    border: 1px solid rgba(45, 212, 191, 0.60);
    border-radius: 13px;
    font-size: 11px;
    font-weight: 800;
    padding: 0px 13px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#DashboardBtn:hover {
    background-color: #2DD4BF;
    color: #042F2E;
}

QPushButton#AboutBtn {
    background-color: rgba(139, 92, 246, 0.22);
    color: #C4B5FD;
    border: 1px solid rgba(139, 92, 246, 0.50);
    border-radius: 13px;
    font-size: 11px;
    font-weight: 700;
    padding: 0px 12px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#AboutBtn:hover {
    background-color: #8B5CF6;
    color: #FFFFFF;
}

QPushButton#TrayBtn {
    background-color: #1E1938;
    color: #DDD6FE;
    border: 1px solid #2E2754;
    border-radius: 13px;
    font-size: 11px;
    font-weight: 700;
    padding: 0px 12px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#TrayBtn:hover {
    background-color: #352C63;
    color: #FFFFFF;
}

QPushButton#WinBtn {
    background-color: #1E1938;
    color: #DDD6FE;
    border: 1px solid #2E2754;
    border-radius: 13px;
    font-size: 12px;
    font-weight: 700;
    min-width: 26px;
    max-width: 26px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#WinBtn:hover {
    background-color: #352C63;
    color: #FFFFFF;
}

QPushButton#CloseBtn {
    background-color: rgba(244, 63, 94, 0.20);
    color: #FDA4AF;
    border: 1px solid rgba(244, 63, 94, 0.40);
    border-radius: 13px;
    font-size: 12px;
    font-weight: 700;
    min-width: 26px;
    max-width: 26px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#CloseBtn:hover {
    background-color: #F43F5E;
    color: #FFFFFF;
}

#RegisterCard {
    background-color: #15112B;
    border: 1px solid #272047;
    border-radius: 20px;
}

#SectionLabel {
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.0px;
    color: #A78BFA;
}

QLineEdit#CapsuleInput {
    background-color: #0B0917;
    border: 1.5px solid #2D2554;
    border-radius: 17px;
    padding: 0px 14px;
    min-height: 34px;
    max-height: 34px;
    font-size: 12px;
    color: #F8FAFC;
    selection-background-color: #8B5CF6;
}
QLineEdit#CapsuleInput:focus {
    border: 1.5px solid #2DD4BF;
    background-color: #090712;
}

QComboBox#CapsuleCombo {
    background-color: #0B0917;
    border: 1.5px solid #2D2554;
    border-radius: 17px;
    padding: 0px 14px;
    min-height: 34px;
    max-height: 34px;
    font-size: 12px;
    color: #F8FAFC;
}
QComboBox#CapsuleCombo:focus {
    border: 1.5px solid #2DD4BF;
}
QComboBox#CapsuleCombo::drop-down {
    border: none;
    width: 26px;
}
QComboBox#CapsuleCombo QAbstractItemView {
    background-color: #15112B;
    border: 1px solid #3B306B;
    border-radius: 12px;
    selection-background-color: #2DD4BF;
    selection-color: #062420;
    padding: 4px;
}

QPushButton#CapsuleSecondary {
    background-color: #211B40;
    color: #E9D5FF;
    border: 1px solid #372E66;
    border-radius: 17px;
    padding: 0px 14px;
    min-height: 34px;
    max-height: 34px;
    font-size: 11.5px;
    font-weight: 600;
}
QPushButton#CapsuleSecondary:hover {
    background-color: #2F2659;
    border-color: #8B5CF6;
    color: #FFFFFF;
}

QPushButton#CapsulePrimary {
    background-color: #8B5CF6;
    color: #FFFFFF;
    border: none;
    border-radius: 17px;
    padding: 0px 18px;
    min-height: 34px;
    max-height: 34px;
    font-size: 12px;
    font-weight: 800;
}
QPushButton#CapsulePrimary:hover {
    background-color: #A78BFA;
}
QPushButton#CapsulePrimary:disabled {
    background-color: #231D42;
    color: #5C5482;
}

QPushButton#DeleteCapsuleBtn {
    background-color: rgba(244, 63, 94, 0.14);
    color: #FDA4AF;
    border: 1px solid rgba(244, 63, 94, 0.30);
    border-radius: 16px;
    padding: 0px 12px;
    min-height: 32px;
    max-height: 32px;
    font-size: 11.5px;
    font-weight: 700;
}
QPushButton#DeleteCapsuleBtn:hover {
    background-color: #F43F5E;
    color: #FFFFFF;
}

#LauncherTile {
    background-color: #15112B;
    border: 1.5px solid #272047;
    border-radius: 22px;
}
#LauncherTile:hover {
    background-color: #1A1536;
    border: 1.5px solid #4C3D8A;
}

#EmptySlotTile {
    background-color: #110E24;
    border: 1.5px dashed #262044;
    border-radius: 22px;
}
"""

PLAY_BTN_ON_STYLE = """
QPushButton {
    background-color: #10B981;
    color: #FFFFFF;
    border: 1.5px solid #6EE7B7;
    border-radius: 14px;
    padding: 0px 6px;
    min-height: 28px;
    max-height: 28px;
    font-size: 11px;
    font-weight: 800;
}
QPushButton:hover {
    background-color: #34D399;
    color: #022C22;
}
"""

PLAY_BTN_OFF_STYLE = """
QPushButton {
    background-color: #1C1736;
    color: #524B75;
    border: 1px solid #2A234D;
    border-radius: 14px;
    padding: 0px 6px;
    min-height: 28px;
    max-height: 28px;
    font-size: 11px;
    font-weight: 700;
}
"""

STOP_BTN_ON_STYLE = """
QPushButton {
    background-color: #F43F5E;
    color: #FFFFFF;
    border: 1.5px solid #FDA4AF;
    border-radius: 14px;
    padding: 0px 6px;
    min-height: 28px;
    max-height: 28px;
    font-size: 11px;
    font-weight: 800;
}
QPushButton:hover {
    background-color: #FB7185;
}
"""

STOP_BTN_OFF_STYLE = """
QPushButton {
    background-color: #1C1736;
    color: #524B75;
    border: 1px solid #2A234D;
    border-radius: 14px;
    padding: 0px 6px;
    min-height: 28px;
    max-height: 28px;
    font-size: 11px;
    font-weight: 700;
}
"""

MINI_UTILITY_BTN_STYLE = """
QPushButton {
    background-color: #211B40;
    color: #DDD6FE;
    border: 1px solid #372E66;
    border-radius: 12px;
    padding: 0px 10px;
    min-height: 26px;
    max-height: 26px;
    font-size: 10.5px;
    font-weight: 700;
}
QPushButton:hover {
    background-color: #8B5CF6;
    color: #FFFFFF;
}
"""

GLOBE_BROWSER_BTN_STYLE = """
QPushButton {
    background-color: rgba(45, 212, 191, 0.18);
    border: 1.5px solid rgba(45, 212, 191, 0.65);
    border-radius: 13px;
    min-width: 28px;
    max-width: 28px;
    min-height: 26px;
    max-height: 26px;
    padding: 0px;
}
QPushButton:hover {
    background-color: rgba(45, 212, 191, 0.36);
    border: 1.5px solid #2DD4BF;
}
"""

MINI_REMOVE_BTN_STYLE = """
QPushButton {
    background-color: rgba(244, 63, 94, 0.16);
    color: #FDA4AF;
    border: 1px solid rgba(244, 63, 94, 0.35);
    border-radius: 10px;
    min-width: 20px;
    max-width: 20px;
    min-height: 20px;
    max-height: 20px;
    font-size: 10px;
    font-weight: 800;
}
QPushButton:hover {
    background-color: #F43F5E;
    color: #FFFFFF;
}
"""


def show_dark_message(
    parent,
    title: str,
    text: str,
    icon: QMessageBox.Icon = QMessageBox.Icon.Information,
    buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.Ok,
    default_button: QMessageBox.StandardButton = QMessageBox.StandardButton.NoButton,
) -> QMessageBox.StandardButton:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setWindowIcon(get_app_icon())
    box.setText(text)
    box.setIcon(icon)
    box.setStandardButtons(buttons)
    if default_button != QMessageBox.StandardButton.NoButton:
        box.setDefaultButton(default_button)

    box.setStyleSheet("""
        QMessageBox {
            background-color: #15112B;
            color: #F3F0FF;
        }
        QMessageBox QLabel {
            color: #F3F0FF;
            font-size: 12.5px;
            font-weight: 500;
            background-color: transparent;
        }
        QMessageBox QPushButton {
            background-color: #8B5CF6;
            color: #FFFFFF;
            border: 1px solid #A78BFA;
            border-radius: 14px;
            padding: 5px 18px;
            min-width: 76px;
            min-height: 28px;
            font-size: 12px;
            font-weight: 700;
        }
        QMessageBox QPushButton:hover {
            background-color: #2DD4BF;
            color: #042F2E;
            border: 1px solid #99F6E4;
        }
    """)
    return QMessageBox.StandardButton(box.exec())


class AboutDialog(QDialog):
    """About dialog credited to PesonaCode GitHub 2026."""

    def __init__(self, lan_url: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"About — {APP_NAME}")
        self.setWindowIcon(get_app_icon())
        self.setFixedSize(430, 315)
        self.setStyleSheet("""
            QDialog {
                background-color: #0D0B1A;
                border: 1px solid #2D2554;
            }
            QPushButton#LinkBtn {
                background-color: rgba(45, 212, 191, 0.16);
                color: #2DD4BF;
                border: 1px solid rgba(45, 212, 191, 0.45);
                border-radius: 16px;
                padding: 7px 18px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#LinkBtn:hover {
                background-color: #2DD4BF;
                color: #042F2E;
            }
            QPushButton#CloseModalBtn {
                background-color: #8B5CF6;
                color: #FFFFFF;
                border: none;
                border-radius: 16px;
                padding: 7px 22px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#CloseModalBtn:hover {
                background-color: #A78BFA;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(11)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(create_app_pixmap(56))
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_lbl)

        app_name = QLabel(APP_NAME)
        app_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_name.setStyleSheet("font-size: 15px; font-weight: 800; letter-spacing: 1.2px; color: #FFFFFF;")
        layout.addWidget(app_name)

        credit_lbl = QLabel("Created by PesonaCode • GitHub 2026")
        credit_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        credit_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #2DD4BF;")
        layout.addWidget(credit_lbl)

        desc_lbl = QLabel(
            f"Headless Windows launcher grid (2×5) with native\n"
            f"LAN Web Dashboard active at {lan_url}"
        )
        desc_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_lbl.setStyleSheet("font-size: 11.5px; color: #A59EC9;")
        layout.addWidget(desc_lbl)

        layout.addSpacing(4)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        gh_btn = QPushButton("GitHub • PesonaCode")
        gh_btn.setObjectName("LinkBtn")
        gh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gh_btn.clicked.connect(lambda: webbrowser.open("https://github.com/pesonacode"))
        btn_row.addWidget(gh_btn)

        ok_btn = QPushButton("Close")
        ok_btn.setObjectName("CloseModalBtn")
        ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)

        layout.addLayout(btn_row)


class LogViewerDialog(QDialog):
    """Console log viewer that only streams UI updates while open."""

    def __init__(self, manager: FlaskLauncherManager, project: FlaskProject, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.project = project
        self.setWindowTitle(f"Console Logs — {project.name}")
        self.setWindowIcon(get_app_icon())
        self.setFixedSize(680, 420)
        self.setStyleSheet("""
            QDialog { background-color: #0D0B1A; }
            QPlainTextEdit {
                background-color: #080612;
                color: #EDE9FE;
                border: 1px solid #272047;
                border-radius: 16px;
                padding: 12px;
                font-family: "Consolas", "Cascadia Code", monospace;
                font-size: 12px;
            }
            QPushButton {
                background-color: #211B40;
                color: #F3F0FF;
                border: 1px solid #372E66;
                border-radius: 16px;
                padding: 6px 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #8B5CF6;
                color: #FFFFFF;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel(f"Console Output: {project.name} ({project.py_file})")
        title.setStyleSheet("font-size: 13px; font-weight: 700; color: #2DD4BF;")
        header.addWidget(title)
        header.addStretch()

        clear_btn = QPushButton("Clear Logs")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self._clear)
        header.addWidget(clear_btn)
        layout.addLayout(header)

        self.editor = QPlainTextEdit()
        self.editor.setReadOnly(True)
        self.editor.setPlainText(self.manager.get_logs(project.id))
        layout.addWidget(self.editor)

        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

        self.manager.set_active_log_viewer(project.id)
        self.manager.log_received.connect(self._on_log)
        self._scroll_bottom()

    def done(self, result: int):
        self.manager.set_active_log_viewer(None)
        super().done(result)

    def _on_log(self, pid: str, line: str):
        if pid == self.project.id:
            self.editor.appendPlainText(line)
            self._scroll_bottom()

    def _clear(self):
        self.manager.clear_logs(self.project.id)
        self.editor.clear()

    def _scroll_bottom(self):
        sb = self.editor.verticalScrollBar()
        sb.setValue(sb.maximum())


class LauncherTileWidget(QFrame):
    """Single Launcher Icon Card with clean spacing and Globe Open Browser button."""

    def __init__(self, project: FlaskProject, manager: FlaskLauncherManager, parent=None):
        super().__init__(parent)
        self.project = project
        self.manager = manager
        self.setObjectName("LauncherTile")
        self.setFixedSize(172, 232)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(11, 10, 11, 11)
        layout.setSpacing(7)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(4)

        self.status_pill = QLabel("● STOP")
        top_bar.addWidget(self.status_pill)
        top_bar.addStretch()

        self.del_btn = QPushButton("✕")
        self.del_btn.setStyleSheet(MINI_REMOVE_BTN_STYLE)
        self.del_btn.setToolTip("Remove launcher")
        self.del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.del_btn.clicked.connect(self._confirm_delete)
        top_bar.addWidget(self.del_btn)
        layout.addLayout(top_bar)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(64, 64)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setPixmap(get_launcher_pixmap(project.icon_type, project.icon_value, 64))
        self.icon_label.setToolTip(
            f"Project: {project.name}\nScript: {project.py_file}\nFolder: {project.folder_path}"
        )
        layout.addWidget(self.icon_label, 0, Qt.AlignmentFlag.AlignCenter)

        self.name_label = QLabel()
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setFixedHeight(20)
        self.name_label.setStyleSheet("font-size: 12.5px; font-weight: 800; color: #FFFFFF;")
        metrics = self.name_label.fontMetrics()
        elided_name = metrics.elidedText(project.name, Qt.TextElideMode.ElideRight, 148)
        self.name_label.setText(elided_name)
        self.name_label.setToolTip(f"{project.name} ({project.py_file})")
        layout.addWidget(self.name_label)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)

        self.play_btn = QPushButton("▶ Run")
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.clicked.connect(lambda: self.manager.start_project(self.project.id))
        ctrl_row.addWidget(self.play_btn, 1)

        self.stop_btn = QPushButton("■ Stop")
        self.stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stop_btn.clicked.connect(lambda: self.manager.stop_project(self.project.id))
        ctrl_row.addWidget(self.stop_btn, 1)

        layout.addLayout(ctrl_row)

        util_row = QHBoxLayout()
        util_row.setSpacing(6)

        self.logs_btn = QPushButton("Logs")
        self.logs_btn.setStyleSheet(MINI_UTILITY_BTN_STYLE)
        self.logs_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logs_btn.clicked.connect(self._show_logs)
        util_row.addWidget(self.logs_btn, 1)

        self.browser_btn = QPushButton()
        self.browser_btn.setIcon(create_globe_icon(16, "#2DD4BF"))
        self.browser_btn.setIconSize(QSize(16, 16))
        self.browser_btn.setStyleSheet(GLOBE_BROWSER_BTN_STYLE)
        self.browser_btn.setToolTip("Open in Browser")
        self.browser_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browser_btn.hide()
        self.browser_btn.clicked.connect(self._open_url)
        util_row.addWidget(self.browser_btn, 0)

        layout.addLayout(util_row)
        self.update_status(self.manager.is_running(self.project.id))

    def update_status(self, is_running: bool):
        if is_running:
            self.status_pill.setText("● RUN")
            self.status_pill.setStyleSheet(
                "background-color: rgba(16, 185, 129, 0.22); color: #34D399; "
                "border-radius: 9px; padding: 2px 7px; font-size: 9.5px; font-weight: 800;"
            )
            self.play_btn.setEnabled(False)
            self.play_btn.setStyleSheet(PLAY_BTN_OFF_STYLE)

            self.stop_btn.setEnabled(True)
            self.stop_btn.setStyleSheet(STOP_BTN_ON_STYLE)

            url = self.manager.detected_urls.get(self.project.id)
            if url:
                self.set_url(url)
        else:
            self.status_pill.setText("● STOP")
            self.status_pill.setStyleSheet(
                "background-color: rgba(244, 63, 94, 0.18); color: #FDA4AF; "
                "border-radius: 9px; padding: 2px 7px; font-size: 9.5px; font-weight: 800;"
            )
            self.play_btn.setEnabled(True)
            self.play_btn.setStyleSheet(PLAY_BTN_ON_STYLE)

            self.stop_btn.setEnabled(False)
            self.stop_btn.setStyleSheet(STOP_BTN_OFF_STYLE)

            self.browser_btn.hide()

    def set_url(self, url: str):
        self.browser_btn.setToolTip(f"Open Browser ({url})")
        self.browser_btn.show()

    def _open_url(self):
        url = self.manager.detected_urls.get(self.project.id)
        if url:
            webbrowser.open(url)

    def _show_logs(self):
        dlg = LogViewerDialog(self.manager, self.project, self.window())
        dlg.exec()

    def _confirm_delete(self):
        ans = show_dark_message(
            self.window(),
            "Remove Launcher",
            f"Remove '{self.project.name}' from {APP_NAME}?\n\n"
            "(Original project files on disk will not be deleted.)",
            icon=QMessageBox.Icon.Question,
            buttons=QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            default_button=QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.manager.remove_project(self.project.id)
            main_win = self.window()
            if hasattr(main_win, "refresh_launcher_grid"):
                main_win.refresh_launcher_grid()


class EmptySlotWidget(QFrame):
    """Placeholder slot matching exact LauncherTileWidget dimensions (172x232)."""

    def __init__(self, slot_num: int, parent=None):
        super().__init__(parent)
        self.setObjectName("EmptySlotTile")
        self.setFixedSize(172, 232)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl = QLabel(f"SLOT {slot_num}\nEmpty")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color: #3E3666; font-size: 11px; font-weight: 700;")
        layout.addWidget(lbl)


class PythonFlaskLauncherWindow(QMainWindow):
    """Main Window: PYTHON FLASK LAUNCHER + Native Web Dashboard on Port :5900."""

    def __init__(self):
        super().__init__()
        self.manager = FlaskLauncherManager()
        self.dashboard_server = NativeDashboardServer(self.manager, port=DASHBOARD_PORT)
        self.dashboard_server.start()

        self.tile_widgets: Dict[str, LauncherTileWidget] = {}
        self._drag_pos = QPoint()
        self._tray_notified = False
        self._selected_icon_type = "template"
        self._selected_icon_value = "tpl_python"

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(get_app_icon())
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(964, 786)

        self._build_ui()
        self._setup_tray()
        self._connect_signals()
        self.refresh_launcher_grid()

    def _get_dashboard_url(self) -> str:
        return f"http://{get_local_lan_ip()}:{DASHBOARD_PORT}"

    def _open_dashboard_web(self):
        webbrowser.open(self._get_dashboard_url())

    def _build_ui(self):
        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(10, 10, 10, 10)

        self.container = QFrame()
        self.container.setObjectName("MainContainer")

        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Custom Title Bar ---
        self.title_bar = QFrame()
        self.title_bar.setObjectName("TitleBar")
        self.title_bar.setFixedHeight(52)
        tb_layout = QHBoxLayout(self.title_bar)
        tb_layout.setContentsMargins(18, 0, 14, 0)
        tb_layout.setSpacing(9)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(create_app_pixmap(28))
        tb_layout.addWidget(icon_lbl)

        title_lbl = QLabel(APP_NAME)
        title_lbl.setObjectName("AppTitle")
        tb_layout.addWidget(title_lbl)

        self.active_counter_badge = QLabel(f"0 / {MAX_SLOTS} ACTIVE")
        self.active_counter_badge.setObjectName("AppSubtitleBadge")
        tb_layout.addWidget(self.active_counter_badge)

        tb_layout.addStretch()

        # Dashboard Web Button (Opens http://<LAN-IP>:5900 in browser)
        dash_url = self._get_dashboard_url()
        dashboard_btn = QPushButton("Dashboard")
        dashboard_btn.setObjectName("DashboardBtn")
        dashboard_btn.setIcon(create_globe_icon(14, "#2DD4BF"))
        dashboard_btn.setIconSize(QSize(14, 14))
        dashboard_btn.setToolTip(f"Open Web Dashboard ({dash_url})")
        dashboard_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        dashboard_btn.clicked.connect(self._open_dashboard_web)
        tb_layout.addWidget(dashboard_btn)

        about_btn = QPushButton("About")
        about_btn.setObjectName("AboutBtn")
        about_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        about_btn.clicked.connect(self._show_about)
        tb_layout.addWidget(about_btn)

        tray_btn = QPushButton("▾ Minimize to Tray")
        tray_btn.setObjectName("TrayBtn")
        tray_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        tray_btn.clicked.connect(self.minimize_to_tray)
        tb_layout.addWidget(tray_btn)

        min_btn = QPushButton("—")
        min_btn.setObjectName("WinBtn")
        min_btn.setToolTip("Minimize")
        min_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        min_btn.clicked.connect(self.showMinimized)
        tb_layout.addWidget(min_btn)

        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseBtn")
        close_btn.setToolTip("Hide to System Tray")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.minimize_to_tray)
        tb_layout.addWidget(close_btn)

        main_layout.addWidget(self.title_bar)

        # --- Body ---
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 14, 18, 24)
        body_layout.setSpacing(14)

        # Registration Card
        reg_card = QFrame()
        reg_card.setObjectName("RegisterCard")
        reg_layout = QVBoxLayout(reg_card)
        reg_layout.setContentsMargins(16, 12, 16, 14)
        reg_layout.setSpacing(10)

        reg_header = QLabel("ADD NEW FLASK LAUNCHER (MAX 10 SLOTS • 2 ROWS × 5 ICONS)")
        reg_header.setObjectName("SectionLabel")
        reg_layout.addWidget(reg_header)

        row1 = QHBoxLayout()
        row1.setSpacing(8)

        self.name_input = QLineEdit()
        self.name_input.setObjectName("CapsuleInput")
        self.name_input.setPlaceholderText("Project Name (e.g. Store API)")
        self.name_input.setFixedWidth(235)
        row1.addWidget(self.name_input)

        self.folder_input = QLineEdit()
        self.folder_input.setObjectName("CapsuleInput")
        self.folder_input.setPlaceholderText("Project Folder Path...")
        self.folder_input.textChanged.connect(self._scan_py_files_in_folder)
        row1.addWidget(self.folder_input, 1)

        browse_folder_btn = QPushButton("Browse Folder")
        browse_folder_btn.setObjectName("CapsuleSecondary")
        browse_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_folder_btn.clicked.connect(self._browse_folder)
        row1.addWidget(browse_folder_btn)

        reg_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)

        self.py_combo = QComboBox()
        self.py_combo.setObjectName("CapsuleCombo")
        self.py_combo.setEditable(True)
        self.py_combo.setFixedWidth(210)
        self.py_combo.lineEdit().setPlaceholderText("Entry file (e.g. app.py)")
        row2.addWidget(self.py_combo)

        browse_py_btn = QPushButton(".py File")
        browse_py_btn.setObjectName("CapsuleSecondary")
        browse_py_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_py_btn.clicked.connect(self._browse_py_file)
        row2.addWidget(browse_py_btn)

        icon_lbl = QLabel("Icon:")
        icon_lbl.setStyleSheet("font-size: 11.5px; font-weight: 700; color: #C4B5FD;")
        row2.addWidget(icon_lbl)

        self.tpl_group = QButtonGroup(self)
        self.tpl_group.setExclusive(True)
        self.tpl_buttons: Dict[str, QToolButton] = {}

        for tpl_id, tpl_name in BUILTIN_TEMPLATES:
            btn = QToolButton()
            btn.setCheckable(True)
            btn.setFixedSize(34, 34)
            btn.setIcon(QIcon(render_template_pixmap(tpl_id, 28)))
            btn.setIconSize(QSize(24, 24))
            btn.setToolTip(f"Template: {tpl_name}")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet("""
                QToolButton {
                    background-color: #0B0917;
                    border: 1.5px solid #2D2554;
                    border-radius: 17px;
                }
                QToolButton:hover {
                    border-color: #8B5CF6;
                }
                QToolButton:checked {
                    background-color: rgba(45, 212, 191, 0.22);
                    border: 2px solid #2DD4BF;
                }
            """)
            btn.clicked.connect(lambda checked, tid=tpl_id: self._select_template_icon(tid))
            self.tpl_group.addButton(btn)
            self.tpl_buttons[tpl_id] = btn
            row2.addWidget(btn)

        self.tpl_buttons["tpl_python"].setChecked(True)

        self.custom_icon_btn = QPushButton("Custom Icon")
        self.custom_icon_btn.setObjectName("CapsuleSecondary")
        self.custom_icon_btn.setToolTip("Choose custom PNG/ICO/JPG icon file from disk")
        self.custom_icon_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.custom_icon_btn.clicked.connect(self._browse_custom_icon)
        row2.addWidget(self.custom_icon_btn)

        row2.addStretch()

        self.add_btn = QPushButton("＋  Add Launcher")
        self.add_btn.setObjectName("CapsulePrimary")
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self._handle_add_project)
        row2.addWidget(self.add_btn)

        reg_layout.addLayout(row2)
        body_layout.addWidget(reg_card)

        # Grid Header Bar
        grid_header = QHBoxLayout()
        self.grid_title_lbl = QLabel(
            f"LAUNCHER GRID (0 / {MAX_SLOTS} SLOTS USED)  •  WEB DASHBOARD :{DASHBOARD_PORT}"
        )
        self.grid_title_lbl.setObjectName("SectionLabel")
        grid_header.addWidget(self.grid_title_lbl)
        grid_header.addStretch()

        stop_all_btn = QPushButton("■  Stop All")
        stop_all_btn.setObjectName("CapsuleSecondary")
        stop_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        stop_all_btn.clicked.connect(self.manager.stop_all)
        grid_header.addWidget(stop_all_btn)

        quit_btn = QPushButton("Quit App")
        quit_btn.setObjectName("DeleteCapsuleBtn")
        quit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        quit_btn.clicked.connect(self.quit_application)
        grid_header.addWidget(quit_btn)

        body_layout.addLayout(grid_header)

        # 5 Columns x 2 Rows Launcher Icon Grid Container
        self.grid_wrapper = QWidget()
        self.grid_wrapper.setStyleSheet("background: transparent;")
        self.grid_wrapper.setFixedHeight(480)
        self.grid_layout = QGridLayout(self.grid_wrapper)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setHorizontalSpacing(12)
        self.grid_layout.setVerticalSpacing(16)

        body_layout.addWidget(self.grid_wrapper)
        body_layout.addStretch()
        main_layout.addWidget(body, 1)
        root_layout.addWidget(self.container)
        self.setCentralWidget(root)

    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(get_app_icon(), self)
        self.tray_icon.setToolTip(APP_NAME)

        tray_menu = QMenu()
        tray_menu.setStyleSheet("""
            QMenu {
                background-color: #15112B;
                color: #F3F0FF;
                border: 1px solid #372E66;
                border-radius: 10px;
                padding: 6px;
            }
            QMenu::item {
                padding: 7px 18px;
                border-radius: 8px;
            }
            QMenu::item:selected {
                background-color: #2DD4BF;
                color: #042F2E;
                font-weight: 700;
            }
        """)

        open_action = QAction(f"Open {APP_NAME}", self)
        open_action.triggered.connect(self.restore_from_tray)
        tray_menu.addAction(open_action)

        dash_action = QAction(f"Open Web Dashboard (:{DASHBOARD_PORT})", self)
        dash_action.triggered.connect(self._open_dashboard_web)
        tray_menu.addAction(dash_action)

        stop_all_action = QAction("Stop All Projects", self)
        stop_all_action.triggered.connect(self.manager.stop_all)
        tray_menu.addAction(stop_all_action)

        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        tray_menu.addAction(about_action)

        tray_menu.addSeparator()

        quit_action = QAction("Exit Application", self)
        quit_action.triggered.connect(self.quit_application)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _connect_signals(self):
        self.manager.status_changed.connect(self._on_status_changed)
        self.manager.url_detected.connect(self._on_url_detected)
        self.manager.error_occurred.connect(self._on_error)

    def _show_about(self):
        dlg = AboutDialog(self._get_dashboard_url(), self)
        dlg.exec()

    def _select_template_icon(self, template_id: str):
        self._selected_icon_type = "template"
        self._selected_icon_value = template_id
        self.custom_icon_btn.setText("Custom Icon")
        self.custom_icon_btn.setIcon(QIcon())

    def _browse_custom_icon(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Custom Launcher Icon",
            os.path.expanduser("~"),
            "Image Files (*.png *.ico *.jpg *.jpeg *.webp *.bmp)",
        )
        if file_path:
            icons_dir = os.path.join(get_app_storage_dir(), "custom_icons")
            os.makedirs(icons_dir, exist_ok=True)
            ext = os.path.splitext(file_path)[1].lower() or ".png"
            dest_path = os.path.join(icons_dir, f"icon_{uuid.uuid4().hex[:10]}{ext}")
            try:
                shutil.copy2(file_path, dest_path)
            except Exception:
                dest_path = file_path

            self.tpl_group.setExclusive(False)
            for b in self.tpl_buttons.values():
                b.setChecked(False)
            self.tpl_group.setExclusive(True)

            self._selected_icon_type = "custom"
            self._selected_icon_value = dest_path
            self.custom_icon_btn.setText("Custom ✓")
            self.custom_icon_btn.setIcon(QIcon(get_launcher_pixmap("custom", dest_path, 22)))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 62:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and not self._drag_pos.isNull():
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = QPoint()

    def changeEvent(self, event):
        if event.type() == event.Type.WindowStateChange:
            if self.isMinimized():
                QTimer.singleShot(0, self.minimize_to_tray)
        super().changeEvent(event)

    def minimize_to_tray(self):
        self.hide()
        if not self._tray_notified:
            self.tray_icon.showMessage(
                APP_NAME,
                f"Minimized to System Tray. Web Dashboard remains active at {self._get_dashboard_url()}",
                QSystemTrayIcon.MessageIcon.Information,
                2500,
            )
            self._tray_notified = True

    def restore_from_tray(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _on_tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self.isVisible():
                self.minimize_to_tray()
            else:
                self.restore_from_tray()

    def quit_application(self):
        if self.manager.running_count() > 0:
            self.manager.stop_all()
        self.dashboard_server.shutdown()
        self.tray_icon.hide()
        QApplication.quit()

    def _browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Flask Project Folder")
        if folder:
            self.folder_input.setText(os.path.normpath(folder))
            if not self.name_input.text().strip():
                self.name_input.setText(os.path.basename(folder))

    def _scan_py_files_in_folder(self, folder_path: str):
        folder_path = folder_path.strip()
        if not os.path.isdir(folder_path):
            return
        try:
            py_files = [
                f for f in os.listdir(folder_path)
                if f.lower().endswith(".py") and os.path.isfile(os.path.join(folder_path, f))
            ]
            priority = {"app.py": 0, "run.py": 1, "main.py": 2, "wsgi.py": 3}
            py_files.sort(key=lambda x: (priority.get(x.lower(), 99), x.lower()))

            current_text = self.py_combo.currentText().strip()
            self.py_combo.clear()
            self.py_combo.addItems(py_files)
            if current_text and current_text in py_files:
                self.py_combo.setCurrentText(current_text)
            elif py_files:
                self.py_combo.setCurrentIndex(0)
        except Exception:
            pass

    def _browse_py_file(self):
        start_dir = self.folder_input.text().strip() or os.path.expanduser("~")
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Python Flask File (.py)",
            start_dir,
            "Python Files (*.py)",
        )
        if file_path:
            folder = os.path.dirname(file_path)
            filename = os.path.basename(file_path)
            self.folder_input.setText(os.path.normpath(folder))
            self.py_combo.setCurrentText(filename)
            if not self.name_input.text().strip():
                self.name_input.setText(os.path.basename(folder))

    def _handle_add_project(self):
        if len(self.manager.projects) >= MAX_SLOTS:
            show_dark_message(
                self,
                "Maximum Capacity Reached",
                f"Maximum {MAX_SLOTS} Flask launchers (2 rows × 5 icons) reached.\n"
                "Remove an existing launcher before adding another one.",
                icon=QMessageBox.Icon.Warning,
            )
            return

        name = self.name_input.text().strip()
        folder = self.folder_input.text().strip()
        py_file = self.py_combo.currentText().strip()

        if not name:
            show_dark_message(
                self,
                "Validation",
                "Please enter a Project Name before adding.",
                icon=QMessageBox.Icon.Warning,
            )
            self.name_input.setFocus()
            return
        if not folder or not os.path.isdir(folder):
            show_dark_message(
                self,
                "Validation",
                "Please select a valid Project Folder Path.",
                icon=QMessageBox.Icon.Warning,
            )
            self.folder_input.setFocus()
            return
        if not py_file:
            show_dark_message(
                self,
                "Validation",
                "Please select or enter an entry .py file.",
                icon=QMessageBox.Icon.Warning,
            )
            self.py_combo.setFocus()
            return

        target = py_file if os.path.isabs(py_file) else os.path.join(folder, py_file)
        if not os.path.isfile(target):
            show_dark_message(
                self,
                "File Not Found",
                f"The file '{py_file}' was not found inside:\n{folder}",
                icon=QMessageBox.Icon.Warning,
            )
            return

        created = self.manager.add_project(
            name=name,
            folder_path=folder,
            py_file=py_file,
            icon_type=self._selected_icon_type,
            icon_value=self._selected_icon_value,
        )
        if created:
            self.name_input.clear()
            self.folder_input.clear()
            self.py_combo.clear()
            self._select_template_icon("tpl_python")
            self.tpl_buttons["tpl_python"].setChecked(True)
            self.refresh_launcher_grid()

    def refresh_launcher_grid(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.tile_widgets.clear()

        total = len(self.manager.projects)
        for slot_idx in range(MAX_SLOTS):
            row = slot_idx // GRID_COLUMNS
            col = slot_idx % GRID_COLUMNS
            if slot_idx < total:
                proj = self.manager.projects[slot_idx]
                tile = LauncherTileWidget(proj, self.manager, self)
                self.tile_widgets[proj.id] = tile
                self.grid_layout.addWidget(tile, row, col)
            else:
                empty_tile = EmptySlotWidget(slot_idx + 1, self)
                self.grid_layout.addWidget(empty_tile, row, col)

        self.grid_title_lbl.setText(
            f"LAUNCHER GRID ({total} / {MAX_SLOTS} SLOTS USED)  •  WEB DASHBOARD :{DASHBOARD_PORT}"
        )
        self.add_btn.setEnabled(total < MAX_SLOTS)
        self._update_active_badge()

    def _on_status_changed(self, project_id: str, is_running: bool):
        tile = self.tile_widgets.get(project_id)
        if tile:
            tile.update_status(is_running)
        self._update_active_badge()

    def _on_url_detected(self, project_id: str, url: str):
        tile = self.tile_widgets.get(project_id)
        if tile:
            tile.set_url(url)

    def _on_error(self, project_id: str, message: str):
        show_dark_message(
            self,
            "Execution Error",
            message,
            icon=QMessageBox.Icon.Critical,
        )

    def _update_active_badge(self):
        count = self.manager.running_count()
        self.active_counter_badge.setText(f"{count} / {MAX_SLOTS} ACTIVE")
        self.tray_icon.setToolTip(f"{APP_NAME} ({count}/{MAX_SLOTS} active)")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    guard = SingleInstanceGuard(SINGLE_INSTANCE_KEY)
    if not guard.try_acquire_or_notify():
        sys.exit(0)

    app.setStyleSheet(APP_STYLESHEET)

    window = PythonFlaskLauncherWindow()
    guard.activate_requested.connect(window.restore_from_tray)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
