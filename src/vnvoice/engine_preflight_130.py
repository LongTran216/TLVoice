"""Dependency inventory without importing heavyweight models or accessing network."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ENGINES = {
    'asr': ('faster-whisper',),
    'speaker_standard': ('sherpa-onnx',),
    'speaker_advanced': ('sherpa-onnx',),
    'alignment_stable': ('stable-ts',),
    'alignment_whisperx': ('whisperx',),
    'tts': ('vieneu',),
    'media': (),
}

def _version(package):
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None

def inventory():
    data = {'python': sys.executable, 'platform': sys.platform, 'engines': {},
            'tools': {tool: shutil.which(tool) for tool in ('ffmpeg', 'ffprobe')},
            'notes': ['Installed packages do not prove model weights, license acceptance, or inference readiness.']}
    for engine, packages in ENGINES.items():
        found = {package: _version(package) for package in packages}
        data['engines'][engine] = {'packages': found, 'dependencies_present': all(found.values())}
    data['engines']['media']['dependencies_present'] = all(data['tools'].values())
    return data

def main(argv=None):
    parser = argparse.ArgumentParser(description='VNVoice AI engine preflight (offline)')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    data = inventory()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print('VNVoice AI engine preflight — offline dependency inventory')
        for name, info in data['engines'].items():
            print(f"{name:22} {'READY-DEPS' if info['dependencies_present'] else 'MISSING-DEPS'}", info['packages'])
        print('Model download / inference not tested.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
