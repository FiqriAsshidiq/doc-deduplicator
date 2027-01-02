import os
import sys
import platform
import subprocess
from pathlib import Path

IS_WINDOWS = platform.system() == "Windows"
IS_LINUX = platform.system() == "Linux"

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
SERVICE_NAME = "doc-deduplicator.service"


def open_path(target_path: Path | str):
    """Membuka file atau folder menggunakan aplikasi bawaan OS (Windows/Linux)."""
    path_str = str(target_path)
    if IS_WINDOWS:
        os.startfile(path_str)
    else:
        subprocess.Popen(["xdg-open", path_str])


def send_notification(title: str, message: str):
    """Mengirim notifikasi desktop pasif sesuai sistem operasi."""
    try:
        if IS_WINDOWS:
            # Menggunakan PowerShell Balloon/Toast bawaan Windows tanpa dependensi wajib
            ps_script = (
                f'[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;'
                f'$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent('
                f'[Windows.UI.Notifications.ToastTemplateType]::ToastText02);'
                f'$textNodes = $template.GetElementsByTagName("text");'
                f'$textNodes.Item(0).AppendChild($template.CreateTextNode("{title}")) > $null;'
                f'$textNodes.Item(1).AppendChild($template.CreateTextNode("{message}")) > $null;'
                f'$toast = [Windows.UI.Notifications.ToastNotification]::new($template);'
                f'[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Doc-Deduplicator").Show($toast);'
            )
            subprocess.Popen(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        else:
            icon_path = ASSETS_DIR / "icon.png"
            cmd = ["notify-send", title, message]
            if icon_path.exists():
                cmd.extend(["-i", str(icon_path)])
            subprocess.run(cmd, check=False)
    except Exception as e:
        print(f"[Notifikasi] Gagal mengirim notifikasi: {e}")


def _is_windows_watcher_running() -> bool:
    """Mengecek apakah proses background watcher sedang berjalan di Windows."""
    try:
        res = subprocess.run(
            ["wmic", "process", "where", "name='python.exe' or name='pythonw.exe' or name='DocDeduplicatorService.exe'", "get", "CommandLine"],
            capture_output=True, text=True
        )
        output = res.stdout.lower()
        return "main.py" in output or "docdeduplicatorservice.exe" in output
    except Exception:
        return False


def get_service_status() -> tuple[bool, str]:
    """Mengembalikan (is_active, label_status) untuk ditampilkan di Dashboard."""
    if IS_WINDOWS:
        if _is_windows_watcher_running():
            return True, "active"
        return False, "inactive"
    else:
        res = subprocess.run(
            ["systemctl", "--user", "is-active", SERVICE_NAME],
            capture_output=True, text=True
        )
        status = res.stdout.strip()
        return (status == "active"), status


def control_service(action: str):
    """Menjalankan start / stop / restart layanan background di Linux maupun Windows."""
    if IS_WINDOWS:
        if action in ("stop", "restart"):
            subprocess.run(
                ["wmic", "process", "where", "CommandLine like '%main.py%' or name='DocDeduplicatorService.exe'", "call", "terminate"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        if action in ("start", "restart"):
            service_exe = BASE_DIR / "DocDeduplicatorService.exe"
            if service_exe.exists():
                subprocess.Popen([str(service_exe)], creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                exe = str(pythonw) if pythonw.exists() else sys.executable
                subprocess.Popen(
                    [exe, str(BASE_DIR / "main.py")],
                    cwd=str(BASE_DIR),
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
    else:
        subprocess.run(["systemctl", "--user", action, SERVICE_NAME], check=False)


def set_window_icon(root):
    """Memasang ikon aplikasi pada jendela Tkinter (Dashboard & Pop-Up)."""
    try:
        if IS_WINDOWS and (ASSETS_DIR / "icon.ico").exists():
            root.iconbitmap(str(ASSETS_DIR / "icon.ico"))
        elif (ASSETS_DIR / "icon.png").exists():
            import tkinter as tk
            icon_img = tk.PhotoImage(file=str(ASSETS_DIR / "icon.png"))
            root.iconphoto(True, icon_img)
            root._icon_ref = icon_img  # Simpan referensi agar tidak dihapus garbage collector
    except Exception:
        pass
