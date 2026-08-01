from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from safetensors import safe_open

from .models import LoRAAsset

if TYPE_CHECKING:
    from .database import Database


# core/indexer.py
# parents[0] = core
# parents[1] = ComfyUI_LoraStudio
# parents[2] = custom_nodes
# parents[3] = ComfyUI
COMFYUI_ROOT = Path(__file__).resolve().parents[3]

if str(COMFYUI_ROOT) not in sys.path:
    sys.path.insert(0, str(COMFYUI_ROOT))

import folder_paths


def calculate_sha256(
    file_path: Path,
    chunk_size: int = 1024 * 1024,
) -> str:
    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)

    return digest.hexdigest()


def read_safetensors_metadata(file_path: Path) -> dict[str, Any]:
    try:
        with safe_open(
            str(file_path),
            framework="pt",
            device="cpu",
        ) as file:
            metadata = file.metadata() or {}

        if isinstance(metadata, dict):
            return metadata

    except Exception as error:
        print(
            f"[Indexer] Metadata okunamadı: "
            f"{file_path.name} — {error}"
        )

    return {}


def get_fresh_lora_names() -> list[str]:
    """
    ComfyUI'nin kayıtlı bütün LoRA klasörlerini önbelleğe
    takılmadan yeniden tarar.
    """

    try:
        names, _, _ = folder_paths.get_filename_list_(
            "loras"
        )
        return list(names)

    except Exception:
        # ComfyUI sürümünde iç fonksiyon değişirse
        # normal public fonksiyona geri dön.
        return folder_paths.get_filename_list("loras")


def normalize_path(value: str | Path | None) -> str:
    if not value:
        return ""

    return str(value).replace("\\", "/").casefold()


def get_file_signature(
    file_path: Path,
) -> dict[str, int]:
    stat = file_path.stat()

    return {
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
    }


def get_saved_signature(
    asset: LoRAAsset,
) -> dict[str, int] | None:
    if not isinstance(asset.metadata, dict):
        return None

    studio_data = asset.metadata.get(
        "_lora_studio_file",
    )

    if not isinstance(studio_data, dict):
        return None

    size = studio_data.get("size")
    mtime_ns = studio_data.get("mtime_ns")

    if not isinstance(size, int):
        return None

    if not isinstance(mtime_ns, int):
        return None

    return {
        "size": size,
        "mtime_ns": mtime_ns,
    }


def set_file_signature(
    metadata: dict[str, Any],
    signature: dict[str, int],
) -> None:
    metadata["_lora_studio_file"] = {
        "size": signature["size"],
        "mtime_ns": signature["mtime_ns"],
    }


def asset_matches_relative_path(
    asset: LoRAAsset,
    relative_name: str,
) -> bool:
    relative_normalized = normalize_path(relative_name)
    asset_path = normalize_path(asset.path)
    asset_filename = normalize_path(asset.filename)

    if asset_path == relative_normalized:
        return True

    # Eski scanner mutlak yol kaydetmiş olabilir.
    if asset_path.endswith("/" + relative_normalized):
        return True

    # Kök klasördeki eski kayıtlar için.
    if (
        "/" not in relative_normalized
        and asset_filename == relative_normalized
    ):
        return True

    return False


def make_unique_asset_name(
    relative_name: str,
    used_names: set[str],
) -> str:
    relative_path = Path(relative_name)

    base_name = relative_path.stem
    candidate = base_name

    if candidate.casefold() not in used_names:
        used_names.add(candidate.casefold())
        return candidate

    # Aynı isimli dosyalar farklı klasörlerde bulunuyorsa
    # alt klasörü de isme ekle.
    candidate = str(
        relative_path.with_suffix("")
    ).replace("\\", "/")

    suffix = 2
    original_candidate = candidate

    while candidate.casefold() in used_names:
        candidate = f"{original_candidate} ({suffix})"
        suffix += 1

    used_names.add(candidate.casefold())
    return candidate


def synchronize_lora_library(
    database: Database,
) -> list[str]:
    logs: list[str] = []

    old_assets = list(database.data.values())
    fresh_lora_names = get_fresh_lora_names()

    logs.append(
        f"ComfyUI {len(fresh_lora_names)} LoRA dosyası gördü."
    )

    old_by_sha: dict[str, LoRAAsset] = {}

    for asset in old_assets:
        if asset.sha256:
            old_by_sha[asset.sha256.casefold()] = asset

    new_data: dict[str, LoRAAsset] = {}
    used_old_ids: set[int] = set()
    used_names: set[str] = set()

    added_count = 0
    renamed_count = 0
    updated_count = 0

    for relative_name in fresh_lora_names:
        full_path_string = folder_paths.get_full_path(
            "loras",
            relative_name,
        )

        if not full_path_string:
            logs.append(
                f"Dosya yolu çözülemedi: {relative_name}"
            )
            continue

        full_path = Path(full_path_string)
        signature = get_file_signature(full_path)

        existing_asset: LoRAAsset | None = None

        # Önce kayıtlı yol üzerinden eşleştir.
        for candidate in old_assets:
            if id(candidate) in used_old_ids:
                continue

            if asset_matches_relative_path(
                candidate,
                relative_name,
            ):
                existing_asset = candidate
                break

        sha256_value = ""

        if existing_asset is not None:
            saved_signature = get_saved_signature(
                existing_asset
            )

            if (
                saved_signature == signature
                and existing_asset.sha256
            ):
                sha256_value = existing_asset.sha256
            else:
                sha256_value = calculate_sha256(full_path)
                updated_count += 1

        else:
            # Yol eşleşmediyse ad değiştirilmiş olabilir.
            sha256_value = calculate_sha256(full_path)

            renamed_asset = old_by_sha.get(
                sha256_value.casefold()
            )

            if (
                renamed_asset is not None
                and id(renamed_asset) not in used_old_ids
            ):
                existing_asset = renamed_asset
                renamed_count += 1

        asset_name = make_unique_asset_name(
            relative_name,
            used_names,
        )

        if existing_asset is None:
            metadata = read_safetensors_metadata(
                full_path
            )

            asset_data = {
                "name": asset_name,
                "filename": full_path.name,
                "path": relative_name,
                "sha256": sha256_value,
                "favorite": False,
                "rating": 0,
                "preview": None,
                "notes": "",
                "trigger_words": [],
                "keywords": {
                    "metadata": [],
                    "civitai": [],
                    "user": [],
                },
                "metadata": metadata,
                "source": "unknown",
            }

            asset = LoRAAsset.from_dict(asset_data)
            added_count += 1

        else:
            used_old_ids.add(id(existing_asset))

            # Kullanıcının favori, puan, not, keyword ve
            # preview bilgileri korunur.
            asset_data = existing_asset.to_dict()

            asset_data.update({
                "name": asset_name,
                "filename": full_path.name,
                "path": relative_name,
                "sha256": sha256_value,
            })

            asset = LoRAAsset.from_dict(asset_data)

        if not isinstance(asset.metadata, dict):
            asset.metadata = {}

        set_file_signature(
            asset.metadata,
            signature,
        )

        new_data[asset.name] = asset

    removed_count = len(old_assets) - len(used_old_ids)

    # Yeni bulunan kayıtlar eski listede olmadığı için çıkar.
    removed_count = max(
        0,
        removed_count - added_count,
    )

    database.data = new_data
    database.save()

    logs.append(f"Yeni eklenen: {added_count}")
    logs.append(f"Adı/yolu değişen: {renamed_count}")
    logs.append(f"İçeriği güncellenen: {updated_count}")
    logs.append(f"Artık bulunmayan: {removed_count}")
    logs.append(f"Toplam indeks: {len(new_data)}")

    return logs
