from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional


PROJECT_ROOT = Path(__file__).resolve().parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from core.manager import AssetManager
from core.models import LoRAAsset


APP_NAME = "ComfyUI LoRA Asset Manager"
APP_VERSION = "0.2.0"
PAGE_SIZE = 20


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def pause() -> None:
    input("\nDevam etmek için Enter'a basın...")


def print_header(title: Optional[str] = None) -> None:
    print("=" * 64)
    print(f"{APP_NAME} v{APP_VERSION}")

    if title:
        print("-" * 64)
        print(title)

    print("=" * 64)


def format_rating(rating: int) -> str:
    rating = max(0, min(5, int(rating)))
    return "★" * rating + "☆" * (5 - rating)


def get_keyword_list(
    asset: LoRAAsset,
    group_name: str,
) -> list[str]:
    group = asset.keywords.get(group_name, [])

    if not isinstance(group, list):
        return []

    return [
        str(item)
        for item in group
        if str(item).strip()
    ]


def print_asset_summary(
    index: int,
    asset: LoRAAsset,
) -> None:
    favorite = "★" if asset.favorite else " "
    rating = format_rating(asset.rating)

    print(
        f"{index:>3}) [{favorite}] "
        f"{asset.name} | {rating}"
    )


def print_asset_details(asset: LoRAAsset) -> None:
    clear_screen()
    print_header("LoRA Detayları")

    print(f"Ad            : {asset.name}")
    print(f"Dosya         : {asset.filename}")
    print(f"Yol           : {asset.path}")
    print(f"SHA256        : {asset.sha256 or '-'}")
    print(f"Kaynak        : {asset.source or 'unknown'}")
    print(
        f"Favori        : "
        f"{'Evet' if asset.favorite else 'Hayır'}"
    )
    print(
        f"Puan          : "
        f"{format_rating(asset.rating)} "
        f"({asset.rating}/5)"
    )
    print(f"Preview       : {asset.preview or '-'}")

    print("\nNotlar")
    print("-" * 64)
    print(
        asset.notes.strip()
        if asset.notes.strip()
        else "-"
    )

    print("\nTrigger Words")
    print("-" * 64)

    if asset.trigger_words:
        for trigger in asset.trigger_words:
            print(f"- {trigger}")
    else:
        print("-")

    keyword_groups = (
        ("metadata", "Metadata Keywords"),
        ("civitai", "CivitAI Keywords"),
        ("user", "Kullanıcı Keywords"),
    )

    for group_name, group_title in keyword_groups:
        print(f"\n{group_title}")
        print("-" * 64)

        keywords = get_keyword_list(
            asset,
            group_name,
        )

        if keywords:
            for keyword in keywords:
                print(f"- {keyword}")
        else:
            print("-")


def edit_asset_menu(
    manager: AssetManager,
    asset: LoRAAsset,
) -> None:
    while True:
        updated_asset = manager.get_asset(asset.name)

        if updated_asset is None:
            print("\nLoRA kaydı bulunamadı.")
            pause()
            return

        asset = updated_asset

        clear_screen()
        print_header(f"Düzenle: {asset.name}")

        user_keywords = get_keyword_list(
            asset,
            "user",
        )

        print(f"Notlar       : {asset.notes or '-'}")
        print(f"Puan         : {asset.rating}/5")
        print(
            f"Favori       : "
            f"{'Evet' if asset.favorite else 'Hayır'}"
        )
        print(
            "Anahtar kelimeler: "
            + (
                ", ".join(user_keywords)
                if user_keywords
                else "-"
            )
        )

        print("\n1) Anahtar kelime ekle")
        print("2) Anahtar kelime sil")
        print("3) Not değiştir")
        print("4) Puan değiştir")
        print("5) Favori aç/kapat")
        print("6) Detayları göster")
        print("0) Geri")

        choice = input("\nSeçim: ").strip()

        if choice == "1":
            keyword = input(
                "Yeni anahtar kelime: "
            ).strip()

            if keyword:
                manager.add_keyword(
                    asset.name,
                    keyword,
                )
                print(
                    f'\n"{keyword}" anahtar kelimesi eklendi.'
                )
                pause()

        elif choice == "2":
            if not user_keywords:
                print(
                    "\nSilinecek kullanıcı anahtar "
                    "kelimesi bulunmuyor."
                )
                pause()
                continue

            print("\nKullanıcı anahtar kelimeleri:")

            for index, keyword in enumerate(
                user_keywords,
                start=1,
            ):
                print(f"{index}) {keyword}")

            selection = input(
                "\nSilinecek numara veya kelime: "
            ).strip()

            if not selection:
                continue

            keyword_to_remove = selection

            try:
                keyword_index = int(selection) - 1

                if 0 <= keyword_index < len(user_keywords):
                    keyword_to_remove = (
                        user_keywords[keyword_index]
                    )
            except ValueError:
                pass

            manager.remove_keyword(
                asset.name,
                keyword_to_remove,
            )

            print(
                f'\n"{keyword_to_remove}" '
                "anahtar kelimesi silindi."
            )
            pause()

        elif choice == "3":
            print(
                "\nMevcut not:"
                f"\n{asset.notes or '-'}"
            )

            notes = input(
                "\nYeni not "
                "(boş bırakırsan not silinir): "
            )

            manager.set_notes(
                asset.name,
                notes.strip(),
            )

            print("\nNot kaydedildi.")
            pause()

        elif choice == "4":
            rating_text = input(
                "Puan (0-5): "
            ).strip()

            try:
                rating = int(rating_text)
            except ValueError:
                print("\nGeçerli bir sayı girilmedi.")
                pause()
                continue

            manager.set_rating(
                asset.name,
                rating,
            )

            print(
                f"\nPuan "
                f"{max(0, min(5, rating))}/5 "
                "olarak kaydedildi."
            )
            pause()

        elif choice == "5":
            new_value = not asset.favorite

            manager.set_favorite(
                asset.name,
                new_value,
            )

            print(
                "\nFavori durumu: "
                f"{'Açık' if new_value else 'Kapalı'}"
            )
            pause()

        elif choice == "6":
            print_asset_details(asset)
            pause()

        elif choice == "0":
            return


def select_asset(
    assets: list[LoRAAsset],
) -> Optional[LoRAAsset]:
    if not assets:
        return None

    selection = input(
        "\nDetay için sıra numarası girin "
        "(geri dönmek için Enter): "
    ).strip()

    if not selection:
        return None

    try:
        index = int(selection)
    except ValueError:
        print("\nGeçersiz seçim.")
        pause()
        return None

    if index < 1 or index > len(assets):
        print("\nSeçim liste aralığının dışında.")
        pause()
        return None

    return assets[index - 1]


def open_asset(
    manager: AssetManager,
    asset: LoRAAsset,
) -> None:
    print_asset_details(asset)

    edit_choice = input(
        "\nDüzenlemek için E, "
        "geri dönmek için Enter: "
    ).strip().lower()

    if edit_choice == "e":
        edit_asset_menu(
            manager,
            asset,
        )


def browse_menu(manager: AssetManager) -> None:
    page = 0

    while True:
        assets = manager.list_assets()
        total = len(assets)

        if total == 0:
            clear_screen()
            print_header("LoRA Kütüphanesi")
            print(
                "Kütüphanede kayıtlı LoRA bulunamadı."
            )
            pause()
            return

        total_pages = (
            total + PAGE_SIZE - 1
        ) // PAGE_SIZE

        if page >= total_pages:
            page = total_pages - 1

        start = page * PAGE_SIZE
        end = min(
            start + PAGE_SIZE,
            total,
        )

        page_assets = assets[start:end]

        clear_screen()
        print_header(
            f"LoRA Kütüphanesi — "
            f"Sayfa {page + 1}/{total_pages}"
        )

        print(f"Toplam LoRA: {total}\n")

        for position, asset in enumerate(
            page_assets,
            start=1,
        ):
            print_asset_summary(
                position,
                asset,
            )

        print("\nKomutlar:")
        print("  [Numara] Detay")
        print("  N        Sonraki sayfa")
        print("  P        Önceki sayfa")
        print("  Q        Ana menü")

        command = input(
            "\nSeçim: "
        ).strip().lower()

        if command == "q":
            return

        if command == "n":
            if page + 1 < total_pages:
                page += 1
            continue

        if command == "p":
            if page > 0:
                page -= 1
            continue

        try:
            selected_index = int(command)
        except ValueError:
            continue

        if 1 <= selected_index <= len(page_assets):
            selected_asset = page_assets[
                selected_index - 1
            ]

            open_asset(
                manager,
                selected_asset,
            )


def search_menu(manager: AssetManager) -> None:
    while True:
        clear_screen()
        print_header("LoRA Arama")

        query = input(
            "Arama kelimesi girin "
            "(geri dönmek için Enter): "
        ).strip()

        if not query:
            return

        results = manager.search(query)

        clear_screen()
        print_header(
            f'Arama Sonuçları: "{query}"'
        )

        if not results:
            print("Sonuç bulunamadı.")
            pause()
            continue

        print(
            f"{len(results)} sonuç bulundu.\n"
        )

        visible_results = results[:100]

        for index, asset in enumerate(
            visible_results,
            start=1,
        ):
            print_asset_summary(
                index,
                asset,
            )

        if len(results) > len(visible_results):
            print(
                f"\nİlk "
                f"{len(visible_results)} "
                "sonuç gösteriliyor."
            )

        selected = select_asset(
            visible_results,
        )

        if selected is not None:
            open_asset(
                manager,
                selected,
            )


def refresh_library(
    manager: AssetManager,
) -> None:
    clear_screen()
    print_header("Kütüphane Yenileniyor")

    try:
        logs = manager.refresh()

        for log_message in logs:
            print(f"- {log_message}")

        print(
            f"\nToplam LoRA: "
            f"{manager.library_count()}"
        )

    except Exception as error:
        print(
            "Kütüphane yenilenirken "
            f"hata oluştu:\n{error}"
        )

    pause()


def main() -> None:
    try:
        manager = AssetManager()

    except Exception as error:
        clear_screen()
        print_header("Başlatma Hatası")
        print(
            "Asset Manager başlatılamadı."
        )
        print(f"\nHata:\n{error}")
        pause()
        return

    while True:
        clear_screen()
        print_header()

        print(
            f"Toplam LoRA: "
            f"{manager.library_count()}\n"
        )

        print("1) LoRA listesini aç")
        print("2) LoRA ara")
        print("3) Kütüphaneyi yenile")
        print("0) Çıkış")

        selection = input(
            "\nSeçim: "
        ).strip()

        if selection == "1":
            browse_menu(manager)

        elif selection == "2":
            search_menu(manager)

        elif selection == "3":
            refresh_library(manager)

        elif selection == "0":
            clear_screen()
            print(
                "LoRA Asset Manager kapatıldı."
            )
            break


if __name__ == "__main__":
    main()
