"""Opt-in isolated FP32/INT8 comparison. Never changes production precision."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from statistics import median
from time import perf_counter
from importlib.metadata import version

from .engine import VieNeuEngine
from .tts_benchmark import TEXT_SUITE


def vnni_support(features=None):
    """Conservative OS-aware NumPy dispatch capability, not CPU marketing name.

    Older NumPy builds may not expose AVX-VNNI: fail closed in that case.
    """
    if features is None:
        try:
            from numpy._core._multiarray_umath import __cpu_features__ as features
        except ImportError:
            try:
                from numpy.core._multiarray_umath import __cpu_features__ as features
            except ImportError:
                features = {}
    return any(features.get(key) is True for key in ('AVX512VNNI', 'AVXVNNI', 'AVX_VNNI'))


class ComparisonEngine(VieNeuEngine):
    def __init__(self, precision):
        if precision not in ('fp32', 'int8'):
            raise ValueError('Invalid precision')
        if version('vieneu') != '3.8.5':
            raise RuntimeError('Requires audited VieNeu 3.8.5')
        if precision == 'int8' and not vnni_support():
            raise RuntimeError('VNNI not confirmed; INT8 blocked')
        super().__init__(reference_reuse=False, use_calibration=False)
        self.precision = precision

    def _create_sdk(self, threads):
        from vieneu import Vieneu
        return Vieneu(mode='v3turbo', backend='onnx', device='cpu', threads=threads,
                      precision=self.precision)


def peak_rss_bytes():
    import psutil
    info = psutil.Process().memory_info()
    if hasattr(info, 'peak_wset'):
        return int(info.peak_wset)
    try:
        import resource
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * (1 if sys.platform == 'darwin' else 1024)
    except (ImportError, AttributeError):
        return None


def audio_stats(path):
    import soundfile as sf
    import numpy as np
    count = quiet = clipped = 0
    energy = 0.0
    with sf.SoundFile(str(path)) as f:
        rate, frames = f.samplerate, f.frames
        for block in f.blocks(blocksize=65536, dtype='float32'):
            if not np.isfinite(block).all():
                raise ValueError('Nonfinite output')
            count += block.size
            quiet += int(np.count_nonzero(np.abs(block) < .001))
            clipped += int(np.count_nonzero(np.abs(block) >= .999))
            energy += float(np.sum(block.astype('float64') ** 2))
    if not count or not rate or not frames:
        raise ValueError('Empty audio')
    return dict(audio_seconds=frames/rate, sample_rate=rate, quiet_fraction=quiet/count,
                clipped_fraction=clipped/count, rms=math.sqrt(energy/count))


def worker(precision, root, threads, repeats, voice=None, reference=None):
    from .resource_runtime import set_performance_profile, task_cpu_ceiling, MODEL_LOCK
    from . import tts_idle
    engine = ComparisonEngine(precision)
    set_performance_profile('performance')
    rows = []
    try:
        with task_cpu_ceiling(threads):
            warm = root/'warmup.wav'
            engine.synthesize('Khởi động bộ tạo giọng.', str(warm), voice=voice, reference_audio=reference)
            warm.unlink()
            for repeat in range(repeats):
                for case, text in enumerate(TEXT_SUITE):
                    path = root/f'{repeat+1:02d}_{case+1:02d}.wav'
                    before = engine.performance_status()
                    start = perf_counter()
                    engine.synthesize(text, str(path), voice=voice, reference_audio=reference)
                    elapsed = perf_counter()-start
                    after = engine.performance_status()
                    stats = audio_stats(path)
                    rows.append(dict(stats, repeat=repeat, case=case, file=path.name,
                                     seconds=elapsed, rtf=elapsed/stats['audio_seconds'],
                                     threads=after['cpu_threads'], loads=after['loads']-before['loads']))
        result = dict(precision=precision, rows=rows, peak_rss_bytes=peak_rss_bytes(),
                      median_rtf=median(r['rtf'] for r in rows), warmup=True)
        (root/'metrics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    finally:
        with MODEL_LOCK:
            tts_idle.release(engine)


def compare(fp32, int8):
    """Reject incomplete or inconsistent timing evidence; never promote precision."""
    a, b = fp32['rows'], int8['rows']
    keys = lambda rows: [(r['repeat'], r['case']) for r in rows]
    def positive(x):
        return type(x) in (int, float) and math.isfinite(x) and x > 0
    def valid_row(r):
        return (type(r['threads']) is int and r['threads'] > 0
                and type(r['loads']) is int and r['loads'] == 0
                and positive(r['seconds']) and positive(r['rtf'])
                and ('audio_seconds' not in r or (positive(r['audio_seconds'])
                     and math.isclose(r['rtf'], r['seconds']/r['audio_seconds'], rel_tol=1e-6))))
    valid = (bool(a) and keys(a)==keys(b) and len(set(keys(a)))==len(a)
             and all(valid_row(r) for r in a+b)
             and len({r['threads'] for r in a+b})==1)
    # Derive summaries from paired rows, not potentially stale report metadata.
    signal_pairs = []
    for x, y in zip(a,b) if valid else ():
        fields = ('audio_seconds', 'rms', 'quiet_fraction', 'clipped_fraction')
        if all(k in r for r in (x,y) for k in fields):
            if not all(type(r[k]) in (int,float) and math.isfinite(r[k]) and r[k]>=0
                       for r in (x,y) for k in fields):
                valid = False
                break
            signal_pairs.append(dict(repeat=x['repeat'], case=x['case'],
                duration_ratio=y['audio_seconds']/x['audio_seconds'],
                rms_delta=y['rms']-x['rms'], quiet_delta=y['quiet_fraction']-x['quiet_fraction'],
                clipping_delta=y['clipped_fraction']-x['clipped_fraction'],
                silent_output=any(r['rms'] == 0 for r in (x,y))))
    return dict(comparable=bool(valid), speed_ratio=sum(r['seconds'] for r in a)/sum(r['seconds'] for r in b) if valid else None,
                rtf_ratio=median(r['rtf'] for r in a)/median(r['rtf'] for r in b) if valid else None,
                signal_pairs=signal_pairs if valid else [],
                silent_pairs=sum(p['silent_output'] for p in signal_pairs) if valid else None,
                quality_approved=False, production_changed=False,
                note='Signal metrics are diagnostics only; listen to paired WAVs and verify text. No automatic promotion.')


def verify_pairs(root, reports, reviewer=None):
    """Review both precisions in one ASR session after TTS workers exit.

    No automatic promotion: ASR is not a listening test.
    """
    from .speech_verification import review_chunks, valid_retry_result
    reviewer = reviewer or review_chunks
    if len(reports) != 2 or not reports[0]['rows']:
        raise ValueError('Unpaired comparison')
    keys = [[(r['repeat'], r['case']) for r in report['rows']] for report in reports]
    if keys[0] != keys[1] or len(set(keys[0])) != len(keys[0]):
        raise ValueError('Unpaired or duplicate comparison cases')
    paths, texts = [], []
    for precision, report in zip(('fp32', 'int8'), reports):
        for row in report['rows']:
            case, repeat = row['case'], row['repeat']
            if not isinstance(case, int) or not 0 <= case < len(TEXT_SUITE) or not isinstance(repeat, int) or repeat < 0:
                raise ValueError('Invalid benchmark case')
            name = f'{repeat+1:02d}_{case+1:02d}.wav'
            if row['file'] != name:
                raise ValueError('Unexpected benchmark WAV name')
            paths.append(str(root/precision/name))
            texts.append(TEXT_SUITE[case])
    result = reviewer(texts, paths)
    rows = result['chunks']
    if len(rows) != len(paths) or any(not valid_retry_result(row, i+1) or row.get('expected') != texts[i] for i,row in enumerate(rows)):
        raise ValueError('Invalid ASR comparison report')
    n = len(reports[0]['rows'])
    if n == 0 or len(rows) != 2*n:
        raise ValueError('Unpaired comparison')
    pairs = []
    for i,(a,b) in enumerate(zip(rows[:n], rows[n:])):
        pairs.append(dict(case=reports[0]['rows'][i]['case'], repeat=reports[0]['rows'][i]['repeat'],
                          fp32=a, int8=b, cer_delta=b['cer']-a['cer']))
    return dict(model=result['model'], pairs=pairs,
                fp32_mean_cer=sum(p['fp32']['cer'] for p in pairs)/n,
                int8_mean_cer=sum(p['int8']['cer'] for p in pairs)/n,
                int8_worse_pairs=sum(p['cer_delta']>0 for p in pairs),
                inference_calls=result.get('inference_calls'),
                quality_approved=False, note='ASR disagreement only; listening remains required.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--threads', type=int, choices=range(1,9), default=4)
    p.add_argument('--repeats', type=int, choices=range(2,11), default=3)
    p.add_argument('--verify-asr', action='store_true', help='Review paired WAVs with installed offline Whisper after both TTS workers exit')
    p.add_argument('--voice')
    p.add_argument('--reference', type=Path)
    p.add_argument('--worker', choices=('fp32','int8'), help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.reference and not a.reference.is_file():
        p.error('Reference file not found')
    if a.voice and a.reference:
        p.error('Choose preset or reference, not both')
    if not vnni_support():
        p.error('VNNI not confirmed by NumPy CPU dispatch; comparison blocked. FP32 remains unchanged.')
    if version('vieneu') != '3.8.5':
        p.error('Requires VieNeu 3.8.5')
    os.environ['HF_HUB_OFFLINE'] = '1'
    if a.worker:
        worker(a.worker, a.output, a.threads, a.repeats, a.voice, str(a.reference.resolve()) if a.reference else None)
        return
    root = a.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    (root/'texts.json').write_text(json.dumps(TEXT_SUITE, ensure_ascii=False, indent=2), encoding='utf8')
    from .voice_reference_quality import reference_signature, reference_unchanged
    stamp = reference_signature(a.reference) if a.reference else None
    reports = []
    for precision in ('fp32','int8'):
        folder = root/precision
        folder.mkdir()
        cmd = [sys.executable,'-m','vnvoice.tts_precision_benchmark','--worker',precision,'--output',str(folder),
               '--threads',str(a.threads),'--repeats',str(a.repeats)]
        if a.voice: cmd += ['--voice',a.voice]
        if a.reference: cmd += ['--reference',str(a.reference.resolve())]
        subprocess.run(cmd, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if a.reference and not reference_unchanged(a.reference, stamp):
            raise RuntimeError('Reference changed during precision comparison')
        reports.append(json.loads((folder/'metrics.json').read_text(encoding='utf8')))
    report = dict(fp32=reports[0],int8=reports[1],comparison=compare(*reports))
    (root/'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2),encoding='utf8')
    if a.verify_asr:
        if not report['comparison']['comparable']:
            raise RuntimeError('Timing comparison invalid; ASR comparison skipped')
        report['asr_review'] = verify_pairs(root, reports)
        (root/'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2),encoding='utf8')
    print(json.dumps(report['comparison'],ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
