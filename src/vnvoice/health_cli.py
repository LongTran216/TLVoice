"""Offline diagnostics, no model execution and no downloads."""
import argparse
import json
from .model_manager import diagnostic, write_diagnostic

def main():
    p = argparse.ArgumentParser(description='VNVoice local model/runtime checks')
    p.add_argument('--json', action='store_true')
    p.add_argument('--save', metavar='PATH')
    args = p.parse_args()
    report = diagnostic()
    if args.save: write_diagnostic(args.save)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print('VNVOICE OFFLINE HEALTH CHECK')
        for name, path in report['tools'].items(): print(name, path or 'MISSING')
        for name, ready in report['libraries'].items(): print(name, 'INSTALLED' if ready else 'MISSING')
        for item in report['whisper']: print(item['name'], 'READY' if item['ready'] else 'MISSING', item['path'])

if __name__ == '__main__': main()
