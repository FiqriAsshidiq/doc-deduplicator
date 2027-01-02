@echo off
echo ====================================================
echo   Memulai Build Doc-Deduplicator untuk Windows (.exe)
echo ====================================================

python -m venv venv_win
call venv_win\Scripts\activate.bat

pip install --upgrade pip
pip install -r requirements.txt pyinstaller pillow

echo.
echo [1/2] Membangun DocDeduplicatorService.exe (Background Service)...
pyinstaller --noconfirm --onefile --noconsole ^
    --name "DocDeduplicatorService" ^
    --icon "assets\icon.ico" ^
    --add-data "assets;assets" ^
    main.py

echo.
echo [2/2] Membangun DocDeduplicatorDashboard.exe (Dashboard GUI)...
pyinstaller --noconfirm --onefile --noconsole ^
    --name "DocDeduplicatorDashboard" ^
    --icon "assets\icon.ico" ^
    --add-data "assets;assets" ^
    dashboard.py

echo.
echo Menyusun paket rilis di folder dist\DocDeduplicator_Windows ...
mkdir dist\DocDeduplicator_Windows\assets 2>nul
move /Y dist\DocDeduplicatorService.exe dist\DocDeduplicator_Windows\ >nul
move /Y dist\DocDeduplicatorDashboard.exe dist\DocDeduplicator_Windows\ >nul
copy /Y assets\icon.ico dist\DocDeduplicator_Windows\assets\ >nul
copy /Y assets\icon.png dist\DocDeduplicator_Windows\assets\ >nul

echo.
echo ====================================================
echo   BUILD SELESAI!
echo   Hasil siap pakai ada di: dist\DocDeduplicator_Windows\
echo ====================================================
pause
