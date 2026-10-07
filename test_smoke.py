"""Самопроверка основных сценариев. Запуск: python test_smoke.py"""

import tempfile
from pathlib import Path

from PIL import Image

from main import plan_targets
from src.config import OUTPUT_FOLDER_NAME
from src.file_utils import get_image_files, validate_path
from src.image_processor import ImageCompressor


def demo() -> None:
    """Проверяет очистку пути, обход папки, совпадение имён и сжатие."""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        out = base / "out"
        out.mkdir()
        photos = base / "Мои фото"
        (photos / OUTPUT_FOLDER_NAME).mkdir(parents=True)

        Image.new("RGB", (64, 64), "red").save(photos / "a.jpg")
        Image.new("RGBA", (64, 64), (0, 0, 0, 0)).save(photos / "a.png")
        Image.new("LA", (64, 64), (0, 0)).save(photos / "gray.png")
        Image.new("RGB", (64, 64), "blue").save(photos / OUTPUT_FOLDER_NAME / "old.jpg")
        exif = Image.Exif()
        exif[0x0112] = 6  # ориентация: повернуть на 90 градусов
        Image.new("RGB", (40, 20), "green").save(photos / "rotated.jpg", exif=exif)

        Image.new("I;16", (16, 16), 32768).save(photos / "scan16.png")
        Image.new("RGB", (16, 16), "red").save(photos / "p3.jpg", icc_profile=b"fake-profile")

        # Путь: кавычки, невидимый символ Windows, путь к файлу вместо папки
        assert validate_path(f'"{photos}"') == photos
        assert validate_path(f" '‪{photos}' ") == photos
        assert validate_path(str(photos / "a.jpg")) == photos

        # Обход: папка «Сжато» не попадает в список
        files = get_image_files(photos)
        assert sorted(f.name for f in files) == [
            "a.jpg", "a.png", "gray.png", "p3.jpg", "rotated.jpg", "scan16.png",
        ], files

        # Совпадение имён: a.jpg и a.png не затирают друг друга
        targets = plan_targets(files, photos, out)
        names = sorted(t.name for _, t in targets)
        assert names == [
            "a.jpg", "a_png.jpg", "gray.jpg", "p3.jpg", "rotated.jpg", "scan16.jpg",
        ], names

        compressor = ImageCompressor()
        for src, dst in targets:
            compressor.compress(src, dst, quality=50)
            assert dst.stat().st_size > 0, dst

        # Прозрачность RGBA и LA превращается в белый фон, а не в чёрный
        for name in ("a_png.jpg", "gray.jpg"):
            with Image.open(out / name) as img:
                assert min(img.convert("RGB").getpixel((0, 0))) > 240, name

        # 16-битный серый остаётся серым, а не становится белым
        with Image.open(out / "scan16.jpg") as img:
            assert 120 <= img.convert("L").getpixel((0, 0)) <= 136, img.getpixel((0, 0))

        # Цветовой профиль переносится в сжатый файл
        with Image.open(out / "p3.jpg") as img:
            assert img.info.get("icc_profile") == b"fake-profile"

        # EXIF-ориентация применена: 40x20 стало 20x40
        with Image.open(out / "rotated.jpg") as img:
            assert img.size == (20, 40), img.size

    print("OK")


if __name__ == "__main__":
    demo()
