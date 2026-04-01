from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_rates(year: int = 2026) -> dict[str, Any]:
    config_file = Path(__file__).parent / "rates" / f"{year}.json"
    with config_file.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_rates(year: int, rates: dict[str, Any]) -> None:
    config_file = Path(__file__).parent / "rates" / f"{year}.json"
    with config_file.open("w", encoding="utf-8") as file:
        json.dump(rates, file, ensure_ascii=True, indent=2)
        file.write("\n")
