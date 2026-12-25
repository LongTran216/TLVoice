"""Local preset library with opaque file IDs and validated portable presets."""
import json
import uuid
from pathlib import Path
from .atomic_storage import write_json
from .typography_preset import validate_preset


class TypographyLibrary:
    def __init__(self, root):
        self.root = Path(root)

    def _path(self, ident):
        if not isinstance(ident, str) or len(ident) != 32 or any(c not in '0123456789abcdef' for c in ident):
            raise ValueError('ID mẫu không hợp lệ.')
        return self.root / (ident + '.json')

    @staticmethod
    def _name(name):
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100 or any(ord(c) < 32 for c in name):
            raise ValueError('Tên mẫu phải có 1–100 ký tự hợp lệ.')
        return name.strip()

    def get(self, ident):
        path = self._path(ident)
        if path.is_symlink():
            raise ValueError('Không hỗ trợ liên kết tệp mẫu.')
        with path.open('rb') as f:
            raw = f.read(131073)
        if len(raw) > 131072:
            raise ValueError('Tệp mẫu quá lớn.')
        data = json.loads(raw.decode('utf-8'))
        if not isinstance(data, dict) or set(data) != {'name', 'preset'}:
            raise ValueError('Tệp mẫu không hợp lệ.')
        return self._name(data['name']), validate_preset(data['preset'])

    def list(self):
        valid, invalid = [], 0
        for path in self.root.glob('*.json'):
            try:
                name, preset = self.get(path.stem)
                valid.append((path.stem, name, preset))
            except (OSError, ValueError, RecursionError):
                invalid += 1
        return sorted(valid, key=lambda item: (item[1].casefold(), item[0])), invalid

    def _write(self, ident, name, preset):
        data = {'name': self._name(name), 'preset': validate_preset(preset)}
        path = self._path(ident)
        self.root.mkdir(parents=True, exist_ok=True)
        write_json(path, data, indent=2, allow_nan=True)
        return ident

    def add(self, name, preset):
        return self._write(uuid.uuid4().hex, name, preset)

    def rename(self, ident, name):
        _, preset = self.get(ident)
        return self._write(ident, name, preset)

    def duplicate(self, ident, name):
        _, preset = self.get(ident)
        return self.add(name, preset)

    def delete(self, ident):
        self.get(ident)
        self._path(ident).unlink()
