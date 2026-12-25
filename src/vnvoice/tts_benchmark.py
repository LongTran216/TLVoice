"""Explicit local cold/warm VieNeu benchmark; outputs temporary WAV only."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from statistics import median
from contextlib import nullcontext
import math

TEXT_SUITE = (
    "Xin chào, bạn khỏe không?",
    "Hôm nay chúng ta kiểm tra tốc độ tạo giọng tiếng Việt trên máy tính.",
    "Sau khi rời khỏi sơn động, hắn nhìn về phía thành trì. Gió thổi qua rừng cây, nhưng mọi người vẫn tiếp tục bước đi. Anh dừng lại một lúc rồi nói: Chúng ta cần chuẩn bị thật kỹ trước khi lên đường.",
)

def recommend_threads(results):
    """Compare only stable, warmed, distinct actual thread counts. No settings writes."""
    groups = {}
    for result in results:
        actual = result.get("actual_threads", [])
        score = result.get("median_warm_rtf")
        if (not result.get("preset_warmup") or len(actual) != 1
                or type(actual[0]) is not int or actual[0] < 1
                or not isinstance(score, (int, float)) or not math.isfinite(score) or score <= 0
                or any(row.get("loads") for row in result.get("runs", []))):
            continue
        groups.setdefault(actual[0], []).append(score)
    scores = {n: median(values) for n, values in groups.items()}
    if len(scores) < 2:
        return dict(recommended_threads=None, scores=scores, reason="Cần ít nhất hai mức luồng thực tế ổn định và khác nhau.")
    best = min(scores.values())
    # Prefer lower resource use when timings differ by at most 5%.
    chosen = min(n for n, score in scores.items() if score <= best * 1.05)
    return dict(recommended_threads=chosen, scores=scores, reason="Ưu tiên ít luồng hơn trong phạm vi 5% RTF tốt nhất; chỉ là đề xuất đo được.")



def benchmark(*, profile='balanced', repeats=3, reference=None, voice=None, warmup=False, reference_reuse=False, threads=None, suite=False, references=None):
    from .engine import VieNeuEngine
    from .resource_runtime import set_performance_profile, MODEL_LOCK, PROFILES, task_cpu_ceiling
    from . import tts_idle, resource_runtime
    import soundfile as sf
    if profile not in PROFILES or type(repeats) is not int or not 2 <= repeats <= 10:
        raise ValueError('Chọn 2–10 lượt và một cấu hình CPU hợp lệ')
    if reference and references:
        raise ValueError('Chỉ dùng một kiểu danh sách mẫu giọng')
    refs = tuple(references or ([reference] if reference else [None]))
    if len(refs) > 16 or (references and any(not r for r in refs)):
        raise ValueError('Cần từ 1 đến 16 mẫu giọng')
    if any(r is not None and not Path(r).is_file() for r in refs):
        raise FileNotFoundError('Không tìm thấy mẫu giọng')
    from .voice_reference_quality import reference_signature, reference_unchanged
    stamps = [reference_signature(r) if r else None for r in refs]
    if len(set(stamps)) != len(stamps):
        raise ValueError('Danh sách mẫu giọng trùng nhau')
    if threads is not None and (type(threads) is not int or not 1 <= threads <= 8):
        raise ValueError('Giới hạn CPU phải từ 1 đến 8 luồng')
    previous = resource_runtime._profile
    engine = VieNeuEngine(reference_reuse=reference_reuse, use_calibration=False)
    rows = []
    try:
        set_performance_profile(profile)
        with (task_cpu_ceiling(threads) if threads is not None else nullcontext()), TemporaryDirectory(prefix='vnvoice_tts_benchmark_') as tmp:
            if warmup:
                # Warm model using a preset, without enrolling the reference clip.
                path = Path(tmp) / 'warmup.wav'
                engine.synthesize('Khởi động bộ tạo giọng.', str(path), voice=voice)
                path.unlink()
            texts = TEXT_SUITE if suite else (TEXT_SUITE[1],)
            for index, (text, ref_index) in enumerate((text, j) for _ in range(repeats) for text in texts for j in range(len(refs))):
                path = Path(tmp) / f'{index}.wav'
                before = engine.performance_status()
                started = perf_counter()
                engine.synthesize(text, str(path), voice=voice, reference_audio=refs[ref_index])
                elapsed = perf_counter() - started
                after = engine.performance_status()
                info = sf.info(str(path))
                if info.frames <= 0 or info.samplerate <= 0:
                    raise RuntimeError('WAV đầu ra không hợp lệ')
                duration = info.frames / info.samplerate
                row = {k: after[k]-before[k] for k in ('loads','load_seconds','infer_seconds','save_seconds','reference_hits','reference_encodes','reference_seconds')}
                rows.append(dict(row, seconds=elapsed, audio_seconds=duration, rtf=elapsed/duration, cpu_threads=after['cpu_threads'], text_case=(index // len(refs)) % len(texts), reference_case=ref_index))
                path.unlink()
        if any(r and not reference_unchanged(r, stamp) for r, stamp in zip(refs, stamps)):
            raise RuntimeError('Mẫu giọng thay đổi trong benchmark')
        warm = [row for row in rows if not row['loads']]
        return dict(profile=profile, reference=bool(reference or references), reference_count=len(refs) if (reference or references) else 0,
                    per_reference=[dict(reference_case=j, runs=sum(r['reference_case']==j for r in rows), hits=sum(r['reference_hits'] for r in rows if r['reference_case']==j), encodes=sum(r['reference_encodes'] for r in rows if r['reference_case']==j)) for j in range(len(refs))] if (reference or references) else [], preset_warmup=bool(warmup),
                    reference_reuse_requested=bool(reference_reuse), suite=bool(suite),
                    reference_reuse_supported=bool(engine._reference_capable),
                    thread_ceiling=threads, runs=rows,
                    warm_runs=len(warm), cold_runs=len(rows)-len(warm),
                    median_warm_rtf=median(row['rtf'] for row in warm) if warm else None,
                    aggregate_rtf=sum(row['seconds'] for row in rows)/sum(row['audio_seconds'] for row in rows),
                    actual_threads=sorted({row['cpu_threads'] for row in rows if row['cpu_threads'] is not None}))
    finally:
        with MODEL_LOCK:
            tts_idle.release(engine)
        set_performance_profile(previous)


def compare_reference(**kwargs):
    """Two isolated sequential runs, same text, model and thread ceiling.

    SDK sampling is stochastic. Audio quality is not proven by timing results.
    No automatic promotion of the experimental route.
    """
    if not (kwargs.get('reference') or kwargs.get('references')):
        raise ValueError('Cần --reference để đối chứng mẫu giọng')
    from .voice_reference_quality import reference_signature, reference_unchanged
    refs = kwargs.get('references') or [kwargs['reference']]
    # Compare only identical source files, including between the two runs.
    stamps = [(r, reference_signature(r)) for r in refs if Path(r).is_file()]
    original = benchmark(**kwargs, reference_reuse=False)
    experimental = benchmark(**kwargs, reference_reuse=True)
    if any(not reference_unchanged(r, stamp) for r, stamp in stamps):
        raise RuntimeError('Mẫu giọng thay đổi giữa hai lượt đối chứng')
    a, b = original['median_warm_rtf'], experimental['median_warm_rtf']
    comparable = (experimental['reference_reuse_supported'] and a is not None and b is not None
                  and original['actual_threads'] == experimental['actual_threads']
                  and original['warm_runs'] == experimental['warm_runs']
                  and [(r['text_case'], r.get('reference_case', 0), r['cpu_threads']) for r in original['runs'] if not r['loads']]
                  == [(r['text_case'], r.get('reference_case', 0), r['cpu_threads']) for r in experimental['runs'] if not r['loads']])
    return dict(baseline=original, experimental=experimental,
                warm_comparable=bool(comparable),
                experimental_supported=experimental['reference_reuse_supported'],
                measured_warm_rtf_delta=b-a if comparable else None,
                note='RTF gồm suy luận và lưu WAV; chưa đánh giá chất lượng giọng. Không tự bật thử nghiệm.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('eco','balanced','performance'), default='balanced')
    parser.add_argument('--repeats', type=int, choices=range(2,11), default=3)
    parser.add_argument('--reference')
    parser.add_argument('--references', nargs='+', help='Alternate reference samples, up to 16')
    parser.add_argument('--voice')
    parser.add_argument('--warmup', action='store_true', help='Warm model using preset before measured reference calls')
    parser.add_argument('--threads', type=int, choices=range(1,9), help='CPU ceiling; may be reduced by resource policy')
    parser.add_argument('--compare-reference', action='store_true', help='Compare SDK reference path with experimental reuse')
    parser.add_argument('--suite', action='store_true', help='Measure short, medium and long Vietnamese texts per repeat')
    parser.add_argument('--thread-sweep', action='store_true', help='Compare CPU ceilings 2,4,6,8 sequentially')
    parser.add_argument('--save-calibration', action='store_true', help='Save a valid warmed preset suite sweep for future launches')
    parser.add_argument('--clear-calibration', action='store_true', help='Reset saved CPU calibration without running inference')
    args = vars(parser.parse_args())
    clear = args.pop('clear_calibration')
    save = args.pop('save_calibration')
    if clear:
        if save or args['thread_sweep'] or args['compare_reference']:
            parser.error('--clear-calibration cannot be combined with saving or comparisons')
        from .tts_calibration import clear_threads
        clear_threads()
        print(json.dumps({'calibration_cleared': True}))
        return
    compare = args.pop('compare_reference')
    sweep = args.pop('thread_sweep')
    if sweep and args['threads'] is not None:
        parser.error('--threads and --thread-sweep are mutually exclusive')
    if compare and not (args['reference'] or args['references']):
        parser.error('--compare-reference requires --reference')
    if save and (not sweep or compare or not args['warmup'] or not args['suite'] or args['reference'] or args['references'] or args['voice'] or args['profile'] != 'performance'):
        parser.error('--save-calibration requires --profile performance --warmup --suite --thread-sweep, default preset only')
    from .tts_calibration import identity, save_threads
    initial_identity = identity() if save else None
    run = compare_reference if compare else benchmark
    if sweep:
        runs = [run(**dict(args, threads=n)) for n in (2,4,6,8)]
        result = dict(runs=runs, recommendation=None if compare else recommend_threads(runs),
                      note='Bỏ qua giới hạn TTS đã lưu/biến môi trường khi đo; vẫn giữ chính sách tài nguyên. Chỉ lưu khi yêu cầu --save-calibration.')
    else:
        result = run(**args)
    if save:
        n = result['recommendation']['recommended_threads']
        result['calibration_saved'] = False
        if n is not None:
            try:
                save_threads(n, initial_identity)
                result['calibration_saved'] = True
            except (OSError, ValueError) as exc:
                result['calibration_error'] = str(exc)
        else:
            result['calibration_error'] = 'Không đủ kết quả đối chứng; giữ cấu hình cũ.'
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
