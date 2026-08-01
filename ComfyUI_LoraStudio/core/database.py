from __future__ import annotations

import json
from pathlib import Path

from .models import LoRAAsset


class Database:
    def __init__(self) -> None:
        # ComfyUI_LoraStudio/
        self.plugin_path = Path(__file__).resolve().parent.parent

        self.cache_path = self.plugin_path / "cache"
        self.cache_path.mkdir(parents=True, exist_ok=True)

        self.index_file = self.cache_path / "lora_index.json"

        # name -> LoRAAsset
        self.data: dict[str, LoRAAsset] = {}

        self.load()

    # ---------------------------------------------------------

    def load(self) -> None:
        self.data = {}

        if not self.index_file.exists():
            return

        try:
            content = self.index_file.read_text(
                encoding="utf8"
            ).strip()

            if not content:
                return

            raw = json.loads(content)

            if not isinstance(raw, dict):
                raise ValueError(
                    "lora_index.json kök yapısı "
                    "bir JSON nesnesi olmalıdır."
                )

        except (
            json.JSONDecodeError,
            UnicodeDecodeError,
            OSError,
            ValueError,
        ) as error:
            print(
                "[Database] Index dosyası okunamadı: "
                f"{error}"
            )
            return

        for name, item in raw.items():
            if not isinstance(name, str):
                continue

            if not isinstance(item, dict):
                continue

            try:
                asset_data = {
                    "name": name,
                    **item,
                }

                asset = LoRAAsset.from_dict(asset_data)

                # Eski veya eksik kayıtlara karşı güvenlik
                if not isinstance(asset.keywords, dict):
                    asset.keywords = {}

                asset.keywords.setdefault("metadata", [])
                asset.keywords.setdefault("civitai", [])
                asset.keywords.setdefault("user", [])

                if not isinstance(asset.trigger_words, list):
                    asset.trigger_words = []

                self.data[name] = asset

            except (TypeError, ValueError) as error:
                print(
                    f"[Database] Kayıt atlandı: "
                    f"{name} — {error}"
                )

    # ---------------------------------------------------------

    def save(self) -> None:
        raw: dict[str, dict] = {}

        for name, asset in self.data.items():
            raw[name] = asset.to_dict()

        temporary_file = self.index_file.with_suffix(
            ".json.tmp"
        )

        try:
            temporary_file.write_text(
                json.dumps(
                    raw,
                    indent=4,
                    ensure_ascii=False,
                ),
                encoding="utf8",
            )

            temporary_file.replace(self.index_file)

        except OSError as error:
            print(
                "[Database] Index dosyası kaydedilemedi: "
                f"{error}"
            )

            if temporary_file.exists():
                try:
                    temporary_file.unlink()
                except OSError:
                    pass

            raise

    # ---------------------------------------------------------

    def list(self) -> list[str]:
        return sorted(
            self.data.keys(),
            key=str.lower,
        )

    # ---------------------------------------------------------

    def get(self, name: str) -> LoRAAsset | None:
        return self.data.get(name)

    # ---------------------------------------------------------

    def add(self, asset: LoRAAsset) -> None:
        self.data[asset.name] = asset

    # ---------------------------------------------------------

    def delete(self, name: str) -> bool:
        if name not in self.data:
            return False

        del self.data[name]
        self.save()

        return True

    # ---------------------------------------------------------

    def add_user_keyword(
        self,
        name: str,
        keyword: str,
    ) -> bool:
        asset = self.get(name)

        if asset is None:
            return False

        keyword = keyword.strip()

        if not keyword:
            return False

        user_keywords = asset.keywords.setdefault(
            "user",
            [],
        )

        normalized_keyword = keyword.casefold()

        already_exists = any(
            str(existing).casefold() == normalized_keyword
            for existing in user_keywords
        )

        if already_exists:
            return False

        user_keywords.append(keyword)
        user_keywords.sort(key=str.lower)

        return True

    # ---------------------------------------------------------

    def remove_user_keyword(
        self,
        name: str,
        keyword: str,
    ) -> bool:
        asset = self.get(name)

        if asset is None:
            return False

        user_keywords = asset.keywords.setdefault(
            "user",
            [],
        )

        normalized_keyword = keyword.strip().casefold()

        for existing in list(user_keywords):
            if str(existing).casefold() == normalized_keyword:
                user_keywords.remove(existing)
                return True

        return False

    # ---------------------------------------------------------

    def set_notes(
        self,
        name: str,
        notes: str,
    ) -> bool:
        asset = self.get(name)

        if asset is None:
            return False

        asset.notes = notes
        return True

    # ---------------------------------------------------------

    def set_preview(
        self,
        name: str,
        preview: str | None,
    ) -> bool:
        asset = self.get(name)

        if asset is None:
            return False

        asset.preview = preview
        return True

    # ---------------------------------------------------------

    def set_rating(
        self,
        name: str,
        rating: int,
    ) -> bool:
        asset = self.get(name)

        if asset is None:
            return False

        asset.rating = max(
            0,
            min(5, int(rating)),
        )

        return True

    # ---------------------------------------------------------

    def set_favorite(
        self,
        name: str,
        favorite: bool = True,
    ) -> bool:
        asset = self.get(name)

        if asset is None:
            return False

        asset.favorite = bool(favorite)
        return True


# ------------------------------------------------------------------

if __name__ == "__main__":
    db = Database()

    print()
    print("LoRA Count:", len(db.list()))

    if db.list():
        first_name = db.list()[0]
        asset = db.get(first_name)

        print()
        print(asset)

        db.add_user_keyword(
            first_name,
            "test",
        )
        db.set_notes(
            first_name,
            "Database v0.2 Test",
        )
        db.set_rating(
            first_name,
            5,
        )
        db.save()

        print()
        print("Saved successfully.")
