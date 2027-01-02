@echo off
set "TARGET=%~dp0dist\DocDeduplicator_Windows\DocDeduplicatorService.exe"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DocDeduplicatorService.lnk"

if not exist "%TARGET%" (
    echo [Error] File DocDeduplicatorService.exe belum ditemukan. Jalankan build_windows.bat terlebih dahulu!
    pause
    exit /b 1
)

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP%'); $s.TargetPath = '%TARGET%'; $s.WorkingDirectory = '%~dp0dist\DocDeduplicator_Windows'; $s.Save()"

echo Berhasil mendaftarkan Doc-Deduplicator ke Auto-Start Windows!
start "" "%TARGET%"
echo Layanan latar belakang sudah dinyalakan sekarang.
pause
