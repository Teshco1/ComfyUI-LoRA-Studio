from __future__ import annotations

from typing import List, Optional

from .database import Database
from .indexer import synchronize_lora_library
from .models import LoRAAsset
from .services.search import SearchEngine


class AssetManager:
    """
    LoRA Asset Manager çekirdeğinin tek giriş noktası.
    """

    def __init__(self) -> None:
        self.db = Database()
        self.search_engine = SearchEngine(self.db)
        self._logs: list[str] = []

    # ---------------------------------------------------------
    # Log
    # ---------------------------------------------------------

    def log(self, message: str) -> None:
        self._logs.append(message)

    def clear_logs(self) -> None:
        self._logs.clear()

    def get_logs(self) -> list[str]:
        return self._logs.copy()

    # ---------------------------------------------------------
    # Library
    # ---------------------------------------------------------

    def library_count(self) -> int:
        return len(self.db.list())

    def list_asset_names(self) -> list[str]:
        return self.db.list()

    def list_assets(
        self,
        limit: Optional[int] = None,
    ) -> List[LoRAAsset]:
        assets: list[LoRAAsset] = []

        names = self.db.list()

        if limit is not None:
            names = names[:limit]

        for name in names:
            asset = self.db.get(name)

            if asset is not None:
                assets.append(asset)

        return assets

    def get_asset(
        self,
        name: str,
    ) -> Optional[LoRAAsset]:
        return self.db.get(name)

    # ---------------------------------------------------------
    # Search
    # ---------------------------------------------------------

    def search(
        self,
        query: str,
    ) -> List[LoRAAsset]:
        return self.search_engine.search(query)

    # ---------------------------------------------------------
    # Editing
    # ---------------------------------------------------------

    def add_keyword(
        self,
        name: str,
        keyword: str,
    ) -> bool:
        asset = self.db.get(name)

        if asset is None:
            return False

        changed = self.db.add_user_keyword(
            name,
            keyword,
        )

        if changed:
            self.db.save()

        return bool(changed)

    def remove_keyword(
        self,
        name: str,
        keyword: str,
    ) -> bool:
        asset = self.db.get(name)

        if asset is None:
            return False

        changed = self.db.remove_user_keyword(
            name,
            keyword,
        )

        if changed:
            self.db.save()

        return bool(changed)

    def set_notes(
        self,
        name: str,
        notes: str,
    ) -> bool:
        asset = self.db.get(name)

        if asset is None:
            return False

        changed = self.db.set_notes(
            name,
            notes,
        )

        if changed:
            self.db.save()

        return bool(changed)

    def set_rating(
        self,
        name: str,
        rating: int,
    ) -> bool:
        asset = self.db.get(name)

        if asset is None:
            return False

        rating = max(
            0,
            min(5, int(rating)),
        )

        changed = self.db.set_rating(
            name,
            rating,
        )

        if changed:
            self.db.save()

        return bool(changed)

    def set_favorite(
        self,
        name: str,
        value: bool = True,
    ) -> bool:
        asset = self.db.get(name)

        if asset is None:
            return False

        changed = self.db.set_favorite(
            name,
            value,
        )

        if changed:
            self.db.save()

        return bool(changed)

    # ---------------------------------------------------------
    # Refresh
    # ---------------------------------------------------------

    def refresh(self) -> list[str]:
        self.clear_logs()
        self.log("Kütüphane taraması başladı.")

        try:
            sync_logs = synchronize_lora_library(
                self.db
            )

            for message in sync_logs:
                self.log(message)

            # Kaydedilmiş güncel JSON'u yeniden yükle.
            self.db.load()

            self.log("Kütüphane yenileme tamamlandı.")

        except Exception as error:
            self.log(
                f"Kütüphane yenileme hatası: {error}"
            )
            raise

        return self.get_logs()


if __name__ == "__main__":
    manager = AssetManager()

    print(f"LoRA count: {manager.library_count()}")

    print("\nRefresh:")
    for message in manager.refresh():
        print(f"- {message}")
