"""Обработка и сжатие изображений."""

from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps, UnidentifiedImageError

from .config import OUTPUT_FORMATS
from .exceptions import CompressionError, UnsupportedFormatError

# Регистрация поддержки HEIC/HEIF (опционально, если pillow-heif установлен)
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIF_AVAILABLE = True
except ImportError:
    HEIF_AVAILABLE = False


class ImageCompressor:
    """Класс для сжатия изображений с поддержкой различных форматов."""

    def __init__(self) -> None:
        """Инициализация компрессора."""
        pass

    def compress(
        self,
        image_path: Path,
        output_path: Path,
        quality: int = 85,
        max_width: int = 0,
        max_height: int = 0,
        output_format: str = "jpeg",
    ) -> None:
        """
        Сжимает изображение и сохраняет в указанный путь.

        Args:
            image_path: Путь к исходному изображению.
            output_path: Путь для сохранения сжатого изображения.
            quality: Качество сжатия (1-100) для JPEG/WebP.
            max_width: Максимальная ширина (0 = без ограничения).
            max_height: Максимальная высота (0 = без ограничения).
            output_format: Формат вывода (jpeg, png, webp).

        Raises:
            CompressionError: При ошибке обработки.
            UnsupportedFormatError: При неподдерживаемом формате вывода.
        """
        output_format = output_format.lower().strip()
        if output_format not in OUTPUT_FORMATS:
            raise UnsupportedFormatError(f"Неподдерживаемый формат вывода: {output_format}")

        if output_format == "jpg":
            output_format = "jpeg"

        if image_path.suffix.lower() in (".heic", ".heif") and not HEIF_AVAILABLE:
            raise CompressionError(
                f"{image_path.name}: для HEIC нужен пакет pillow-heif (pip install pillow-heif)"
            )

        try:
            with Image.open(image_path) as img:
                # Применяем EXIF-ориентацию, иначе вертикальные фото сохранятся повёрнутыми
                img = ImageOps.exif_transpose(img)

                # Цветовой профиль (Display P3 у iPhone): без него цвета после сжатия тускнеют
                icc_profile = img.info.get("icc_profile") if img.mode in ("RGB", "RGBA") else None

                # 16-битный серый: convert() обрезает значения выше 255 до белого
                if img.mode.startswith("I"):
                    img = img.point(lambda x: x * (1 / 256)).convert("L")

                # JPEG не хранит прозрачность: кладём изображение на белый фон
                if output_format == "jpeg":
                    if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
                        img = img.convert("RGBA")
                        background = Image.new("RGB", img.size, (255, 255, 255))
                        background.paste(img, mask=img.getchannel("A"))
                        img = background
                    elif img.mode not in ("RGB", "L"):
                        img = img.convert("RGB")

                # Ресайз с сохранением пропорций
                if max_width > 0 or max_height > 0:
                    img = self._resize_preserve_aspect(img, max_width, max_height)

                # Параметры сохранения
                save_kwargs: dict = {}
                if output_format in ("jpeg", "webp"):
                    save_kwargs["quality"] = max(1, min(100, quality))
                if output_format == "jpeg":
                    save_kwargs["optimize"] = True
                if icc_profile:
                    save_kwargs["icc_profile"] = icc_profile

                img.save(output_path, format=output_format.upper(), **save_kwargs)

        except UnidentifiedImageError as e:
            raise CompressionError(
                f"{image_path.name}: файл повреждён или не является изображением"
            ) from e
        except OSError as e:
            raise CompressionError(f"Не удалось обработать {image_path.name}: {e}") from e
        except Exception as e:
            raise CompressionError(f"Ошибка при сжатии {image_path.name}: {e}") from e

    def _resize_preserve_aspect(
        self,
        img: Image.Image,
        max_width: int,
        max_height: int,
    ) -> Image.Image:
        """
        Изменяет размер изображения с сохранением пропорций.

        Args:
            img: Исходное изображение.
            max_width: Максимальная ширина (0 = не ограничивать).
            max_height: Максимальная высота (0 = не ограничивать).

        Returns:
            Изображение с новым размером (или исходное, если ресайз не нужен).
        """
        width, height = img.size
        if max_width <= 0 and max_height <= 0:
            return img

        new_width = width
        new_height = height

        if max_width > 0 and width > max_width:
            ratio = max_width / width
            new_width = max_width
            new_height = int(height * ratio)
        if max_height > 0 and new_height > max_height:
            ratio = max_height / new_height
            new_height = max_height
            new_width = int(new_width * ratio)

        if (new_width, new_height) == (width, height):
            return img

        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
