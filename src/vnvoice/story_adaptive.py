"""Exact-source supervised replay and independent attribution evaluation.

No inference from automatic labels; no cross-work or fuzzy propagation.
"""
from dataclasses import dataclass, replace
from .story_feedback import confirmed_feedback
from .story_structure import content_type

UNKNOWN = 'Chưa xác định'

@dataclass(frozen=True)
class Evaluation:
    labels: int
    matched: int
    correct: int
    incorrect: int
    unknown: int
    unmatched: int

    @property
    def precision(self):
        return self.correct / (self.correct + self.incorrect) if self.correct + self.incorrect else None

    @property
    def coverage(self):
        return (self.correct + self.incorrect) / self.labels if self.labels else None


def _index(source, rows):
    pos = 0
    result = {}
    for row in rows:
        if row.start != pos or not pos < row.end <= len(source) or row.text != source[pos:row.end]:
            raise ValueError('Phân đoạn không khớp nguyên văn')
        if row.kind == 'dialogue' and content_type(row) in ('dialogue', 'thought'):
            result[row.start, row.end] = row
        pos = row.end
    if pos != len(source):
        raise ValueError('Phân đoạn thiếu nguyên văn')
    return result


def evaluate(source, rows, payload):
    """Evaluate independent predictions BEFORE applying corrections."""
    labels = confirmed_feedback(source, payload)
    index = _index(source, rows)
    correct = wrong = unknown = unmatched = 0
    for span, name in labels.items():
        row = index.get(span)
        if row is None:
            unmatched += 1
        elif row.method == 'manual' or row.review == 'confirmed' or row.method.startswith('external-'):
            raise ValueError('Không đánh giá trên kết quả đã xác nhận')
        elif not row.speaker or row.speaker == UNKNOWN:
            unknown += 1
        elif row.speaker == name:
            correct += 1
        else:
            wrong += 1
    return Evaluation(len(labels), len(labels)-unmatched, correct, wrong, unknown, unmatched)


def replay(source, rows, payload):
    """Return copies; apply only exact spans and protect existing manual/import labels."""
    labels = confirmed_feedback(source, payload)
    index = _index(source, rows)
    changes = {}
    for span, name in labels.items():
        row = index.get(span)
        if row is None:
            continue
        if row.review == 'confirmed' or row.method == 'manual' or row.method.startswith('external-'):
            continue
        changes[span] = name
    return [replace(r, speaker=changes[r.start,r.end], method='manual', review='confirmed')
            if (r.start,r.end) in changes else replace(r) for r in rows]
