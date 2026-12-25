from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
import secrets
import uuid

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import uvicorn

from . import __version__
from .config import API_HOST, API_PORT, DATA_DIR, EXPORT_DIR, VOICE_DIR
from .db import init_db, list_voices
from .gui_task_runtime import TaskBusy, gui_task_scope
from .pipeline import synthesize_long
from .service import register_voice

logger = logging.getLogger(__name__)
_LOCAL_HOSTS = {'127.0.0.1', 'localhost', '::1'}


def _is_remote_bind() -> bool:
    return os.getenv('VNVOICE_API_HOST', API_HOST) not in _LOCAL_HOSTS


def _allowed_reference_roots() -> list[Path]:
    roots = [VOICE_DIR.resolve(), DATA_DIR.resolve()]
    extra = os.getenv('VNVOICE_API_ALLOWED_DIRS', '').strip()
    if extra:
        for raw in extra.split(os.pathsep):
            if raw.strip():
                roots.append(Path(raw.strip()).expanduser().resolve())
    return roots


def _validate_reference_path(reference_audio: str) -> str:
    value = (reference_audio or '').strip()
    if not value:
        return ''
    candidate = Path(value).expanduser().resolve()
    if _is_remote_bind():
        if not any(candidate == root or root in candidate.parents for root in _allowed_reference_roots()):
            raise HTTPException(
                status_code=403,
                detail='Đường dẫn reference_audio nằm ngoài thư mục được phép khi mở API qua mạng.',
            )
    return str(candidate)


def _cleanup_file(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning('Không thể dọn file API tạm: %s', path)


def require_key(x_api_key: str | None = Header(default=None)):
    configured = os.getenv('VNVOICE_API_KEY', '').strip()
    if configured and not secrets.compare_digest(x_api_key or '', configured):
        raise HTTPException(status_code=401, detail='API key không hợp lệ.')
    if not configured and _is_remote_bind():
        raise HTTPException(status_code=503, detail='Cần đặt VNVOICE_API_KEY khi mở API ra mạng.')


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    from .library_transaction import recover_voice_transactions
    recover_voice_transactions()
    yield


app = FastAPI(title="VNVoice Local API", version=__version__, lifespan=lifespan)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500000)
    voice: str = ""
    reference_audio: str = ""


class VoiceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    reference_audio: str
    notes: str = ""


@app.get("/health")
def health():
    return {"status": "ok", "app": "VNVoice", "version": __version__, "engine": "VieNeu-TTS ONNX/CPU"}


@app.get("/v1/voices")
def voices(_: None = Depends(require_key)):
    return list_voices()


@app.post("/v1/voices")
def create_voice(req: VoiceRequest, _: None = Depends(require_key)):
    ref_path = _validate_reference_path(req.reference_audio)
    try:
        with gui_task_scope("api_voice", DATA_DIR):
            path = register_voice(req.name, ref_path, req.notes)
        return {"name": req.name, "reference_path": path}
    except TaskBusy as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:
        logger.exception("API /v1/voices failed")
        raise HTTPException(500, "Không thể đăng ký giọng nói.") from exc


@app.post("/v1/tts")
def tts(req: TTSRequest, background_tasks: BackgroundTasks, _: None = Depends(require_key)):
    ref_path = _validate_reference_path(req.reference_audio)
    out = EXPORT_DIR / f"api_{uuid.uuid4().hex}.wav"
    try:
        with gui_task_scope("api_tts", DATA_DIR):
            synthesize_long(req.text, str(out), req.voice, ref_path)
        background_tasks.add_task(_cleanup_file, out)
        return FileResponse(out, media_type="audio/wav", filename="vnvoice.wav")
    except TaskBusy as exc:
        _cleanup_file(out)
        raise HTTPException(409, str(exc)) from exc
    except (ValueError, FileNotFoundError) as exc:
        _cleanup_file(out)
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        _cleanup_file(out)
        logger.exception("API /v1/tts failed")
        raise HTTPException(500, "Tổng hợp âm thanh thất bại.") from exc


def run():
    init_db()
    uvicorn.run(app, host=API_HOST, port=API_PORT)
