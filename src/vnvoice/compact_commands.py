"""Pure geometry helpers for compact responsive toolbars."""
def command_columns(available, cell, count, spacing=5):
    if count <= 0:
        return 1
    capacity = max(1, min(count, (max(0, available) + spacing) // (max(1, cell) + spacing)))
    rows = (count + capacity - 1) // capacity
    return (count + rows - 1) // rows

def command_height(count, columns, cell_height, spacing=5):
    if count <= 0:
        return 0
    rows = (count + max(1, columns) - 1) // max(1, columns)
    return rows * cell_height + (rows - 1) * spacing


def command_positions(count, columns):
    """Balance rows left-to-right; never leave a lone tail unnecessarily."""
    if count <= 0:
        return []
    columns = max(1, min(count, columns))
    rows = (count + columns - 1) // columns
    small, extra = divmod(count, rows)
    return [(row, col) for row in range(rows)
            for col in range(small + (row < extra))]
