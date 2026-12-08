"""Decode a `<stzh-datatable>`'s `rows=` payload into cells in COLUMN order — both shapes.

The city's CMS has published the payload in two shapes, and both are live on the same page:

* **positional** (every page until 2026-12, and still the `Auslastung` widget): a row is a list,
  one `{"value": …}` object per column —
  `[[{"value": "Montag"}, {"value": "8–22 Uhr"}]]`.
* **keyed** (content tables since 2026-12): a row is an object keyed by each column's `key`, the
  cell a bare string — or a `{"value": …, "isHeader": true}` object for a row-header cell —
  `[{"id": "0", "fNHdh": "Montag", "hiUEl": "8–22 Uhr"}]`.

A keyed row has no order of its own (and carries an `id` that is not a cell), so the order is the
`columns=` payload's, read by `key`. That is why this takes both payloads: every consumer indexes
cells by position against the headers, and only the columns can say which value is at which index.

Pure: parsed JSON in, raw cell text out. Tag stripping and escaping stay with the callers, which
disagree on them on purpose (the schedule scraper splits a cell on its `<br>`).
"""

from __future__ import annotations


def _cell_text(cell: object) -> str:
    """One cell's raw text: a bare string, or the `value` of a `{"value": …}` object."""
    if isinstance(cell, str):
        return cell
    if isinstance(cell, dict):
        return str(cell.get("value", ""))
    return ""


def _column_keys(columns: object) -> list[str | None]:
    if not isinstance(columns, list):
        return []
    return [
        str(column["key"]) if isinstance(column, dict) and "key" in column else None
        for column in columns
    ]


def row_cells(columns: object, rows: object) -> list[list[str]]:
    """Every row of a decoded `rows=` payload as raw cell text, ordered as `columns=` is.

    A row that is neither shape contributes nothing; a keyed row's missing column reads as `""`
    (the same blank a positional `{}` cell always produced), so a row never changes width.
    """
    if not isinstance(rows, list):
        return []
    keys = _column_keys(columns)
    out: list[list[str]] = []
    for row in rows:
        if isinstance(row, list):
            out.append([_cell_text(cell) if isinstance(cell, dict) else "" for cell in row])
        elif isinstance(row, dict):
            out.append([_cell_text(row.get(key)) if key is not None else "" for key in keys])
    return out
