"""
Photo Compressor - консольная утилита для сжатия фотографий.

Точка входа. Запуск: python main.py
"""

import shutil
import sys
import tempfile
from pathlib import Path
from typing import List, Set, Tuple

# Добавляем корень проекта в путь для импорта src
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.cli import (
    FileResult,
    ask_confirm,
    ask_path,
    ask_quality,
    print_error,
    print_found,
    print_info,
    print_summary,
    print_table,
    print_welcome,
    progress_bar,
    wait_exit,
)
from src.config import DEFAULT_OUTPUT_FORMAT
from src.exceptions import CompressionError, PathValidationError
from src.file_utils import ensure_output_dir, get_image_files, get_output_path
from src.image_processor import ImageCompressor

OUTPUT_EXT = ".jpg"


def plan_targets(image_files: List[Path], base: Path, out_dir: Path) -> List[Tuple[Path, Path]]:
    """Сопоставляет каждому исходному файлу путь результата без совпадений имён."""
    used: Set[str] = set()
    targets: List[Tuple[Path, Path]] = []
    for src in image_files:
        out = get_output_path(src, base, out_dir, OUTPUT_EXT)
        # a.png и a.jpg дали бы один a.jpg — добавляем исходное расширение к имени
        while str(out).lower() in used:
            out = out.with_name(f"{out.stem}_{src.suffix[1:]}{OUTPUT_EXT}")
        used.add(str(out).lower())
        targets.append((src, out))
    return targets


def compress_preview(
    compressor: ImageCompressor,
    targets: List[Tuple[Path, Path]],
    base: Path,
    quality: int,
) -> List[FileResult]:
    """
    Сжимает файлы во временную папку и печатает таблицу «было / станет».

    Returns:
        Результаты в том же порядке, что и targets.
    """
    results: List[FileResult] = []
    with progress_bar(len(targets), f"Сжатие, качество {quality}") as advance:
        for src, out in targets:
            name = str(src.relative_to(base))
            before = 0
            try:
                before = src.stat().st_size
                compressor.compress(src, out, quality=quality, output_format=DEFAULT_OUTPUT_FORMAT)
                results.append(FileResult(name, before, out.stat().st_size))
            except (CompressionError, OSError) as e:
                results.append(FileResult(name, before, None, str(e)))
            advance()
    print_table(results, quality)
    return results


def main() -> int:
    """Основная функция программы."""
    try:
        print_welcome()
        path = ask_path()
        image_files = get_image_files(path)

        if not image_files:
            print_info(f"В папке {path} не найдено изображений для сжатия.")
            return 0

        print_found(path, len(image_files))
        compressor = ImageCompressor()

        # Сжимаем один раз во временную папку: при согласии файлы только переносятся
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_dir = Path(tmp)
            targets = plan_targets(image_files, path, tmp_dir)
            quality = ask_quality()
            while True:
                results = compress_preview(compressor, targets, path, quality)
                if all(r.after is None for r in results):
                    print_error("Ни один файл не удалось сжать.")
                    return 1
                new_quality = ask_confirm()
                if new_quality is None:
                    break
                quality = new_quality

            output_dir = ensure_output_dir(path)
            moved = 0
            size_before = 0
            size_after = 0
            for (_, tmp_file), result in zip(targets, results):
                if result.after is None:
                    continue
                final = output_dir / tmp_file.relative_to(tmp_dir)
                try:
                    final.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(tmp_file), str(final))
                except OSError as e:
                    print_error(f"{result.name}: не удалось сохранить ({e})")
                    continue
                moved += 1
                size_before += result.before
                size_after += result.after

        failed_count = len(targets) - moved
        print_summary(moved, failed_count, output_dir, size_before, size_after)
        return 0 if failed_count == 0 else 1

    except (KeyboardInterrupt, EOFError):
        print_info("\nПрервано пользователем.")
        return 130
    except PathValidationError as e:
        print_error(str(e))
        return 1
    except Exception as e:
        print_error(str(e))
        return 1


if __name__ == "__main__":
    exit_code = main()
    wait_exit()
    sys.exit(exit_code)
