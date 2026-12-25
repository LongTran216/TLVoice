"""Single-process CPU inference smoke. Explicit opt-in only."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import time
from vnvoice import __version__
from vnvoice.atomic_storage import write_json
from vnvoice.model_smoke import run_model_smoke
from vnvoice.model_smoke_evidence import speech_sha256, valid_source_result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine', choices=('tts', 'asr', 'sherpa'))
    parser.add_argument('speech', type=Path)
    parser.add_argument('model')
    parser.add_argument('tmp', type=Path)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--speech-sha256')
    args = parser.parse_args(argv)
    if bool(args.evidence) != bool(args.speech_sha256):
        parser.error('Evidence path and expected speech SHA-256 must be supplied together')
    if args.evidence and args.evidence.exists():
        parser.error('Evidence already exists')
    started = time.monotonic()
    report = {'schema': 1, 'version': __version__, 'frozen': False,
              'engine': args.engine, 'model': args.model, 'status': 'failed'}
    try:
        digest = speech_sha256(args.speech)
        report['speech_sha256'] = digest
        if args.speech_sha256 and digest != args.speech_sha256:
            raise RuntimeError('Speech fixture differs from acceptance snapshot')
        # Each invocation gets empty output paths, even when the caller reuses tmp.
        with tempfile.TemporaryDirectory(prefix='model-smoke-', dir=args.tmp) as scratch:
            report['metrics'] = run_model_smoke(args.engine, str(args.speech), args.model, scratch)
        if speech_sha256(args.speech) != digest:
            raise RuntimeError('Speech fixture changed during inference')
        report.update(status='passed', seconds=time.monotonic()-started)
        if not valid_source_result(report, args.engine, args.model, __version__, digest):
            raise RuntimeError('Invalid model smoke metrics')
    except Exception as exc:
        report.pop('metrics', None)
        report.update(status='failed', error=f'{type(exc).__name__}: {exc}', seconds=time.monotonic()-started)
    if args.evidence:
        write_json(args.evidence, report, indent=2, durable=True)
    print(json.dumps(report if args.evidence or report['status'] != 'passed' else report['metrics'], allow_nan=False), flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
