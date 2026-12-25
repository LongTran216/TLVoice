"""Local, conservative voice-characteristic suggestions for diarized speakers.

Acoustic presentation is not a person's gender identity. No network calls.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from .atomic_storage import write_json
import hashlib
import json
import subprocess
import wave
import numpy as np


@dataclass
class VoiceProfile:
    speaker: str
    presentation: str = 'Chưa xác định'
    confidence: float = 0.0
    median_f0: float = 0.0
    voiced_frames: int = 0
    voice_suggestion: str = ''
    needs_review: bool = True


def estimate_pitch(samples, rate=16000):
    """Conservative autocorrelation F0 estimate; reject weak/noisy frames."""
    values = []
    frame = int(rate * .045)
    hop = int(rate * .025)
    low, high = int(rate / 350), int(rate / 75)
    if frame < 2 or hop < 1 or not 0 < low < high <= frame:
        return values
    window = np.hanning(frame)
    for pos in range(0, len(samples) - frame, hop):
        x = samples[pos:pos + frame].astype(np.float64)
        x -= x.mean()
        rms = np.sqrt(np.mean(x*x))
        if not np.isfinite(rms) or rms < .012:
            continue
        x *= window
        ac = np.correlate(x, x, mode='full')[len(x)-1:]
        if ac[0] < 1e-8:
            continue
        candidates = ac[low:high]
        lag = int(np.argmax(candidates)) + low
        score = float(ac[lag] / ac[0])
        if score >= .68:
            values.append(rate / lag)
    return values


def classify_pitch(pitches):
    """Only strong acoustic hints are labelled; overlapping pitch ranges stay unknown."""
    pitches = [float(p) for p in pitches if np.isfinite(p) and 75 <= p <= 350]
    if len(pitches) < 18:
        return 'Chưa xác định', 0.0, 0.0
    median = float(np.median(pitches))
    low, high = np.percentile(pitches, [20, 80])
    if median <= 145 and high <= 165:
        return 'Thiên nam (ước lượng)', .70, median
    if median >= 225 and low >= 205:
        return 'Thiên nữ (ước lượng)', .70, median
    return 'Chưa xác định', .25, median



def classify_pitch_samples(samples):
    """Keep pooled evidence, but veto contradictory independent clean samples."""
    samples=list(samples)
    pooled=classify_pitch([p for sample in samples for p in sample])
    labels={classify_pitch(sample)[0] for sample in samples}
    if {'Thiên nam (ước lượng)', 'Thiên nữ (ước lượng)'} <= labels:
        return 'Chưa xác định', .25, pooled[2]
    return pooled

def clean_turns(turns):
    """Exclude conflicting intervals using a sweep, including nested overlaps."""
    ordered = sorted((t for t in turns if t.end_ms > t.start_ms), key=lambda t: t.start_ms)
    from .speaker_quality import clean_interval_indices
    clean = clean_interval_indices([(t.start_ms,t.end_ms,t.speaker) for t in ordered])
    return [t for i,t in enumerate(ordered) if i in clean]


def independent_turns(turns):
    """Union same-speaker annotations after conflicting speakers are excluded.

    A duplicated or nested annotation must not spend the sample budget twice.
    """
    from .speaker_diarization import SpeakerTurn
    grouped = {}
    for turn in clean_turns(turns):
        spans = grouped.setdefault(turn.speaker, [])
        if spans and turn.start_ms <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(spans[-1][1], turn.end_ms))
        else:
            spans.append((turn.start_ms, turn.end_ms))
    return [SpeakerTurn(a, b, label) for label, spans in grouped.items() for a, b in spans]


def analyze_speakers(video_path, turns, ffmpeg_path='ffmpeg', max_seconds_per_speaker=18, *, cancel=None, progress=None, variant=None):
    """Use the same neural classifier as cue classification, on independent turns.

    Pitch is not a fallback decision. Missing model fails explicitly.
    """
    from collections import defaultdict
    from .voice_classifier import analyze_cues, LABELS, UNKNOWN
    from .speaker_identity import supported_timing
    grouped = defaultdict(list)
    turns = list(turns)
    for turn in independent_turns(turns):
        grouped[turn.speaker].append(turn)
    regions, owners = [], []
    for speaker, segments in sorted(grouped.items()):
        budget = max(0, int(max_seconds_per_speaker * 1000))
        planned = []
        # Prefer independent, long turns; distribute samples rather than taking
        # adjacent slices of the same turn as independent evidence.
        for turn in sorted(segments, key=lambda t: (-(t.end_ms-t.start_ms), t.start_ms)):
            duration = min(turn.end_ms-turn.start_ms, budget, 6000)
            if duration < 800:
                continue
            start = turn.start_ms + (turn.end_ms-turn.start_ms-duration)//2
            planned.append((start, start+duration))
            budget -= duration
            if budget < 800: break
        # Even perfect classifications cannot satisfy the profile gate below
        # with fewer than two independent turns or 2.5 seconds of speech.
        if len(planned) >= 2 and sum(b-a for a,b in planned) >= 2500:
            regions.extend(planned)
            owners.extend([speaker] * len(planned))
    votes = defaultdict(list)
    conflicting = set()
    observed_labels = defaultdict(set)
    if regions:
        results = analyze_cues(video_path, regions, ffmpeg_path, cancel=cancel, progress=progress, collect_pcm_identity=True, **({"variant": variant} if variant is not None else {}))
        if len(results) != len(regions) or len(results.timing) != len(regions):
            raise ValueError('Số dòng bằng chứng phân loại giọng không khớp')
        # Exact repeated audio is not independent evidence, even at another timecode.
        digests = getattr(results, 'region_digests', [])
        digest_owners = defaultdict(set)
        if digests:
            if len(digests) != len(regions):
                raise ValueError('Số dòng danh tính PCM không khớp')
            for speaker, digest in zip(owners, digests):
                if digest is not None:
                    digest_owners[digest].add(speaker)
        seen = set()
        for i, (speaker, region, (label, score)) in enumerate(zip(owners, regions, results)):
            ev = results.timing[i]
            if ev is not None and "voice_conflict" in ev.flags:
                conflicting.add(speaker)
            # Match the conservative veto in binary_context_decisions: a
            # credible contradictory classifier vote must not disappear just
            # because its timing is insufficient for a positive profile vote.
            if label in LABELS and np.isfinite(score) and .78 <= score <= 1:
                observed_labels[speaker].add(label)
                if supported_timing(region, ev, 800):
                    if digests:
                        digest = digests[i]
                        if digest is None or len(digest_owners[digest]) != 1 or (speaker, digest) in seen:
                            continue
                        # Only strong votes consume the independent-evidence slot.
                        if score >= .85:
                            seen.add((speaker, digest))
                    votes[speaker].append((label, score, ev.speech_ms))
    profiles = []
    for speaker in sorted({t.speaker for t in turns}):
        evidence = votes[speaker]
        strong = [v for v in evidence if v[1] >= .85]
        if speaker not in conflicting and len(strong) >= 2 and sum(v[2] for v in strong) >= 2500 and len(observed_labels[speaker]) == 1:
            profiles.append(VoiceProfile(speaker, strong[0][0], min(v[1] for v in strong), needs_review=False))
        else:
            profiles.append(VoiceProfile(speaker, UNKNOWN))
    return profiles


def suggest_voices(profiles, voices, existing=None):
    """Share the conservative allocator with manual auto-casting; retain existing bindings."""
    from .speaker_director_pro import auto_bind
    bindings = auto_bind([p.speaker for p in profiles], profiles, voices, existing or {})
    for profile in profiles:
        profile.voice_suggestion = bindings.get(profile.speaker, '')
        profile.needs_review = profile.needs_review or not bool(profile.voice_suggestion)
    return profiles


def project_file(video_path, project_dir):
    identity = hashlib.sha256(str(Path(video_path).resolve()).encode('utf-8')).hexdigest()[:20]
    return Path(project_dir) / 'speaker_casting' / (identity + '.json')


def save_casting(video_path, project_dir, profiles, bindings, manual_labels=None, cue_keys=None, locks=None):
    path = project_file(video_path, project_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    if locks is None:
        locks = (load_casting(video_path, project_dir) or {}).get('locked_labels', {})
    if not isinstance(locks, dict):
        raise ValueError('Dữ liệu khóa nhãn không hợp lệ.')
    payload = {'schema': 1, 'video': str(Path(video_path).resolve()),
               'profiles': [asdict(p) for p in profiles], 'bindings': bindings,
               'manual_labels': manual_labels or {}, 'cue_keys': cue_keys, 'locked_labels': dict(locks), 'source_stat': [Path(video_path).stat().st_size, Path(video_path).stat().st_mtime_ns] if Path(video_path).is_file() else None}
    return write_json(path, payload, indent=2, allow_nan=True)


def load_casting(video_path, project_dir):
    path = project_file(video_path, project_dir)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('video') != str(Path(video_path).resolve()):
        return None
    if data.get("source_stat") is not None:
        if not Path(video_path).is_file(): return None
        stat = Path(video_path).stat()
        if data["source_stat"] != [stat.st_size, stat.st_mtime_ns]: return None
    return data
