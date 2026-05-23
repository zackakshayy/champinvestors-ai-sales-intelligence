import sys
import os
from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()

def setup_logger(log_file: str = None, level: str = "INFO") -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{module}</cyan> | {message}",
        level=level,
        colorize=True,
    )
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        logger.add(
            log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {module} | {message}",
            level=level,
            rotation="50 MB",
        )

def print_banner(title: str, subtitle: str = "") -> None:
    text = Text(title, style="bold white")
    if subtitle:
        text.append(f"\n{subtitle}", style="dim white")
    console.print(Panel(text, style="bold blue", expand=False))

def print_section(title: str) -> None:
    console.print(f"\n[bold cyan]{'─'*60}[/bold cyan]")
    console.print(f"[bold yellow]  {title}[/bold yellow]")
    console.print(f"[bold cyan]{'─'*60}[/bold cyan]")

def print_success(msg: str) -> None:
    console.print(f"[bold green]  ✓ {msg}[/bold green]")

def print_warning(msg: str) -> None:
    console.print(f"[bold yellow]  ⚠ {msg}[/bold yellow]")

def print_info(msg: str) -> None:
    console.print(f"[dim]  → {msg}[/dim]")
