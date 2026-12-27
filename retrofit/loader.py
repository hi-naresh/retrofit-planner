"""Read measures from a CSV file and report any row that can't be used."""

import csv
import math
from dataclasses import dataclass, field

from retrofit.models import Measure

COLUMNS = ("name", "cost", "co2_saved", "bill_saved", "lifetime")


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

    numbers = {column: parse_number(row, column) for column in COLUMNS[1:]}
    if numbers["cost"] < 0:
        raise ValueError("cost is negative")
    if numbers["co2_saved"] < 0:
        raise ValueError("co2_saved is negative")
    if numbers["lifetime"] <= 0:
        raise ValueError("lifetime must be above 0")

    return Measure(name=name, **numbers)


def parse_number(row, column) -> float:
    text = (row[column] or "").strip()
    try:
        number = float(text)
    except ValueError:
        raise ValueError(f"{column} is not a number: {text!r}") from None
    if not math.isfinite(number):  # float() accepts "nan" and "inf"
        raise ValueError(f"{column} is not a number: {text!r}")
    return number
