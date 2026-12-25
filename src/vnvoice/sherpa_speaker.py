"""Offline full-audio diarization using local ONNX models only."""
from pathlib import Path
import json
import math
import os
from .speaker_progress import write_progress
from .resource_runtime import cpu_budget


def model_files(root):
    return tuple(Path(root) / name for name in ('segmentation.onnx', 'embedding.onnx'))


def run(request):
    import sherpa_onnx as s
    import soundfile as sf
    import numpy as np
    seg, emb = model_files(request['model_dir'])
    for path in (seg, emb):
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f'Thiếu model ONNX: {path}. Xem docs/SHERPA.md')
    count = int(request.get('num_speakers', 0))
    if not 0 <= count <= 12:
        raise ValueError('Số người nói phải từ 0 đến 12')
    threads = min(cpu_budget(4), max(1, int(request.get('cpu_threads', 4))))
    # FFmpeg produces mono WAV; avoid a second full-length allocation.
    mono, sr = sf.read(request['wav'], dtype='float32', always_2d=False)
    if mono.ndim > 1:
        mono = mono.mean(axis=1)
    mono = np.ascontiguousarray(mono)
    def analyze(threshold, clusters):
        config = s.OfflineSpeakerDiarizationConfig(
            segmentation=s.OfflineSpeakerSegmentationModelConfig(
                pyannote=s.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(seg)),
                num_threads=threads, provider='cpu'),
            embedding=s.SpeakerEmbeddingExtractorConfig(model=str(emb), num_threads=threads, provider='cpu'),
            clustering=s.FastClusteringConfig(num_clusters=clusters, threshold=threshold),
            min_duration_on=0.3, min_duration_off=0.5)
        if not config.validate(): raise RuntimeError('Cấu hình Sherpa ONNX không hợp lệ')
        engine = s.OfflineSpeakerDiarization(config)
        if sr != engine.sample_rate: raise ValueError(f'Sample rate không hợp lệ: {sr}')
        return list(engine.process(mono).sort_by_start_time())
    write_progress(request.get('progress'), 10, 100, 'Sherpa ONNX: phân tích toàn bộ audio')
    result = analyze(0.5, count or -1)
    turns = []
    mapping = {}
    for item in sorted(result, key=lambda x: (x.start, x.end)):
        if not (math.isfinite(item.start) and math.isfinite(item.end)):
            continue
        a, b = max(0, round(item.start*1000)), min(round(len(mono)*1000/sr), round(item.end*1000))
        if b <= a: continue
        label = mapping.setdefault(item.speaker, f'Speaker {len(mapping)+1}')
        turns.append([a,b,label,None])
    if not turns: raise RuntimeError('Sherpa không phát hiện lượt nói')
    # Refinement and optional splitting use the same primary embedding model.
    # Keep it lazy and scoped to this worker, releasing the secondary before split.
    from .speaker_embedding_cache import EmbeddingCache
    cache_root = request.get('refinement_cache_dir')
    primary = None

    def make_extractor(path):
        extractor = s.SpeakerEmbeddingExtractor(s.SpeakerEmbeddingExtractorConfig(
            model=str(path), num_threads=threads, provider='cpu'))
        def extract(x):
            stream = extractor.create_stream()
            stream.accept_waveform(sample_rate=sr, waveform=x)
            stream.input_finished()
            return extractor.compute(stream) if extractor.is_ready(stream) else None
        return extract

    def primary_extractor():
        nonlocal primary
        if primary is None:
            primary = EmbeddingCache(cache_root, emb, sr, threads, make_extractor)
        return primary

    merged = split = 0
    try:
        if not count and 2 <= len(mapping) <= 24:
            from .speaker_refinement import refine, sample_regions
            regions = sample_regions(turns, sr, len(mono), 4, 8)
            if len(regions) >= 2:
                write_progress(request.get('progress'), 85, 100, 'Sherpa ONNX: đối chiếu mẫu giọng')
                extract = primary_extractor()
                secondary = Path(request['model_dir']) / 'embedding_verify.onnx'
                if secondary.is_file():
                    write_progress(request.get('progress'), 85, 100, 'Sherpa: đối chứng hai model embedding')
                verify = None
                def lazy_verify(x):
                    nonlocal verify
                    if verify is None:
                        verify = EmbeddingCache(cache_root, secondary, sr, threads, make_extractor)
                    return verify(x)
                try:
                    turns, merged = refine(turns, mono, sr, extract, secondary_extract=lazy_verify if secondary.is_file() else None, regions=regions, sample_limit=4)
                finally:
                    if verify is not None:
                        verify.close()

        if not count and os.environ.get('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT') == '1':
            from .speaker_refinement import split_mixed_clusters
            write_progress(request.get('progress'), 95, 100, 'Sherpa: kiểm tra cụm giọng bị trộn (thử nghiệm)')
            turns, split = split_mixed_clusters(turns, mono, sr, primary_extractor())
    finally:
        if primary is not None:
            primary.close()
    group_count = len({t[2] for t in turns})
    output = Path(request['output']); temp = output.with_suffix('.tmp')
    temp.write_text(json.dumps({'turns':turns}, ensure_ascii=False), encoding='utf-8'); temp.replace(output)
    message = f'Đã phân vai: {group_count} nhóm giọng'
    if split: message += f' · Tách {split} nhóm thử nghiệm'
    if merged: message += f' · Đã gộp {merged} nhóm theo embedding'
    if not count and group_count > 12:
        message += ' · Cần kiểm tra số nhóm'
    write_progress(request.get('progress'), 100, 100, message)
