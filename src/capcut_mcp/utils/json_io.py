"""Fast JSON I/O for CapCut project files using orjson."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

try:
    import orjson

    def read_json(path: str | Path) -> dict[str, Any]:
        with open(path, "rb") as f:
            return orjson.loads(f.read())

    def write_json(path: str | Path, data: dict[str, Any], *, backup: bool = True) -> None:
        p = Path(path)
        if backup and p.exists():
            shutil.copy2(p, p.with_suffix(p.suffix + ".bak"))
        with open(p, "wb") as f:
            f.write(orjson.dumps(data, option=orjson.OPT_INDENT_2))

except ImportError:
    import json

    def read_json(path: str | Path) -> dict[str, Any]:  # type: ignore[misc]
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def write_json(path: str | Path, data: dict[str, Any], *, backup: bool = True) -> None:  # type: ignore[misc]
        p = Path(path)
        if backup and p.exists():
            shutil.copy2(p, p.with_suffix(p.suffix + ".bak"))
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
