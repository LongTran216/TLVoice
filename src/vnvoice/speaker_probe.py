"""Import-only diagnostic for packaged worker invocation (no Qt or model load)."""
import json
import sys
from pathlib import Path


def main():
    engine = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))['engine']
    if engine == 'sherpa_onnx':
        import sherpa_onnx
    else:
        raise ValueError('Engine không hợp lệ')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
