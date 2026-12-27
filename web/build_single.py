"""Build or verify the single-file offline HTML demo from modular web sources."""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "进位制转换步骤演示器.html"


def build_html() -> str:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "styles.css").read_text(encoding="utf-8")
    core_js = (ROOT / "core.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    report_js = (ROOT / "report.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    app_js = (ROOT / "app.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")

    html = html.replace(
        '<link rel="stylesheet" href="styles.css">',
        "<style>\n" + css + "\n</style>",
    )
    html = html.replace(
        '  <script src="core.js"></script>\n  <script src="report.js"></script>\n  <script src="app.js"></script>',
        "  <script>\n"
        + core_js
        + "\n  </script>\n  <script>\n"
        + report_js
        + "\n  </script>\n  <script>\n"
        + app_js
        + "\n  </script>",
    )
    if "src=\"core.js\"" in html or "src=\"app.js\"" in html or "src=\"report.js\"" in html:
        raise RuntimeError("single-file build still contains external local script references")
    return html


def main() -> int:
    parser = argparse.ArgumentParser(description="构建或检查离线单文件网页版")
    parser.add_argument("--check", action="store_true", help="只检查已提交单文件是否与源码同步")
    args = parser.parse_args()
    html = build_html()
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != html:
            print(f"OUTDATED: {OUTPUT.name} 需要重新运行 python -X utf8 web/build_single.py")
            return 1
        print(f"WEB_BUNDLE_OK {OUTPUT.name} ({len(html.encode('utf-8')):,} bytes)")
        return 0
    OUTPUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"built {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
