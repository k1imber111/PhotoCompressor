"""Интерфейс командной строки для ввода и вывода."""

import sys
from pathlib import Path
from typing import Optional

from .config import (
    DEFAULT_MAX_HEIGHT,
    DEFAULT_MAX_WIDTH,
    DEFAULT_OUTPUT_FORMAT,
    DEFAULT_QUALITY,
    OUTPUT_FORMATS,
)


def _ensure_console_encoding() -> None:
    """Настраивает кодировку консоли для корректного отображения кириллицы в Windows."""
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass


def get_user_input() -> dict:
    """
    Запрашивает у пользователя параметры сжатия.

    Returns:
        Словарь с ключами: path, quality, max_width, max_height, output_format.
    """
    _ensure_console_encoding()

    path_prompt = f"Путь к папке с фото [Enter = текущая папка]: "
    path_input = input(path_prompt).strip()
    path = Path(path_input) if path_input else Path.cwd()

    quality_prompt = f"Качество 1-100 [Enter = {DEFAULT_QUALITY}]: "
    quality_input = input(quality_prompt).strip()
    quality = _parse_int(quality_input, DEFAULT_QUALITY, 1, 100)

    width_prompt = f"Макс. ширина в пикселях, 0 = без ограничения [Enter = {DEFAULT_MAX_WIDTH}]: "
    width_input = input(width_prompt).strip()
    max_width = _parse_int(width_input, DEFAULT_MAX_WIDTH, 0, 99999)

    height_prompt = f"Макс. высота в пикселях, 0 = без ограничения [Enter = {DEFAULT_MAX_HEIGHT}]: "
    height_input = input(height_prompt).strip()
    max_height = _parse_int(height_input, DEFAULT_MAX_HEIGHT, 0, 99999)

    format_prompt = f"Формат вывода (jpeg/png/webp) [Enter = {DEFAULT_OUTPUT_FORMAT}]: "
    format_input = input(format_prompt).strip().lower()
    output_format = format_input if format_input in OUTPUT_FORMATS else DEFAULT_OUTPUT_FORMAT
    if output_format == "jpg":
        output_format = "jpeg"

    return {
        "path": path,
        "quality": quality,
        "max_width": max_width,
        "max_height": max_height,
        "output_format": output_format,
    }


def _parse_int(
    value: str,
    default: int,
    min_val: int,
    max_val: int,
) -> int:
    """Парсит целое число с проверкой диапазона."""
    if not value:
        return default
    try:
        num = int(value)
        return max(min_val, min(max_val, num))
    except ValueError:
        return default


def print_progress(current: int, total: int, filename: str) -> None:
    """Выводит прогресс обработки."""
    _ensure_console_encoding()
    pct = (current / total * 100) if total > 0 else 0
    print(f"  [{current}/{total}] ({pct:.0f}%) {filename}")


def print_summary(
    success_count: int,
    failed_count: int,
    output_dir: Optional[Path] = None,
) -> None:
    """Выводит итоговую сводку работы."""
    _ensure_console_encoding()
    print()
    print("=" * 50)
    print("Готово!")
    print(f"  Успешно сжато: {success_count}")
    if failed_count > 0:
        print(f"  Ошибок: {failed_count}")
    if output_dir:
        print(f"  Результат сохранён в: {output_dir}")
    print("=" * 50)


def print_error(message: str) -> None:
    """Выводит сообщение об ошибке."""
    _ensure_console_encoding()
    print(f"Ошибка: {message}", file=sys.stderr)


def print_info(message: str) -> None:
    """Выводит информационное сообщение."""
    _ensure_console_encoding()
    print(message)


def print_welcome() -> None:
    """Выводит приветственное сообщение."""
    _ensure_console_encoding()
    print()
    print("=" * 50)
    print("  Photo Compressor - сжатие фотографий")
    print("=" * 50)
    print()
