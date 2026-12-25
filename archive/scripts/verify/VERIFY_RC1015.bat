@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1015_local_translation.py tests/test_rc160_contextual_translation.py tests/test_rc93_smart_translation.py tests/test_rc1005_context.py tests/test_rc84_region.py tests/test_rc752_semantic_translation.py tests/test_rc106_batch_translation.py tests/test_rc503_translation_voice.py tests/test_translation52.py tests/test_gemini53.py tests/test_v62_export_translation.py tests/test_rc491_shared_qwen_resources.py tests/test_rc492_model_identity.py tests/test_rc494_lazy_story_ai.py tests/test_rc1014_narrative_continuity.py
exit /b %errorlevel%
