"""Константы и настройки по умолчанию."""

# Поддерживаемые форматы изображений (расширения в нижнем регистре)
SUPPORTED_INPUT_FORMATS = frozenset({
    ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif",
    ".bmp", ".tiff", ".tif", ".gif",
})

# Имя папки для сжатых изображений
OUTPUT_FOLDER_NAME = "Сжато"

# Значения по умолчанию
DEFAULT_QUALITY = 85
DEFAULT_MAX_WIDTH = 0
DEFAULT_MAX_HEIGHT = 0
DEFAULT_OUTPUT_FORMAT = "jpeg"

# Допустимые форматы вывода
OUTPUT_FORMATS = frozenset({"jpeg", "jpg", "png", "webp"})
