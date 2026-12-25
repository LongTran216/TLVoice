from importlib.util import find_spec
modules = ('PySide6', 'vieneu', 'faster_whisper', 'speechbrain')
for name in modules:
    print(f'{name}: {"OK" if find_spec(name) else "MISSING"}')
