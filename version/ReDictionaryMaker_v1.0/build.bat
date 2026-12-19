@echo off
rem ============================================================
rem  Build Re Dictionary Maker into a single .exe (PyInstaller)
rem ============================================================
setlocal
set ICON=
set DATA=
if exist icon.ico set ICON=--icon icon.ico
if exist icon.ico set DATA=%DATA% --add-data "icon.ico;."
if exist logo.png set DATA=%DATA% --add-data "logo.png;."
py -m PyInstaller --noconfirm --onefile --windowed --name ReDictionaryMaker_v1 %ICON% %DATA% ^
  --hidden-import PIL.ImageTk --hidden-import PIL._tkinter_finder run.py
echo.
echo dist\ReDictionaryMaker_v1.exe has been created.
echo dictionary.db and system.config will be created in the same folder as the .exe.
pause