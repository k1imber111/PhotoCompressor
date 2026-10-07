"""Утилиты для работы с файлами и путями."""

import os
from pathlib import Path
from typing import List

from .config import OUTPUT_FOLDER_NAME, SUPPORTED_INPUT_FORMATS
from .exceptions import PathValidationError


def validate_path(path: str) -> Path:
    """
    Проверяет существование и доступность пути.

    Args:
        path: Путь к директории как его ввёл пользователь (допустимы кавычки).
            Пустая строка — текущая папка, путь к файлу — папка этого файла.

    Returns:
        Объект Path с абсолютным путём.

    Raises:
        PathValidationError: Если путь не существует или недоступен.
    """
    # Убираем кавычки и невидимые символы, которые Windows добавляет при копировании пути
    cleaned = path.strip(" \t\r\n\"'‪‬‎‏﻿")
    try:
        resolved = Path(cleaned).resolve() if cleaned else Path.cwd()
        exists = resolved.exists()
        if exists and resolved.is_file():
            resolved = resolved.parent
    except (OSError, ValueError) as e:
        raise PathValidationError(f"Некорректный путь: {cleaned}") from e
    if not exists:
        raise PathValidationError(f"Путь не существует: {resolved}")
    if not resolved.is_dir():
        raise PathValidationError(f"Путь не является директорией: {resolved}")
    if not os.access(resolved, os.R_OK):
        raise PathValidationError(f"Нет прав на чтение: {resolved}")
    return resolved


def get_image_files(path: Path, recursive: bool = True) -> List[Path]:
    """
    Находит все файлы изображений в указанной директории.

    Args:
        path: Путь к директории.
        recursive: Искать во вложенных папках.

    Returns:
        Список путей к файлам изображений.
    """
    result: List[Path] = []
    if recursive:
        for root, dirs, files in os.walk(path):
            # Не заходим в папку с результатами прошлых запусков
            dirs[:] = [d for d in dirs if d != OUTPUT_FOLDER_NAME]
            for name in files:
                ext = Path(name).suffix.lower()
                if ext in SUPPORTED_INPUT_FORMATS:
                    result.append(Path(root) / name)
    else:
        for item in path.iterdir():
            if item.is_file() and item.suffix.lower() in SUPPORTED_INPUT_FORMATS:
                result.append(item)
    return sorted(result)


def ensure_output_dir(base_path: Path) -> Path:
    """
    Создаёт папку для сжатых изображений в базовом каталоге.

    Args:
        base_path: Базовый путь (каталог с исходными фото).

    Returns:
        Путь к созданной папке "Сжато".

    Raises:
        PathValidationError: Если не удалось создать папку.
    """
    output_dir = base_path / OUTPUT_FOLDER_NAME
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        if not os.access(output_dir, os.W_OK):
            raise PathValidationError(f"Нет прав на запись в: {output_dir}")
        return output_dir
    except OSError as e:
        raise PathValidationError(f"Не удалось создать папку {output_dir}: {e}") from e


def get_output_path(
    original_path: Path,
    base_path: Path,
    output_dir: Path,
    output_ext: str,
) -> Path:
    """
    Формирует путь для сохранения сжатого изображения.

    Сохраняет относительную структуру подпапок внутри "Сжато",
    чтобы пользователь мог найти файл в той же иерархии.

    Args:
        original_path: Путь к исходному файлу.
        base_path: Базовый каталог (корень поиска).
        output_dir: Папка "Сжато".
        output_ext: Расширение выходного файла (например, .jpg).

    Returns:
        Путь для сохранения сжатого файла.
    """
    try:
        rel = original_path.relative_to(base_path)
    except ValueError:
        rel = Path(original_path.name)
    # Сохраняем структуру подпапок
    rel_parent = rel.parent
    new_name = original_path.stem + output_ext
    if rel_parent == Path("."):
        return output_dir / new_name
    target_subdir = output_dir / rel_parent
    target_subdir.mkdir(parents=True, exist_ok=True)
    return target_subdir / new_name
