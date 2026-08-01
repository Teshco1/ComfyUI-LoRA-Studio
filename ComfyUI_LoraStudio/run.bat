@echo off
title ComfyUI LoRA Asset Manager
:: Proje dizinine git (Dosyanın bulunduğu klasörü baz alır)
cd /d "%~dp0"

:: Uygulamayı çalıştır
python app.py

:: Program bittiğinde hemen kapanmaması için bekleme komutu
pause