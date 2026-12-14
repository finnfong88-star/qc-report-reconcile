"""Compare two inspection CSVs without modifying either input."""
import argparse
import csv
import json
import sys
from pathlib import Path

KEY = "batch_id"
FIELDS = ("workshop", "inspected_qty", "defect_qty", "result")
QUANTITIES = ("inspected_qty", "defect_qty")


def load(path):
    records = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not {KEY, *FIELDS} <= set(headers):
            raise ValueError(f"{path}: expected unique headers including {KEY}, {', '.join(FIELDS)}")
        for row in reader:
            location = f"{path}:{reader.line_num}"
            if None in row or any(row[field] is None for field in headers):
                raise ValueError(f"{location}: inconsistent column count")
            key = row[KEY].strip()
            if not key:
                raise ValueError(f"{location}: empty batch_id")
            if key in records:
                raise ValueError(f"{location}: duplicate batch_id {key!r}")
            values = {name: row[name].strip() for name in FIELDS}
            for name in QUANTITIES:
                value = values[name]
                if not (value.isascii() and value.isdecimal()):
                    raise ValueError(f"{location}: {name} must be a nonnegative integer")
                values[name] = int(value)
            candidate = {"line": reader.line_num, **values}
            records[key] = candidate
    return records


def compare(left, right):
    def totals(rows):
        return {"batches": len(rows), **{field: sum(row[field] for row in rows.values())
                                         for field in QUANTITIES}}

    changed = []
    for key in sorted(left.keys() & right.keys()):
        fields = {name: {"left": left[key][name], "right": right[key][name]}
                  for name in FIELDS if left[key][name] != right[key][name]}
        if fields:
            changed.append({KEY: key, "left_line": left[key]["line"],
                            "right_line": right[key]["line"], "fields": fields})
    return {
        "left_totals": totals(left),
        "right_totals": totals(right),
        "only_left": [{KEY: key, "line": left[key]["line"]} for key in sorted(left.keys() - right.keys())],
        "only_right": [{KEY: key, "line": right[key]["line"]} for key in sorted(right.keys() - left.keys())],
        "changed_batches": changed,
        "field_difference_count": sum(len(row["fields"]) for row in changed),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()
    try:
        result = compare(load(args.left), load(args.right))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 1 if any(result[name] for name in ("only_left", "only_right", "changed_batches")) else 0


if __name__ == "__main__":
    sys.exit(main())
