import shutil
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
SUBFOLDERS = ["Вертеп", "Вулиці", "Церква", "Школа"]
EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_DIFF = 38.0  # Поріг схожості (чим менше число, тим точніший збіг)


def get_signature(path: Path):
    with Image.open(path) as img:
        img = img.convert("RGB").resize((32, 32), Image.Resampling.BILINEAR)
        return list(img.getdata())


def diff_score(sig1, sig2):
    total = 0
    for (r1, g1, b1), (r2, g2, b2) in zip(sig1, sig2):
        total += abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2)
    return total / (len(sig1) * 3)


def main():
    new_files = [
        p for p in BASE_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in EXTS
    ]

    old_files = []
    for folder in SUBFOLDERS:
        sub = BASE_DIR / folder
        if sub.exists():
            for p in sub.iterdir():
                if p.is_file() and p.suffix.lower() in EXTS:
                    old_files.append(p)

    print(f"Нових фото у корені color: {len(new_files)}")
    print(f"Малих фото у підпапках: {len(old_files)}\n")

    if not new_files or not old_files:
        print("Немає файлів для порівняння.")
        return

    new_sigs = {p: get_signature(p) for p in new_files}
    old_sigs = {p: get_signature(p) for p in old_files}

    # Рахуємо схожість між усіма парами
    pairs = []
    for nf, nsig in new_sigs.items():
        for of, osig in old_sigs.items():
            score = diff_score(nsig, osig)
            pairs.append((score, nf, of))

    pairs.sort(key=lambda x: x[0])

    used_new = set()
    used_old = set()
    replaced = 0

    for score, nf, of in pairs:
        if score > MAX_DIFF:
            break
        if nf in used_new or of in used_old:
            continue

        # Переміщуємо нове фото на місце старого з його назвою
        shutil.move(str(nf), str(of))
        used_new.add(nf)
        used_old.add(of)
        replaced += 1
        print(f"OK: {of.relative_to(BASE_DIR)}  <--  {nf.name} (різниця: {score:.1f})")

    print(f"\nУсього замінено: {replaced} фото.")
    left = len(new_files) - replaced
    if left > 0:
        print(f"Залишилося без пари в корені color: {left} фото (перевірте їх вручну).")


if __name__ == "__main__":
    main()
    input("\nНатисніть Enter, щоб закрити...")