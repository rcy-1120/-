"""Regenerate documentation screenshots for the Tkinter app.

Optional developer tool: requires Pillow (only for screen capture, not runtime).
Usage: python scripts/capture_screenshots.py --out-dir docs/screenshots
"""

from __future__ import annotations

import argparse
import ctypes
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _dpi_aware() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default=str(ROOT / "docs" / "screenshots"))
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import ImageGrab
    except ImportError:
        print("需要安装 Pillow 才能截图：python -m pip install pillow")
        return 1

    _dpi_aware()
    import tkinter as tk

    from src.ui import ConverterApp

    root = tk.Tk()
    app = ConverterApp(root)
    root.attributes("-topmost", True)
    root.update_idletasks()
    root.update()

    def capture(name: str) -> None:
        for _ in range(3):
            root.update_idletasks()
            root.update()
            time.sleep(0.12)
        x = root.winfo_rootx()
        y = root.winfo_rooty()
        w = root.winfo_width()
        h = root.winfo_height()
        image = ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)
        target = out_dir / name
        image.save(target)
        print(f"saved {target} ({w}x{h})")

    app.load_example("binary_fraction")
    app.go_first()
    capture("01_main_integer_step.png")

    app.go_next()
    capture("02_integer_remainders.png")

    app.go_previous()
    while app.state is not None and app.state.index < len(app.current_result.integer_steps):
        app.go_next()
    capture("03_fraction_step.png")

    app.go_last()
    capture("04_verification.png")

    app.load_example("truncating")
    if app.state is not None:
        app.state.go_to(min(5, app.state.total_steps - 1))
        app._refresh_step_view()
    capture("05_truncated_approximation.png")

    app.run_conversion("A.8", 16, 2, 12)
    app.go_last()
    capture("06_hex_to_binary.png")

    app.run_conversion("102", 2, 10, 12)
    capture("07_invalid_input.png")

    app.load_example("truncating")
    app.go_last()
    capture("08_truncated_verification.png")

    app.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
