from safetensors import safe_open

def read_metadata(path):
    with safe_open(path, framework="pt") as f:
        return f.metadata() or {}

if __name__ == "__main__":
    from pathlib import Path

    lora = next((Path(__file__).parent.parent.parent / "models" / "loras").rglob("*.safetensors"))

    meta = read_metadata(lora)

    print(f"\nDosya: {lora.name}\n")
    print(f"Toplam metadata alanı: {len(meta)}\n")

    for key, value in meta.items():
        print("=" * 60)
        print(key)
        print("-" * 60)
        print(value)
        print()