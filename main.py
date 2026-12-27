"""Application entry point for the radix conversion step demonstrator."""

from __future__ import annotations

import sys


def _enable_windows_dpi_awareness() -> None:
    """Keep text crisp on scaled Windows displays; harmless elsewhere."""

    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def create_app():
    import tkinter as tk

    from src.ui import ConverterApp

    root = tk.Tk()
    app = ConverterApp(root)
    return root, app


def run_self_check() -> tuple[bool, str]:
    """Run one deterministic end-to-end check without entering mainloop."""

    _enable_windows_dpi_awareness()
    root, app = create_app()
    root.withdraw()
    try:
        root.update_idletasks()
        result = app.current_result
        state = app.state
        ok = (
            result is not None
            and result.result == "1010.1"
            and len(result.steps) == 11
            and state is not None
            and state.index == 0
            and app.step_title_var.get() == "第 1 次除基"
        )
        summary = (
            f"input=10.5 base=10->2 result={result.result if result else '—'} "
            f"steps={len(result.steps) if result else 0} "
            f"state={'ready' if ok else 'failed'}"
        )
        return ok, summary
    finally:
        app.close()


def main(argv: list[str] | None = None) -> int:
    _enable_windows_dpi_awareness()
    args = sys.argv[1:] if argv is None else argv
    if "--self-check" in args:
        ok, summary = run_self_check()
        print(("SELF_CHECK_OK " if ok else "SELF_CHECK_FAILED ") + summary)
        return 0 if ok else 1
    root, _app = create_app()
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
