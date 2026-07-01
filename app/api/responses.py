from __future__ import annotations

from datetime import datetime
from typing import Any


def success_response(
    data: Any = None,
    **meta: Any
) -> dict[str, Any]:
    return {
        "success": True,
        "data": data,
        "meta": {
            "generated_at": datetime.now().isoformat(),
            **meta
        }
    }


def error_response(
    code: str,
    message: str,
    trace_id: str | None = None
) -> dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "trace_id": trace_id
        }
    }
