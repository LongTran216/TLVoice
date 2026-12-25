"""Cheap source advisory. Metadata cannot determine whether pixels contain subtitles."""
import json
from .embedded_subtitles import _run, TEXT_CODECS
from .runtime_diagnostics import require_executable
from .media_integrity import source_signature, source_unchanged


def classify(streams):
    audio=any(s.get('codec_type')=='audio' for s in streams)
    video=any(s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic') for s in streams)
    text=sum(s.get('codec_type')=='subtitle' and s.get('codec_name') in TEXT_CODECS for s in streams)
    bitmap=sum(s.get('codec_type')=='subtitle' and s.get('codec_name') not in TEXT_CODECS for s in streams)
    return dict(audio=audio,video=video,text_streams=text,other_subtitle_streams=bitmap,hard_subtitles='unknown',recommendation='soft' if text else 'asr' if audio else 'ocr' if video else 'none')


def inspect_source(source, *, cancel=None, progress=None):
    sig=source_signature(source)
    raw=_run([require_executable('ffprobe'),'-v','error','-show_entries','stream=codec_type,codec_name:stream_disposition=attached_pic','-of','json',str(source)],cancel,30)
    result=classify(json.loads(raw).get('streams',[]))
    if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
    if progress: progress(1,1,'Đã kiểm tra luồng nguồn')
    return result
