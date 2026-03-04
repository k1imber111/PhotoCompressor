"""
Photo Compressor - консольная утилита для сжатия фотографий.

Точка входа. Запуск: python main.py
"""

import sys
from pathlib import Path

# Добавляем корень проекта в путь для импорта src
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.cli import (
    get_user_input,
    print_error,
    print_info,
    print_progress,
    print_summary,
    print_welcome,
)
from src.exceptions import CompressionError, PathValidationError
from src.file_utils import ensure_output_dir, get_image_files, get_output_path, validate_path
from src.image_processor import ImageCompressor


def main() -> int:
    """Основная функция программы."""
    success_count = 0
    failed_count = 0
    output_dir = None

    try:
        print_welcome()
        params = get_user_input()

        path = validate_path(str(params["path"]))
        image_files = get_image_files(path)

        if not image_files:
            print_info("В указанной папке не найдено изображений для сжатия.")
            return 0

        print_info(f"Найдено изображений: {len(image_files)}")
        output_dir = ensure_output_dir(path)
        compressor = ImageCompressor()

        output_ext = ".jpg" if params["output_format"] == "jpeg" else f".{params['output_format']}"
        total = len(image_files)

        for i, image_path in enumerate(image_files, 1):
            try:
                out_path = get_output_path(
                    image_path,
                    path,
                    output_dir,
                    output_ext,
                )
                compressor.compress(
                    image_path,
                    out_path,
                    quality=params["quality"],
                    max_width=params["max_width"],
                    max_height=params["max_height"],
                    output_format=params["output_format"],
                )
                success_count += 1
                print_progress(i, total, image_path.name)
            except (CompressionError, OSError) as e:
                failed_count += 1
                print_error(f"{image_path.name}: {e}")
                print_progress(i, total, f"{image_path.name} (ошибка)")

        print_summary(success_count, failed_count, output_dir)
        return 0 if failed_count == 0 else 1

    except KeyboardInterrupt:
        print()
        print_info("Прервано пользователем.")
        if output_dir is not None:
            print_summary(success_count, failed_count, output_dir)
        return 130
    except PathValidationError as e:
        print_error(str(e))
        return 1
    except Exception as e:
        print_error(str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
