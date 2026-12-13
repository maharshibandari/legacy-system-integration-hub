"""Parse fixed-width records into typed dicts, collecting every rejection with its line number."""

from datetime import date

from .layouts import LAYOUTS


class RecordError(Exception):
    def __init__(self, line, field, message):
        super().__init__(f"line {line} {field}: {message}")
        self.line = line
        self.field = field
        self.message = message

    def as_dict(self):
        return {"line": self.line, "field": self.field, "message": self.message}


def _convert(raw, spec, line):
    kind = spec["type"]
    if kind == "str":
        value = raw.strip()
        if not value:
            raise RecordError(line, spec["name"], "empty")
        return value
    if kind == "int":
        text = raw.strip()
        if not text.isdigit():
            raise RecordError(line, spec["name"], f"not an integer: {text!r}")
        return int(text)
    if kind == "date":
        text = raw.strip()
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            raise RecordError(line, spec["name"], f"not an ISO date: {text!r}")
    if kind == "enum":
        text = raw.strip()
        if text not in spec["values"]:
            raise RecordError(line, spec["name"], f"{text!r} not in {spec['values']}")
        return text
    raise RecordError(line, spec["name"], f"unknown field type {kind}")


def parse_file(path, layout_name):
    """Return (records, errors). A short line is an error, not a crash."""
    layout = LAYOUTS[layout_name]
    records, errors = [], []
    with open(path, newline="") as fh:
        for line_no, raw in enumerate(fh, start=1):
            raw = raw.rstrip("\n").rstrip("\r")
            if not raw.strip():
                continue
            if len(raw) < layout["width"]:
                errors.append(RecordError(line_no, "-", f"short record: {len(raw)} of {layout['width']} columns").as_dict())
                continue
            record = {}
            try:
                for spec in layout["fields"]:
                    start = spec["start"] - 1
                    record[spec["name"]] = _convert(raw[start:start + spec["length"]], spec, line_no)
            except RecordError as exc:
                errors.append(exc.as_dict())
                continue
            record["_line"] = line_no
            records.append(record)
    return records, errors
