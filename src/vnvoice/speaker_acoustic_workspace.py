"""GUI-independent bridge from live project to acoustic review. Read-only."""
from pathlib import Path
from tempfile import TemporaryDirectory


def valid_anchor_identity(name):
    from .speaker_director_pro import voice_group
    from .speech_timing import retry_rows
    return bool(name.strip() and not retry_rows([name]) and not voice_group(name) and name.strip().casefold() not in {'nam','nữ','male','female','unknown'})


def build_anchors(report, selections):
    rows = {r['row']: r for r in report['rows']}
    result = []
    seen = set()
    counts = {}
    for row, name in selections:
        name = name.strip()
        if type(row) is not int or row not in rows or row in seen or not valid_anchor_identity(name):
            raise ValueError('Mẫu phải có danh tính riêng, số câu hợp lệ và không trùng.')
        r = rows[row]
        if r['end_ms'] - r['start_ms'] < 1000:
            raise ValueError('Mẫu giọng cần dài ít nhất 1 giây.')
        seen.add(row)
        counts[name] = counts.get(name, 0) + 1
        result.append({**{k:r[k] for k in ('row','text','start_ms','end_ms')}, 'identity':name})
    if len(counts)<2 or any(not 2<=n<=4 for n in counts.values()):
        raise ValueError('Cần ít nhất 2 danh tính, mỗi danh tính 2–4 mẫu độc lập.')
    return result


def review_project_audio(source, signature, report, review, anchors, *, budget=64, cancel=None, progress=None, selected_rows=(), pcm_checkpoint_dir=None):
    from .media_integrity import source_signature
    from .decoded_audio_cache import prepare_audio
    from .speaker_acoustic_fusion import propose
    from .speaker_quality_cache import QualityCache
    from .speaker_embedding_cache import EmbeddingCache, refinement_cache_root
    from .sherpa_models import model_root
    from .resource_runtime import cpu_budget, model_scope
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy đối chứng giọng')
        if source_signature(source)!=signature: raise ValueError('Nguồn đã thay đổi.')
    check()
    if not review.get('suggestions') and not selected_rows: return {'calls':0,'targets':0,'results':[]}
    with model_scope(release_tts=True, cancel=cancel, task="speaker_acoustic_review"):
        model=model_root()/'embedding.onnx'
        if not model.is_file(): raise FileNotFoundError(model)
        threads=cpu_budget(4)
        def factory(path):
            import sherpa_onnx as s
            engine=s.SpeakerEmbeddingExtractor(s.SpeakerEmbeddingExtractorConfig(model=str(path),num_threads=threads,provider='cpu'))
            def extract(x):
                stream=engine.create_stream();stream.accept_waveform(sample_rate=16000,waveform=x);stream.input_finished()
                return engine.compute(stream) if engine.is_ready(stream) else None
            return extract
        with TemporaryDirectory(prefix='vnvoice_acoustic_') as folder:
            wav=Path(folder)/'source.wav'
            if progress: progress(0,3,'Trích xuất âm thanh nguồn')
            diagnostics=prepare_audio(source,wav,checkpoint_dir=pcm_checkpoint_dir,cancel=cancel)
            if diagnostics.get('recovered'): raise ValueError('Nguồn AAC đã phục hồi; cần xác minh timecode trước khi đối chứng.')
            check()
            cache=EmbeddingCache(refinement_cache_root(),model,16000,threads,factory)
            try:
                from .acoustic_runtime import wav_window_reader
                with wav_window_reader(wav, cancel) as read:
                    if progress: progress(1,3,'Đối chứng embedding')
                    from .speaker_speech_quality import LazySpeechGate
                    result=propose(report,review,anchors,read,cache,budget=budget,cancel=cancel,selected_rows=selected_rows,quality_cache=QualityCache.default(),speech_gate=LazySpeechGate(cancel))
                check()
                if progress: progress(3,3,'Đã hoàn tất đối chứng')
                return result
            finally: cache.close()
