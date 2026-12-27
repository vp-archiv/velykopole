import os
import shutil
from PIL import Image, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
THUMBS_DIR = os.path.join(BASE_DIR, "thumbs")
FOLDERS = ["Вертеп", "Вулиці", "Церква", "Школа"]
EXTS = (".jpg", ".jpeg", ".png", ".webp")
MAX_SIZE = 500
QUALITY = 80


def main():
    # Очищаем старые миниатюры с неправильными именами
    if os.path.exists(THUMBS_DIR):
        shutil.rmtree(THUMBS_DIR)

    count = 0
    for folder in FOLDERS:
        src_folder = os.path.join(BASE_DIR, folder)
        if not os.path.isdir(src_folder):
            continue

        dst_folder = os.path.join(THUMBS_DIR, folder)
        os.makedirs(dst_folder, exist_ok=True)

        for filename in os.listdir(src_folder):
            if not filename.lower().endswith(EXTS):
                continue

            src_path = os.path.join(src_folder, filename)
            dst_path = os.path.join(dst_folder, filename)  # Точное оригинальное имя

            try:
                with Image.open(src_path) as img:
                    img = ImageOps.exif_transpose(img)
                    img.thumbnail((MAX_SIZE, MAX_SIZE), Image.Resampling.LANCZOS)

                    ext = os.path.splitext(filename)[1].lower()
                    if ext == ".png":
                        img.save(dst_path, "PNG", optimize=True)
                    else:
                        if img.mode in ("RGBA", "P"):
                            img = img.convert("RGB")
                        img.save(dst_path, "JPEG", quality=QUALITY, optimize=True)

                    count += 1
            except Exception as e:
                print(f"Ошибка с {src_path}: {e}")

    print(f"Готово! Создано миниатюр: {count}")


if __name__ == "__main__":
    main()
    input("\nНажмите Enter, чтобы закрыть...")