"""Read measures from a CSV file and report any row that can't be used."""

import csv
import math
from dataclasses import dataclass, field

from retrofit.models import TYPES, Measure

COLUMNS = ("name", "cost", "co2_saved", "bill_saved", "lifetime", "type")
NUMBERS = COLUMNS[1:5]


@dataclass
class LoadResult:
    measures: list[Measure] = field(default_factory=list)
    skipped: list[tuple[int, str]] = field(default_factory=list)  # (line, reason)


def load_measures(path) -> LoadResult:
    """Load every valid row. Bad rows go in `skipped` with a reason."""
    result = LoadResult()
    seen = set()

    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")

        for row in reader:
            try:
                measure = parse_row(row)
                if measure.name in seen:
                    raise ValueError(f"duplicate name: {measure.name}")
                if measure.type == "heating" and has_heating(result.measures):
                    raise ValueError("only one heating measure is supported")
            except ValueError as error:
                result.skipped.append((reader.line_num, str(error)))
                continue
            seen.add(measure.name)
            result.measures.append(measure)

    return result


def parse_row(row) -> Measure:
    """Turn one CSV row into a Measure, or raise ValueError saying why not."""
    name = (row["name"] or "").strip()
    if not name:
        raise ValueError("name is empty")

    numbers = {column: parse_number(row, column) for column in NUMBERS}
    if numbers["cost"] < 0:
        raise ValueError("cost is negative")
    if numbers["co2_saved"] < 0:
        raise ValueError("co2_saved is negative")
    if numbers["lifetime"] <= 0:
        raise ValueError("lifetime must be above 0")

    kind = (row["type"] or "").strip()
    if kind not in TYPES:
        raise ValueError(f"type is not one of {', '.join(TYPES)}: {kind!r}")

    return Measure(name=name, type=kind, **numbers)


def has_heating(measures) -> bool:
    return any(m.type == "heating" for m in measures)


def parse_number(row, column) -> float:
    text = (row[column] or "").strip()
    try:
        number = float(text)
    except ValueError:
        raise ValueError(f"{column} is not a number: {text!r}") from None
    if not math.isfinite(number):  # float() accepts "nan" and "inf"
        raise ValueError(f"{column} is not a number: {text!r}")
    return number
