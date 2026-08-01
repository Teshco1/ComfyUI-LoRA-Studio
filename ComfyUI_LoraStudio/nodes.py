from __future__ import annotations

from typing import Any

import comfy.sd
import comfy.utils
import folder_paths

from .core.database import Database
from .core.models import LoRAAsset


class LoraStudioAssetLoader:
    """
    LoRA Studio veritabanındaki bir LoRA'yı seçer ve
    MODEL/CLIP üzerine uygular.
    """

    def __init__(self) -> None:
        self.loaded_lora: tuple[str, Any, Any] | None = None

    @classmethod
    def _get_database(cls) -> Database:
        return Database()

    @classmethod
    def _get_asset_names(cls) -> list[str]:
        database = cls._get_database()
        names = database.list()

        if not names:
            return ["LoRA bulunamadı"]

        return names

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (
                    "MODEL",
                    {
                        "tooltip": (
                            "LoRA uygulanacak diffusion modeli."
                        )
                    },
                ),
                "clip": (
                    "CLIP",
                    {
                        "tooltip": (
                            "LoRA uygulanacak CLIP modeli."
                        )
                    },
                ),
                "asset_name": (
                    cls._get_asset_names(),
                    {
                        "tooltip": (
                            "LoRA Studio veritabanından "
                            "bir LoRA seçin."
                        )
                    },
                ),
                "strength_model": (
                    "FLOAT",
                    {
                        "default": 1.0,
                        "min": -100.0,
                        "max": 100.0,
                        "step": 0.01,
                    },
                ),
                "strength_clip": (
                    "FLOAT",
                    {
                        "default": 1.0,
                        "min": -100.0,
                        "max": 100.0,
                        "step": 0.01,
                    },
                ),
            }
        }

    RETURN_TYPES = (
        "MODEL",
        "CLIP",
        "STRING",
        "STRING",
        "STRING",
    )

    RETURN_NAMES = (
        "model",
        "clip",
        "trigger_words",
        "notes",
        "lora_name",
    )

    FUNCTION = "load_asset"

    CATEGORY = "LoRA Studio"

    DESCRIPTION = (
        "LoRA Studio veritabanındaki bir LoRA'yı seçer, "
        "MODEL ve CLIP üzerine uygular."
    )

    def load_asset(
        self,
        model,
        clip,
        asset_name: str,
        strength_model: float,
        strength_clip: float,
    ):
        if asset_name == "LoRA bulunamadı":
            raise RuntimeError(
                "LoRA Studio veritabanında kayıt bulunamadı."
            )

        database = Database()
        asset = database.get(asset_name)

        if asset is None:
            raise RuntimeError(
                f"LoRA Studio kaydı bulunamadı: {asset_name}"
            )

        lora_name = self._resolve_lora_name(asset)

        trigger_words = self._format_trigger_words(asset)
        notes = asset.notes.strip()
        display_name = asset.name

        if strength_model == 0 and strength_clip == 0:
            return (
                model,
                clip,
                trigger_words,
                notes,
                display_name,
            )

        lora_path = folder_paths.get_full_path_or_raise(
            "loras",
            lora_name,
        )

        lora = None
        lora_metadata = None

        if self.loaded_lora is not None:
            cached_path = self.loaded_lora[0]

            if cached_path == lora_path:
                lora = self.loaded_lora[1]
                lora_metadata = self.loaded_lora[2]
            else:
                self.loaded_lora = None

        if lora is None:
            lora, lora_metadata = comfy.utils.load_torch_file(
                lora_path,
                safe_load=True,
                return_metadata=True,
            )

            self.loaded_lora = (
                lora_path,
                lora,
                lora_metadata,
            )

        model_lora, clip_lora = comfy.sd.load_lora_for_models(
            model,
            clip,
            lora,
            strength_model,
            strength_clip,
            lora_metadata=lora_metadata,
        )

        return (
            model_lora,
            clip_lora,
            trigger_words,
            notes,
            display_name,
        )

    @staticmethod
    def _resolve_lora_name(asset: LoRAAsset) -> str:
        """
        JSON içindeki filename veya path alanını ComfyUI'nin
        lora listesindeki göreli dosya adıyla eşleştirir.
        """

        available_loras = folder_paths.get_filename_list("loras")

        candidates = [
            asset.filename,
            asset.path,
        ]

        normalized_available = {
            str(item).replace("\\", "/").casefold(): item
            for item in available_loras
        }

        for candidate in candidates:
            if not candidate:
                continue

            normalized_candidate = (
                str(candidate)
                .replace("\\", "/")
                .casefold()
            )

            direct_match = normalized_available.get(
                normalized_candidate
            )

            if direct_match is not None:
                return direct_match

        filename = str(asset.filename or "").replace(
            "\\",
            "/",
        )

        for available in available_loras:
            normalized_available_name = (
                str(available)
                .replace("\\", "/")
                .casefold()
            )

            if normalized_available_name.endswith(
                filename.casefold()
            ):
                return available

        raise FileNotFoundError(
            "LoRA dosyası ComfyUI models/loras "
            "klasöründe bulunamadı.\n"
            f"Asset: {asset.name}\n"
            f"Dosya: {asset.filename}\n"
            f"Yol: {asset.path}"
        )

    @staticmethod
    def _format_trigger_words(
        asset: LoRAAsset,
    ) -> str:
        combined_words: list[str] = []

        for word in asset.trigger_words:
            cleaned = str(word).strip()

            if (
                cleaned
                and cleaned.casefold()
                not in {
                    existing.casefold()
                    for existing in combined_words
                }
            ):
                combined_words.append(cleaned)

        user_keywords = asset.keywords.get("user", [])

        if isinstance(user_keywords, list):
            for word in user_keywords:
                cleaned = str(word).strip()

                if (
                    cleaned
                    and cleaned.casefold()
                    not in {
                        existing.casefold()
                        for existing in combined_words
                    }
                ):
                    combined_words.append(cleaned)

        return ", ".join(combined_words)

class LoraStudioPromptBuilder:
    """
    LoRA trigger kelimelerini ve kullanıcı promptunu
    tek bir pozitif prompt metninde birleştirir.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "trigger_low": (
                    "STRING",
                    {
                        "default": "",
                        "forceInput": True,
                        "tooltip": (
                            "LOW LoRA trigger_words çıkışını bağlayın."
                        ),
                    },
                ),
                "trigger_high": (
                    "STRING",
                    {
                        "default": "",
                        "forceInput": True,
                        "tooltip": (
                            "HIGH LoRA trigger_words çıkışını bağlayın."
                        ),
                    },
                ),
                "user_prompt": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "placeholder": (
                            "Kullanıcının pozitif promptu..."
                        ),
                    },
                ),
            },
            "optional": {
                "prefix": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "placeholder": (
                            "Prompt başına eklenecek metin..."
                        ),
                    },
                ),
                "suffix": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "placeholder": (
                            "Prompt sonuna eklenecek metin..."
                        ),
                    },
                ),
                "separator": (
                    [
                        "comma",
                        "comma_space",
                        "space",
                        "newline",
                    ],
                    {
                        "default": "comma_space",
                    },
                ),
                "remove_duplicates": (
                    "BOOLEAN",
                    {
                        "default": True,
                        "label_on": "Evet",
                        "label_off": "Hayır",
                    },
                ),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("positive_prompt",)

    FUNCTION = "build_prompt"
    CATEGORY = "LoRA Studio"
    DESCRIPTION = (
        "LOW ve HIGH LoRA trigger kelimelerini kullanıcı "
        "promptuyla birleştirir."
    )

    def build_prompt(
        self,
        trigger_low: str,
        trigger_high: str,
        user_prompt: str,
        prefix: str = "",
        suffix: str = "",
        separator: str = "comma_space",
        remove_duplicates: bool = True,
    ):
        separator_map = {
            "comma": ",",
            "comma_space": ", ",
            "space": " ",
            "newline": "\n",
        }

        selected_separator = separator_map.get(
            separator,
            ", ",
        )

        sections = [
            prefix,
            trigger_low,
            trigger_high,
            user_prompt,
            suffix,
        ]

        cleaned_sections: list[str] = []

        for section in sections:
            cleaned = str(section or "").strip()

            if cleaned:
                cleaned_sections.append(cleaned)

        combined = selected_separator.join(cleaned_sections)

        if remove_duplicates:
            combined = self._remove_duplicate_terms(
                combined,
                selected_separator,
            )

        return (combined,)

    @staticmethod
    def _remove_duplicate_terms(
        text: str,
        separator: str,
    ) -> str:
        if not text:
            return ""

        if separator == "\n":
            parts = text.splitlines()
        elif separator == " ":
            parts = text.split()
        else:
            parts = text.split(",")

        unique_parts: list[str] = []
        seen: set[str] = set()

        for part in parts:
            cleaned = part.strip()

            if not cleaned:
                continue

            normalized = cleaned.casefold()

            if normalized in seen:
                continue

            seen.add(normalized)
            unique_parts.append(cleaned)

        return separator.join(unique_parts)
NODE_CLASS_MAPPINGS = {
    "LoraStudioAssetLoader": LoraStudioAssetLoader,
    "LoraStudioPromptBuilder": LoraStudioPromptBuilder,
}


NODE_DISPLAY_NAME_MAPPINGS = {
    "LoraStudioAssetLoader": "LoRA Asset Loader",
    "LoraStudioPromptBuilder": "LoRA Prompt Builder",
}
