from __future__ import annotations

from pathlib import Path
from typing import Iterable

import folder_paths

from ..database import Database
from ..models import LoRAAsset


SUPPORTED_EXTENSIONS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".avif",
)


class PreviewService:
    """
    LoRA dosyasının yanında bulunan yerel önizleme görselini bulur.

    Arama sırası örneği:
        model.png
        model.jpg
        model.preview.png
        model_preview.webp
        model-preview.jpeg
        model.safetensors.preview.png
    """

    def __init__(self, database: Database) -> None:
        self.database = database

    # ---------------------------------------------------------

    def scan_all(self) -> dict[str, int]:
        found = 0
        missing = 0
        changed = 0

        for name in self.database.list():
            asset = self.database.get(name)

            if asset is None:
                continue

            old_preview = asset.preview
            preview_path = self.resolve(asset)

            if preview_path is None:
                missing += 1

                if old_preview:
                    asset.preview = None
                    changed += 1

                continue

            found += 1
            preview_text = str(preview_path)

            if old_preview != preview_text:
                asset.preview = preview_text
                changed += 1

        if changed:
            self.database.save()

        return {
            "found": found,
            "missing": missing,
            "changed": changed,
            "total": found + missing,
        }

    # ---------------------------------------------------------

    def resolve(self, asset: LoRAAsset) -> Path | None:
        saved_path = self._validate_preview_path(
            asset.preview
        )

        if saved_path is not None:
            return saved_path

        lora_path = self._resolve_lora_path(asset)

        if lora_path is None:
            return None

        for candidate in self._candidate_paths(lora_path):
            if candidate.is_file():
                return candidate.resolve()

        # Linux gibi büyük/küçük harfe duyarlı sistemlerde de
        # dosya adını case-insensitive eşleştir.
        parent = lora_path.parent

        try:
            available = {
                child.name.casefold(): child
                for child in parent.iterdir()
                if child.is_file()
            }
        except OSError:
            return None

        for candidate in self._candidate_paths(lora_path):
            match = available.get(
                candidate.name.casefold()
            )

            if match is not None:
                return match.resolve()

        return None

    # ---------------------------------------------------------

    def get_preview_path(
        self,
        asset: LoRAAsset,
    ) -> Path | None:
        preview_path = self.resolve(asset)

        if preview_path is None:
            return None

        if preview_path.suffix.casefold() not in SUPPORTED_EXTENSIONS:
            return None

        return preview_path

    # ---------------------------------------------------------

    @staticmethod
    def _validate_preview_path(
        value: str | None,
    ) -> Path | None:
        if not value:
            return None

        path = Path(value)

        if (
            path.is_file()
            and path.suffix.casefold()
            in SUPPORTED_EXTENSIONS
        ):
            return path.resolve()

        return None

    # ---------------------------------------------------------

    @staticmethod
    def _resolve_lora_path(
        asset: LoRAAsset,
    ) -> Path | None:
        candidates = [
            asset.path,
            asset.filename,
        ]

        for candidate in candidates:
            if not candidate:
                continue

            full_path = folder_paths.get_full_path(
                "loras",
                str(candidate),
            )

            if full_path:
                path = Path(full_path)

                if path.is_file():
                    return path.resolve()

        # Eski indekslerde mutlak yol tutulmuş olabilir.
        for candidate in candidates:
            if not candidate:
                continue

            path = Path(str(candidate))

            if path.is_file():
                return path.resolve()

        return None

    # ---------------------------------------------------------

    @staticmethod
    def _candidate_paths(
        lora_path: Path,
    ) -> Iterable[Path]:
        parent = lora_path.parent
        stem = lora_path.stem
        filename = lora_path.name

        bases = (
            stem,
            f"{stem}.preview",
            f"{stem}_preview",
            f"{stem}-preview",
            f"{filename}.preview",
        )

        seen: set[str] = set()

        for base in bases:
            for extension in SUPPORTED_EXTENSIONS:
                candidate = parent / f"{base}{extension}"
                normalized = str(candidate).casefold()

                if normalized in seen:
                    continue

                seen.add(normalized)
                yield candidate
