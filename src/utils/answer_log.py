from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from config.settings import LOGS_PATH


def _jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return asdict(value)
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value


def append_answer_log(
    *,
    query: str,
    answer: str,
    sources: list[str],
    is_grounded: bool,
    department_filter: Optional[str],
    top_k: int,
    retrieved_chunks_count: int,
) -> Path:
    """Append a single query/answer record to a daily JSONL transcript."""
    Path(LOGS_PATH).mkdir(parents=True, exist_ok=True)

    date_str = datetime.now().strftime("%Y-%m-%d")
    path = Path(LOGS_PATH) / f"answers_{date_str}.jsonl"

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "department_filter": department_filter,
        "top_k": top_k,
        "retrieved_chunks": retrieved_chunks_count,
        "grounded": bool(is_grounded),
        "query": query,
        "answer": answer,
        "sources": sources,
    }

    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(_jsonable(record), ensure_ascii=False))
        f.write("\n")

    return path
