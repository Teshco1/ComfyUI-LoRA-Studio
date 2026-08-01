from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..core.models import LoRAAsset


def effective_trigger_words(
    asset: LoRAAsset,
) -> list[str]:
    combined: list[str] = []
    seen: set[str] = set()

    sources = [
        asset.trigger_words,
        asset.keywords.get("user", []),
    ]

    for source in sources:
        if not isinstance(source, list):
            continue

        for value in source:
            cleaned = str(value).strip()

            if not cleaned:
                continue

            normalized = cleaned.casefold()

            if normalized in seen:
                continue

            seen.add(normalized)
            combined.append(cleaned)

    return combined


def preview_url(asset: LoRAAsset) -> str | None:
    if not asset.preview:
        return None

    return (
        "/lorastudio/preview?name="
        + quote(asset.name, safe="")
    )


def asset_to_dict(asset: LoRAAsset) -> dict[str, Any]:
    triggers = effective_trigger_words(asset)

    return {
        "name": asset.name,
        "filename": asset.filename,
        "path": asset.path,
        "sha256": asset.sha256,
        "favorite": asset.favorite,
        "rating": asset.rating,
        "preview": bool(asset.preview),
        "preview_url": preview_url(asset),
        "notes": asset.notes,
        "trigger_words": list(asset.trigger_words),
        "effective_trigger_words": triggers,
        "trigger_text": ", ".join(triggers),
        "keywords": {
            "metadata": asset.keywords.get(
                "metadata",
                [],
            ),
            "civitai": asset.keywords.get(
                "civitai",
                [],
            ),
            "user": asset.keywords.get(
                "user",
                [],
            ),
        },
        "source": asset.source,
    }


def asset_summary_to_dict(
    asset: LoRAAsset,
) -> dict[str, Any]:
    triggers = effective_trigger_words(asset)

    return {
        "name": asset.name,
        "filename": asset.filename,
        "path": asset.path,
        "favorite": asset.favorite,
        "rating": asset.rating,
        "preview": bool(asset.preview),
        "preview_url": preview_url(asset),
        "trigger_text": ", ".join(triggers),
    }
