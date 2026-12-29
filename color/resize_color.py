import os
from PIL import Image, ImageOps, ImageDraw, ImageFont

# Папка color, у якій лежить сам скрипт
COLOR_DIR = os.path.dirname(os.path.abspath(__file__))
# Корінь репозиторію velykopole (на рівень вище)
REPO_DIR = os.path.dirname(COLOR_DIR)

CHAPTERS = ("Школа", "Вулиці", "Церква", "Вертеп")
SKIP_DIRS = {".git", ".github", "__pycache__", "_backup_color"}

MAX_SIZE = 900
JPEG_QUALITY = 85
WATERMARK_TEXT = "vp-archiv.github.io/velykopole"
OPACITY = 95  # Прозорість: 70 — м'якше, 95 — чітко читається, 130 — дуже яскраво
ANGLE = 30    # Кут нахилу в градусах
ROWS = 3      # Кількість рядків водяного знаку на фото
ALLOWED_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def load_font(size):
    font_candidates = [
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "arial.ttf",
    ]
    for path in font_candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_font(draw, text, target_width):
    size = 48
    while size > 14:
        font = load_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if (bbox[2] - bbox[0]) <= target_width:
            return font
        size -= 2
    return load_font(14)


def add_diagonal_watermark(img):
    rgba = img.convert("RGBA")
    w, h = rgba.size

    diag = int((w**2 + h**2) ** 0.5)
    txt_layer = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
    draw = ImageDraw.Draw(txt_layer)

    font = fit_font(draw, WATERMARK_TEXT, int(w * 0.65))

    bbox = draw.textbbox((0, 0), WATERMARK_TEXT, font=font)
    text_w = bbox[2] - bbox[0]

    # Рівномірно розподіляємо рівно ROWS рядків по висоті кадру
    step_y = max(1, int(min(w, h) / ROWS))
    step_x = text_w + int(w * 0.14)

    center_y = diag // 2
    start_y = center_y - ((ROWS - 1) * step_y) // 2

    for row_idx in range(ROWS):
        y = start_y + row_idx * step_y
        offset_x = (step_x // 2) if (row_idx % 2 == 1) else 0
        for x in range(-text_w + offset_x, diag + text_w, step_x):
            draw.text((x + 2, y + 2), WATERMARK_TEXT, font=font, fill=(0, 0, 0, int(OPACITY * 0.85)))
            draw.text((x, y), WATERMARK_TEXT, font=font, fill=(255, 255, 255, OPACITY))

    rotated = txt_layer.rotate(ANGLE, resample=Image.Resampling.BICUBIC)
    left = (diag - w) // 2
    top = (diag - h) // 2
    cropped = rotated.crop((left, top, left + w, top + h))

    return Image.alpha_composite(rgba, cropped).convert("RGB")


def collect_orig_stems_by_chapter():
    stems_by_chapter = {}
    for chapter in CHAPTERS:
        orig_dir = os.path.join(REPO_DIR, chapter)
        stems = set()
        if os.path.isdir(orig_dir):
            for name in os.listdir(orig_dir):
                full = os.path.join(orig_dir, name)
                if os.path.isfile(full) and name.lower().endswith(ALLOWED_EXTS):
                    stems.add(os.path.splitext(name)[0].lower())
        stems_by_chapter[chapter.lower()] = stems
    return stems_by_chapter


def resize_images():
    orig_by_chapter = collect_orig_stems_by_chapter()
    processed = 0
    skipped_already_done = 0
    unmatched = 0

    color_abs = os.path.abspath(COLOR_DIR)

    for root, dirs, files in os.walk(COLOR_DIR):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel_dir = os.path.relpath(os.path.abspath(root), color_abs)
        top_chapter = "" if rel_dir == "." else rel_dir.split(os.sep)[0].lower()
        orig_stems = orig_by_chapter.get(top_chapter)

        for filename in sorted(files):
            ext = os.path.splitext(filename)[1].lower()
            if ext not in ALLOWED_EXTS:
                continue

            src_path = os.path.join(root, filename)
            base_name = os.path.splitext(filename)[0]
            dst_path = os.path.join(root, base_name + ".jpg")

            try:
                with Image.open(src_path) as img:
                    img = ImageOps.exif_transpose(img)

                    # Якщо файл уже .jpg і має розмір <= 900 px — він уже оброблений, пропускаємо
                    if ext == ".jpg" and max(img.width, img.height) <= MAX_SIZE:
                        skipped_already_done += 1
                        continue

                    if img.mode in ("RGBA", "P"):
                        img = img.convert("RGB")

                    img.thumbnail((MAX_SIZE, MAX_SIZE), Image.Resampling.LANCZOS)
                    img = add_diagonal_watermark(img)
                    img.save(dst_path, "JPEG", quality=JPEG_QUALITY, optimize=True)

                if os.path.abspath(src_path) != os.path.abspath(dst_path) and os.path.exists(src_path):
                    os.remove(src_path)

                if orig_stems is not None and base_name.lower() not in orig_stems:
                    unmatched += 1
                    print(f"[УВАГА] Перейменуй під оригінал (немає пари): {os.path.join(rel_dir, base_name + '.jpg')}")

                processed += 1
                print(f"Готово: {os.path.relpath(dst_path, color_abs)}")

            except Exception as e:
                print(f"Помилка з {src_path}: {e}")

    print(f"\nОброблено нових фото: {processed}")
    print(f"Пропущено вже готових (<= {MAX_SIZE}px): {skipped_already_done}")
    if unmatched:
        print(f"Без пари в оригіналах (потрібен sync_color_names.py): {unmatched}")


if __name__ == "__main__":
    resize_images()
    input("\nНатисніть Enter, щоб закрити...")