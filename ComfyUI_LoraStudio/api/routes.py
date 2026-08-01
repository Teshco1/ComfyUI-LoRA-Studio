from __future__ import annotations

from aiohttp import web
from server import PromptServer

from ..core.manager import AssetManager
from ..core.services.preview import PreviewService
from .responses import (
    error_response,
    success_response,
)
from .schemas import (
    asset_summary_to_dict,
    asset_to_dict,
)


routes = PromptServer.instance.routes


def get_manager() -> AssetManager:
    return AssetManager()


@routes.get("/lorastudio/health")
async def lora_studio_health(
    request: web.Request,
) -> web.Response:
    manager = get_manager()

    return success_response(
        {
            "service": "LoRA Studio",
            "version": "0.4.2",
            "asset_count": manager.library_count(),
        }
    )


@routes.get("/lorastudio/assets")
async def get_lora_assets(
    request: web.Request,
) -> web.Response:
    manager = get_manager()

    assets = [
        asset_summary_to_dict(asset)
        for asset in manager.list_assets()
    ]

    return success_response(
        {
            "count": len(assets),
            "assets": assets,
        }
    )


@routes.get("/lorastudio/asset")
async def get_lora_asset(
    request: web.Request,
) -> web.Response:
    name = request.query.get("name", "").strip()

    if not name:
        return error_response(
            "'name' parametresi gerekli.",
            status=400,
        )

    manager = get_manager()
    asset = manager.get_asset(name)

    if asset is None:
        return error_response(
            f"LoRA bulunamadı: {name}",
            status=404,
        )

    return success_response(
        asset_to_dict(asset)
    )


@routes.get("/lorastudio/search")
async def search_lora_assets(
    request: web.Request,
) -> web.Response:
    query = request.query.get("q", "").strip()

    if not query:
        return success_response(
            {
                "query": "",
                "count": 0,
                "assets": [],
            }
        )

    manager = get_manager()
    results = manager.search(query)

    assets = [
        asset_summary_to_dict(asset)
        for asset in results
    ]

    return success_response(
        {
            "query": query,
            "count": len(assets),
            "assets": assets,
        }
    )


@routes.get("/lorastudio/preview")
async def get_lora_preview(
    request: web.Request,
) -> web.StreamResponse:
    name = request.query.get("name", "").strip()

    if not name:
        return error_response(
            "'name' parametresi gerekli.",
            status=400,
        )

    manager = get_manager()
    asset = manager.get_asset(name)

    if asset is None:
        return error_response(
            f"LoRA bulunamadı: {name}",
            status=404,
        )

    preview_service = PreviewService(manager.db)
    preview_path = preview_service.get_preview_path(
        asset
    )

    if preview_path is None:
        return error_response(
            f"Preview bulunamadı: {name}",
            status=404,
        )

    return web.FileResponse(
        path=preview_path
    )


@routes.post("/lorastudio/previews/scan")
async def scan_local_previews(
    request: web.Request,
) -> web.Response:
    try:
        manager = get_manager()
        result = PreviewService(
            manager.db
        ).scan_all()

        return success_response(result)

    except Exception as error:
        return error_response(
            "Yerel preview taraması başarısız.",
            status=500,
            details=str(error),
        )


@routes.post("/lorastudio/refresh")
async def refresh_lora_library(
    request: web.Request,
) -> web.Response:
    try:
        manager = get_manager()
        logs = manager.refresh()

        preview_result = PreviewService(
            manager.db
        ).scan_all()

        return success_response(
            {
                "count": manager.library_count(),
                "logs": logs,
                "previews": preview_result,
            }
        )

    except Exception as error:
        return error_response(
            "LoRA kütüphanesi yenilenemedi.",
            status=500,
            details=str(error),
        )


@routes.post("/lorastudio/update")
async def update_lora_asset(
    request: web.Request,
) -> web.Response:
    try:
        payload = await request.json()
    except Exception:
        return error_response(
            "Geçerli bir JSON gövdesi gerekli.",
            status=400,
        )

    if not isinstance(payload, dict):
        return error_response(
            "JSON gövdesi nesne olmalıdır.",
            status=400,
        )

    name = str(
        payload.get("name", "")
    ).strip()

    if not name:
        return error_response(
            "'name' alanı gerekli.",
            status=400,
        )

    manager = get_manager()
    asset = manager.get_asset(name)

    if asset is None:
        return error_response(
            f"LoRA bulunamadı: {name}",
            status=404,
        )

    changes: list[str] = []

    if "notes" in payload:
        manager.set_notes(
            name,
            str(payload["notes"]),
        )
        changes.append("notes")

    if "rating" in payload:
        try:
            rating = int(payload["rating"])
        except (TypeError, ValueError):
            return error_response(
                "'rating' 0-5 arasında sayı olmalıdır.",
                status=400,
            )

        manager.set_rating(name, rating)
        changes.append("rating")

    if "favorite" in payload:
        manager.set_favorite(
            name,
            bool(payload["favorite"]),
        )
        changes.append("favorite")

    add_keyword = str(
        payload.get("add_keyword", "")
    ).strip()

    if add_keyword:
        manager.add_keyword(
            name,
            add_keyword,
        )
        changes.append("add_keyword")

    remove_keyword = str(
        payload.get("remove_keyword", "")
    ).strip()

    if remove_keyword:
        manager.remove_keyword(
            name,
            remove_keyword,
        )
        changes.append("remove_keyword")

    updated_asset = manager.get_asset(name)

    if updated_asset is None:
        return error_response(
            "Güncellenen kayıt yeniden okunamadı.",
            status=500,
        )

    return success_response(
        {
            "changes": changes,
            "asset": asset_to_dict(updated_asset),
        }
    )
