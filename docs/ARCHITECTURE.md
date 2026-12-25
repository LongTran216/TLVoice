# Architecture
Existing main.py orchestrates Qt UI and workers. pro_timeline.py owns painting and interaction; timeline_math.py owns pure edit constraints. Existing table remains authoritative; QTimer coalesces table updates; player position updates playhead. Existing engines and export paths remain unchanged. Further modularization tracked in requirements matrix.
