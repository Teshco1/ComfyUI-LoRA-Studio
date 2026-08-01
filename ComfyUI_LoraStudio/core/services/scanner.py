from pathlib import Path


def scan_loras(lora_folder):
    """
    LoRA klasörünü tarar ve tüm .safetensors dosyalarını döndürür.
    """

    folder = Path(lora_folder)

    if not folder.exists():
        raise FileNotFoundError(folder)

    loras = []

    for file in folder.rglob("*.safetensors"):
        loras.append({
            "name": file.stem,
            "filename": file.name,
            "path": str(file),
            "size_mb": round(file.stat().st_size / (1024 * 1024), 2),
        })

    loras.sort(key=lambda x: x["name"].lower())

    return loras


if __name__ == "__main__":

    root = Path(__file__).parent.parent.parent

    lora_dir = root / "models" / "loras"

    loras = scan_loras(lora_dir)

    print(f"\nToplam {len(loras)} LoRA bulundu.\n")

    for lora in loras:
        print(
            f"{lora['name']} "
            f"({lora['size_mb']} MB)"
        )