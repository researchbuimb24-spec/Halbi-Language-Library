"""Command-line interface for ``halbi_translate``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from .api import supported_languages, translate
from .lid import detect_language_detailed
from .scripts import convert_script


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="halbi-translate",
        description="Translate text to/from Halbi (ISO 639-3: hlb), convert scripts, or detect language.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    tr = sub.add_parser("translate", help="Translate text")
    tr.add_argument("text", help="Input text to translate")
    tr.add_argument("-s", "--source", default="auto", help="Source language (default: auto)")
    tr.add_argument("-t", "--target", default="halbi", help="Target language (default: halbi)")
    tr.add_argument(
        "--script",
        default="devanagari",
        choices=("devanagari", "odia", "latin"),
        help="Output script (default: devanagari)",
    )
    tr.add_argument(
        "--dialect",
        default="bastar",
        choices=("bastar", "kanker", "koraput"),
        help="Halbi dialect (default: bastar)",
    )
    tr.add_argument("--json", action="store_true", help="Emit full JSON result")

    det = sub.add_parser("detect", help="Detect language of input text")
    det.add_argument("text", help="Input text")

    conv = sub.add_parser("script", help="Convert text between Devanagari, Odia, and Latin")
    conv.add_argument("text", help="Input text")
    conv.add_argument("--to", required=True, choices=("devanagari", "odia", "latin"))
    conv.add_argument("--from", dest="src_script", default=None, choices=("devanagari", "odia", "latin"))

    sub.add_parser("languages", help="List supported languages")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``halbi-translate`` CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "translate":
        res = translate(
            args.text,
            source=args.source,
            target=args.target,
            script=args.script,
            dialect=args.dialect,
        )
        if args.json:
            print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(res.text)
            print(
                f"[src={res.source_lang} tgt={res.target_lang} script={res.script} "
                f"dialect={res.dialect} conf={res.confidence:.2f}]",
                file=sys.stderr,
            )
            if res.warnings:
                print(f"[warnings: {', '.join(res.warnings)}]", file=sys.stderr)
        return 0

    if args.command == "detect":
        det = detect_language_detailed(args.text)
        print(
            json.dumps(
                {
                    "language": det.language,
                    "confidence": det.confidence,
                    "script": det.script,
                    "ambiguous": det.ambiguous,
                    "candidates": det.candidates,
                    "warnings": det.warnings,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "script":
        print(convert_script(args.text, target_script=args.to, source_script=args.src_script))
        return 0

    if args.command == "languages":
        for info in supported_languages():
            print(f"{info.code:4s} ({info.iso639_3})  {info.name:15s}  {info.default_script:11s}  {info.support_tier}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
