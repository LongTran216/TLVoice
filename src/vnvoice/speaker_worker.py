"""Isolated Sherpa-ONNX CPU inference entry point."""
import json
import sys
from pathlib import Path

def main():
    request = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    if request.get('engine') != 'sherpa_onnx':
        raise ValueError('Engine không hỗ trợ; hãy chọn Sherpa-ONNX.')
    from .process_admission import child_admission
    from .sherpa_speaker import run
    with child_admission(request.get('admission')):
        return run(request)

if __name__ == '__main__':
    main()
