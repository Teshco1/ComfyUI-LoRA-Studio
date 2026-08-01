from __future__ import annotations

from typing import Any

from aiohttp import web


def success_response(
    data: Any = None,
    *,
    status: int = 200,
) -> web.Response:
    return web.json_response(
        {
            "success": True,
            "data": data,
        },
        status=status,
    )


def error_response(
    message: str,
    *,
    status: int = 400,
    details: Any = None,
) -> web.Response:
    payload: dict[str, Any] = {
        "success": False,
        "error": message,
    }

    if details is not None:
        payload["details"] = details

    return web.json_response(
        payload,
        status=status,
    )
