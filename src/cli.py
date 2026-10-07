"""Интерфейс командной строки для ввода и вывода."""

import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator, NamedTuple, Optional, Sequence

from rich import box
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.text import Text

from .config import DEFAULT_QUALITY
from .exceptions import PathValidationError
from .file_utils import validate_path

# Ответы на «Сжимаем?». Вторая половина — те же клавиши в английской раскладке:
# физическая клавиша «Н» там печатает «y», поэтому «y» здесь означает «нет».
_YES_ANSWERS = frozenset({"", "д", "да", "l", "lf"})
_NO_ANSWERS = frozenset({"н", "нет", "y", "ytn", "n"})

_NAME_WIDTH = 40


class FileResult(NamedTuple):
    """Результат сжатия одного файла для таблицы."""

    name: str
    before: int
    after: Optional[int]  # None — файл не удалось сжать
    error: str = ""


def _ensure_console_encoding() -> None:
    """Настраивает кодировку консоли для корректного отображения кириллицы в Windows."""
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass


_ensure_console_encoding()
console = Console(highlight=False)


def ask_path() -> Path:
    """Шаг 1: спрашивает путь к папке с фото, пока не получит существующий."""
    while True:
        raw = console.input(
            "[bold cyan]Шаг 1.[/] Путь к папке с фото [dim](Enter — текущая папка)[/]: "
        )
        try:
            return validate_path(raw)
        except PathValidationError as e:
            print_error(str(e))


def _parse_quality(value: str) -> Optional[int]:
    """Возвращает качество 1-100 или None, если ввод не подходит."""
    try:
        num = int(value.strip().rstrip("%"))
    except ValueError:
        return None
    return num if 1 <= num <= 100 else None


def ask_quality() -> int:
    """Шаг 2: спрашивает качество JPEG, пока не получит число 1-100."""
    while True:
        raw = console.input(
            "[bold cyan]Шаг 2.[/] Качество 1–100 "
            f"[dim](меньше число — меньше файл, Enter — {DEFAULT_QUALITY})[/]: "
        ).strip()
        if not raw:
            return DEFAULT_QUALITY
        quality = _parse_quality(raw)
        if quality is not None:
            return quality
        print_error("Введите целое число от 1 до 100.")


def ask_confirm() -> Optional[int]:
    """
    Спрашивает, сохранять ли результат.

    Returns:
        None — пользователь согласен, сжимаем.
        Число 1-100 — новое качество для повторного расчёта.
    """
    while True:
        raw = console.input(
            "[bold cyan]Сжимаем?[/] [dim](Enter — да, н — нет, число — другое качество)[/]: "
        ).strip().lower()
        if raw in _YES_ANSWERS:
            return None
        if raw in _NO_ANSWERS:
            return ask_quality()
        quality = _parse_quality(raw)
        if quality is not None:
            return quality
        print_error("Нажмите Enter, введите «н» или число от 1 до 100.")


def wait_exit() -> None:
    """Пауза перед выходом: иначе окно exe закрывается и итог не прочитать."""
    try:
        console.input("\n[dim]Нажмите Enter для выхода...[/]")
    except (EOFError, KeyboardInterrupt):
        pass


def format_size(size: int) -> str:
    """Форматирует размер файла в КБ или МБ."""
    if size < 1024 * 1024:
        return f"{size / 1024:.0f} КБ"
    return f"{size / 1024 / 1024:.2f} МБ"


def _diff_text(before: int, after: int) -> Text:
    """Изменение размера в процентах: -60% — файл стал легче на 60%."""
    if before <= 0:
        return Text("-")
    pct = (after - before) / before * 100
    return Text(f"{pct:+.0f}%", style="green" if pct < 0 else "red")


def _shorten(name: str) -> str:
    """Обрезает длинное имя слева, чтобы расширение осталось видно."""
    if len(name) <= _NAME_WIDTH:
        return name
    return "..." + name[-(_NAME_WIDTH - 3):]


@contextmanager
def progress_bar(total: int, description: str) -> Iterator[Callable[[], None]]:
    """
    Показывает полосу прогресса на время обработки.

    Yields:
        Функцию без аргументов: вызывается после каждого обработанного файла.
    """
    with Progress(
        TextColumn("[cyan]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(description, total=total)
        yield lambda: progress.advance(task)


def print_table(results: Sequence[FileResult], quality: int) -> None:
    """Выводит таблицу «было / станет» по каждому файлу и строку итогов."""
    ok = [r for r in results if r.after is not None]
    total_before = sum(r.before for r in ok)
    total_after = sum(r.after for r in ok)

    table = Table(
        title=f"Качество {quality}",
        title_style="bold",
        box=box.ROUNDED,
        header_style="bold cyan",
        footer_style="bold",
        show_footer=True,
    )
    table.add_column("№", justify="right", style="dim")
    table.add_column("Файл", footer=f"Итого файлов: {len(ok)}", no_wrap=True, overflow="ellipsis")
    table.add_column("Было", justify="right", footer=format_size(total_before))
    table.add_column("Станет", justify="right", footer=format_size(total_after))
    table.add_column("Разница", justify="right", footer=_diff_text(total_before, total_after))

    for number, result in enumerate(results, 1):
        if result.after is None:
            table.add_row(
                str(number),
                Text(_shorten(result.name), style="red"),
                format_size(result.before),
                "—",
                Text("ошибка", style="red"),
            )
        else:
            table.add_row(
                str(number),
                Text(_shorten(result.name)),
                format_size(result.before),
                format_size(result.after),
                _diff_text(result.before, result.after),
            )

    console.print()
    console.print(table)
    for result in results:
        if result.error:
            print_error(result.error)
    console.print()


def print_found(path: Path, count: int) -> None:
    """Выводит папку, с которой работает программа, и число найденных изображений."""
    console.print("[dim]Папка:[/]", Text(str(path)))
    console.print(f"Найдено изображений: [bold green]{count}[/]")
    console.print()


def print_summary(
    success_count: int,
    failed_count: int,
    output_dir: Optional[Path] = None,
    size_before: int = 0,
    size_after: int = 0,
) -> None:
    """Выводит итоговую сводку работы."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column()
    grid.add_column(overflow="fold")  # длинный путь переносится, а не обрезается
    grid.add_row("Сжато файлов", Text(str(success_count), style="bold green"))
    if size_before > 0:
        size_line = Text(f"{format_size(size_before)} → {format_size(size_after)}  ")
        size_line.append_text(_diff_text(size_before, size_after))
        grid.add_row("Размер", size_line)
    if failed_count > 0:
        grid.add_row("Ошибок", Text(str(failed_count), style="bold red"))
    if output_dir:
        grid.add_row("Папка", Text(str(output_dir)))

    console.print()
    console.print(Panel(
        grid,
        title="Готово",
        border_style="green" if failed_count == 0 else "yellow",
        expand=False,
        padding=(1, 2),
    ))


def print_error(message: str) -> None:
    """Выводит сообщение об ошибке."""
    console.print(f"[bold red]Ошибка:[/] {escape(message)}")


def print_info(message: str) -> None:
    """Выводит информационное сообщение."""
    console.print(escape(message))


def print_welcome() -> None:
    """Выводит приветственное сообщение."""
    console.print()
    console.print(Panel(
        "[bold cyan]Photo Compressor[/]\n"
        "сжатие фотографий в два шага\n\n"
        "[dim]Автор: Журавлев И.В. АО 'Международный аэропорт Сочи'\n"
        "ТГ: @Sochi10[/]",
        border_style="cyan",
        expand=False,
        padding=(1, 4),
    ))
    console.print()
