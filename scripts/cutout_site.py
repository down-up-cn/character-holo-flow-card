"""Consent-gated handoff to cutoutly (manual refinement path).

This script never uploads by itself. Browser automation for a third-party site is
fragile and may violate its terms; the safe default is to let the uploader use the
site and return the PNG. Use it when OpenCV edges are not good enough.
"""
from __future__ import annotations

import argparse
import webbrowser
from pathlib import Path

from cutout_opencv import alpha_report
from PIL import Image


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--consent", action="store_true", help="uploader explicitly allows a third-party service")
    ap.add_argument("--open", action="store_true", help="open cutoutly in the default browser")
    args = ap.parse_args()
    if not args.consent:
        raise SystemExit("Refusing to send the image to a third party without --consent.")
    print("Open https://cutoutly.com/app, upload:", Path(args.input).resolve())
    print("Download the transparent PNG to:", Path(args.out).resolve())
    print("If the site requires login/captcha, do not automate it; ask the uploader to finish and return the PNG.")
    if args.open:
        try:
            webbrowser.open("https://cutoutly.com/app")
        except Exception as exc:
            print("browser open failed:", exc)
    if Path(args.out).exists():
        report = alpha_report(Image.open(args.out))
        print("existing output alpha report:", report)


if __name__ == "__main__":
    main()
