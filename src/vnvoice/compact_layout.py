"""Deterministic left-aligned packing for compact controls (logical pixels)."""

def pack_cells(sizes, width, gap=8, row_gap=6):
    width = max(1, int(width))
    x = y = row_height = 0
    boxes = []
    for raw_w, raw_h in sizes:
        w, h = min(width, max(1, int(raw_w))), max(1, int(raw_h))
        if x and x + w > width:
            x = 0
            y += row_height + row_gap
            row_height = 0
        boxes.append((x, y, w, h))
        x += w + gap
        row_height = max(row_height, h)
    return boxes, y + row_height if boxes else 0
