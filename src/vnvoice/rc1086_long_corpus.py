"""Additional RC1086 release-evidence gate; generic short benchmarks unchanged."""
MIN_LONG_MS=15*60*1000

def verify_long_corpus(manifest, preflight, *, video_probe=None):
    """Require real long VI/ZH video and a declared human-checked original SRT.
    This does not independently authenticate reference quality.
    """
    if video_probe is None:
        video_probe=has_video_and_audio
    issues=[];qualified={'vi':[], 'zh':[]}
    if not isinstance(manifest,dict) or not isinstance(preflight,dict):
        return dict(status='blocked',issues=['Invalid manifest/preflight'],qualified=qualified)
    rows={r['id']:r for r in preflight.get('clips',[]) if isinstance(r,dict) and 'id' in r}
    defaults=manifest.get('defaults',{})
    for clip in manifest.get('clips',[]):
        name=clip.get('id');row=rows.get(name,{})
        flags=dict(defaults,**clip.get('options',{}))
        lang=flags.get('language')
        if lang not in qualified:continue
        if row.get('duration_ms',0)<MIN_LONG_MS:continue
        if flags.get('method','asr') not in ('asr','hybrid'):
            issues.append(f'{name}: must exercise speech recognition');continue
        if clip.get('reference_verified') is not True or not isinstance(clip.get('reference_origin'),str) or not clip['reference_origin'].strip():
            issues.append(f'{name}: declare human-checked original-language reference and origin');continue
        if not str(clip.get('source','')).strip():
            issues.append(f'{name}: missing source');continue
        try:
            if not video_probe(clip['source']):raise ValueError('missing video or audio stream')
        except (OSError,ValueError,RuntimeError) as exc:
            issues.append(f'{name}: {exc}');continue
        qualified[lang].append(name)
    for lang,clips in qualified.items():
        if not clips:issues.append(f'{lang}: no qualifying video >= 15 minutes')
    return dict(status='blocked' if issues else 'ready_for_review',issues=issues,qualified=qualified,
                minimum_duration_ms=MIN_LONG_MS,scope='Manifest declaration and actual stream/length only; not verified transcription quality.')

def has_video_and_audio(path):
    import json,subprocess
    from .runtime_diagnostics import require_executable
    try:
        p=subprocess.run([require_executable('ffprobe'),'-v','error','-show_entries','stream=codec_type:stream_disposition=attached_pic','-of','json',str(path)],check=True,capture_output=True,text=True,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        rows=json.loads(p.stdout).get('streams',[])
        return any(s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic') for s in rows) and any(s.get('codec_type')=='audio' for s in rows)
    except (subprocess.SubprocessError,ValueError,KeyError,TypeError) as exc:
        raise ValueError('Cannot verify video/audio streams') from exc
