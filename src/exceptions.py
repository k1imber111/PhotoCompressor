"""Кастомные исключения для модуля сжатия изображений."""


class ImageProcessorError(Exception):
    """Базовое исключение для ошибок обработки изображений."""

    pass


class UnsupportedFormatError(ImageProcessorError):
    """Формат изображения не поддерживается."""

    pass


class PathValidationError(ImageProcessorError):
    """Ошибка валидации пути (не существует, нет доступа и т.д.)."""

    pass


class CompressionError(ImageProcessorError):
    """Ошибка при сжатии изображения."""

    pass
