"""Source-bound, explicitly confirmed reference selections. Never stores audio."""
import hashlib
import json
from pathlib import Path
from .speaker_acoustic_workspace import build_anchors
from .emotional_dubbing import atomic_json


def profile_path(root, signature):
    key = hashlib.sha256(json.dumps(list(signature), ensure_ascii=False).encode()).hexdigest()
    return Path(root) / (key + '.json')


def save_profile(root, signature, report, selections):
    anchors = build_anchors(report, selections)
    atomic_json(profile_path(root, signature), {'schema': 1, 'source': list(signature), 'anchors': anchors})


def load_profile(root, signature, report):
    """Require unique exact time/text matches; row renumbering is permitted."""
    path = profile_path(root, signature)
    if not path.exists(): return {}, ''
    try:
        if path.stat().st_size > 1024 * 1024: raise ValueError('profile too large')
        data = json.loads(path.read_text(encoding='utf-8'))
        if data['schema'] != 1 or data['source'] != list(signature): raise ValueError('source mismatch')
        index = {}
        for r in report['rows']:
            index.setdefault((r['start_ms'], r['end_ms'], r['text']), []).append(r['row'])
        selections = []
        for a in data['anchors']:
            matches = index.get((a['start_ms'], a['end_ms'], a['text']), [])
            if len(matches) != 1: raise ValueError('missing or ambiguous sample')
            selections.append((matches[0], a['identity']))
        build_anchors(report, selections)
        return dict(selections), ''
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
        return {}, 'Hồ sơ mẫu không hợp lệ hoặc phụ đề đã đổi; cần xác nhận lại.'


def delete_profile(root, signature):
    profile_path(root, signature).unlink(missing_ok=True)


def recover_profile_draft(root, signature, report):
    """Salvage exact, unique anchors after an edit, for explicit manual review only.

    Never match approximately or infer an identity from the current label.
    Validate the entire original bank before allowing partial recovery.
    """
    path = profile_path(root, signature)
    try:
        if path.stat().st_size > 1024 * 1024: return {}, 0
        data = json.loads(path.read_text(encoding='utf-8'))
        if data['schema'] != 1 or data['source'] != list(signature): return {}, 0
        anchors = data['anchors']
        if not isinstance(anchors, list) or not anchors: return {}, 0
        def key(r):
            a,b,t = r['start_ms'],r['end_ms'],r['text']
            if type(a) is not int or type(b) is not int or a < 0 or b-a < 1000 or not isinstance(t,str):
                raise ValueError('Invalid anchor')
            return a,b,t
        keys = [key(a) for a in anchors]
        if len(set(keys)) != len(keys): return {}, 0
        build_anchors({'rows': anchors}, [(a['row'],a['identity']) for a in anchors])
        index = {}; row_ids=set()
        for r in report['rows']:
            i=r['row']
            if type(i) is not int or i<1 or i in row_ids: return {},0
            row_ids.add(i)
            index.setdefault((r['start_ms'],r['end_ms'],r['text']), []).append(i)
        draft = {index[k][0]: a['identity'].strip() for k,a in zip(keys,anchors) if len(index.get(k,[]))==1}
        return draft, len(anchors)-len(draft)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
        return {}, 0


def draft_status(report, names):
    """UI-only summary. A complete bank is not a quality guarantee."""
    from collections import Counter
    counts=Counter(names.values())
    labels={r['row']:r.get('label','') for r in report['rows']}
    mismatches=sum(1 for i,name in names.items() if labels.get(i) and labels[i]!=name)
    try:
        build_anchors(report,names.items()); ready=True
    except ValueError:
        ready=False
    return {'counts':dict(sorted(counts.items())), 'label_differences':mismatches, 'ready':ready}
