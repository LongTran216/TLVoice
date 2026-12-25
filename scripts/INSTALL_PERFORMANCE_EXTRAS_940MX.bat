@echo off
setlocal
cd /d "%~dp0\.."
echo ================================================
echo VNVoice - Optional ASR / OCR / TTS runtimes
echo ================================================
echo This installs optional packages; it does not download AI models.
echo ASR: faster-whisper + CTranslate2
echo OCR: OpenCV + Pillow + pytesseract
echo TTS: VieNeu runtime
choice /C YN /N /M "Install these optional runtimes now? [Y/N] "
if errorlevel 2 exit /b 0
uv sync --extra subtitle_offline --extra ocr --extra tts_vieneu
if errorlevel 1 (
  echo.
  echo Optional runtime installation failed. Review the uv error above.
  exit /b 1
)
echo.
echo Optional runtimes installed. AI model files are not downloaded by this script.
pause
endlocal
