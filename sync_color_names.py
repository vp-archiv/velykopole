import shutil
from pathlib import Path
from PIL import Image, ImageOps

BASE_DIR = Path(r"C:\Users\ROX\Documents\GitHub\velykopole")
COLOR_ROOT = BASE_DIR / "color"
CHAPTERS = ("Вертеп", "Вулиці", "Церква", "Школа")
EXTS = {".jpg", ".jpeg", ".png", ".webp"}

# Максимальна різниця для автоперейменування (підбирається під 32x32 RGB-сигнатуру)
MAX_DIFF = 45.0
WARN_DIFF = 38.0        # Вище цього порогу виводить [ПЕРЕВІР] для ручної звірки
DRY_RUN = False          # Спочатку True: покаже план перейменувань. Постав False для застосування.
BACKUP_CONFLICTS = True # Зберігає існуючий цільовий файл у _backup_color/<Розділ>/ перед заміною


def signature(path: Path):
    with Image.open(path) as img:
        small = ImageOps.exif_transpose(img).convert("RGB").resize(
            (32, 32), Image.Resampling.BILINEAR
        )
        if hasattr(small, "get_flattened_data"):
            return list(small.get_flattened_data())
        return list(small.getdata())


def diff_score(s1, s2):
    total = sum(
        abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2)
        for (r1, g1, b1), (r2, g2, b2) in zip(s1, s2)
    )
    return total / (len(s1) * 3)


def list_images(folder: Path):
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in EXTS
    )


def main():
    backup_root = BASE_DIR / "_backup_color"
    total_matched = 0
    total_unmatched = 0
    total_warnings = 0

    for chapter in CHAPTERS:
        orig_files = list_images(BASE_DIR / chapter)
        color_files = list_images(COLOR_ROOT / chapter)

        if not color_files:
            continue

        orig_by_stem = {p.stem.lower(): p for p in orig_files}
        exact_files = [cf for cf in color_files if cf.stem.lower() in orig_by_stem]
        remaining_color = [cf for cf in color_files if cf.stem.lower() not in orig_by_stem]
        exact_count = len(exact_files)

        if not remaining_color:
            print(f"[{chapter}] Усі {exact_count} кольорових вже збігаються з оригіналами.")
            continue

        used_orig_stems = {cf.stem.lower() for cf in exact_files}
        candidate_origs = [p for p in orig_files if p.stem.lower() not in used_orig_stems]

        if not candidate_origs:
            print(f"[{chapter}] Залишилось {len(remaining_color)} зайвих кольорових без вільних оригіналів.")
            total_unmatched += len(remaining_color)
            continue

        orig_sigs = {p: signature(p) for p in candidate_origs}
        color_sigs = {p: signature(p) for p in remaining_color}

        pairs = sorted(
            (diff_score(color_sigs[cf], orig_sigs[of]), cf, of)
            for cf in remaining_color
            for of in candidate_origs
        )

        used_cf = set()
        used_of = set()
        chapter_matched = 0

        for score, cf, of in pairs:
            if score > MAX_DIFF:
                break
            if cf in used_cf or of in used_of:
                continue

            used_cf.add(cf)
            used_of.add(of)
            chapter_matched += 1
            total_matched += 1

            target_path = cf.parent / f"{of.stem}.jpg"
            conflict = target_path.exists() and target_path != cf
            tag = "[DRY]" if DRY_RUN else "OK"
            extra = []
            if score > WARN_DIFF:
                extra.append("ПЕРЕВІР")
                total_warnings += 1
            if conflict:
                extra.append("БЕКАП_КОНФЛІКТУ")

            suffix = f" ({', '.join(extra)})" if extra else ""
            print(f"{tag} [{chapter}] {cf.name}  ->  {target_path.name} (різниця: {score:.1f}){suffix}")

            if not DRY_RUN:
                if conflict:
                    if BACKUP_CONFLICTS:
                        b_dir = backup_root / chapter
                        b_dir.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(target_path), str(b_dir / target_path.name))
                    else:
                        target_path.unlink()

                if cf.suffix.lower() == ".jpg":
                    shutil.move(str(cf), str(target_path))
                else:
                    with Image.open(cf) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB")
                        im.save(target_path, "JPEG", quality=88, optimize=True)
                    cf.unlink()

        unmatched_files = [cf for cf in remaining_color if cf not in used_cf]
        unmatched_here = len(unmatched_files)
        total_unmatched += unmatched_here
        print(f"[{chapter}] Точних: {exact_count}, зіставлено: {chapter_matched}, без пари: {unmatched_here}")
        for uf in unmatched_files:
            print(f"  [БЕЗ ПАРИ] {chapter}/{uf.name}")

    print(f"\nПідсумок: зіставлено {total_matched}, попереджень {total_warnings}, без пари {total_unmatched}.")


if __name__ == "__main__":
    main()
    input("\nНатисніть Enter, щоб закрити...")