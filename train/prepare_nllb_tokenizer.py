"""Register the new Halbi language token (``hlb_Deva``) on an NLLB-200 tokenizer."""

from __future__ import annotations

import argparse
from pathlib import Path

from halbi_translate.config import DEFAULT_HALBI_TOKEN, DEFAULT_PIVOT_MODEL


def prepare_tokenizer(
    model_name: str = DEFAULT_PIVOT_MODEL,
    halbi_token: str = DEFAULT_HALBI_TOKEN,
    output_dir: str | Path = "artifacts/tokenizer_hlb",
) -> Path:
    """Add ``hlb_Deva`` to NLLB tokenizer and save to ``output_dir``."""
    try:
        from transformers import AutoTokenizer
    except ImportError as exc:
        raise ImportError("Install `halbi-translate[ml]` to run tokenizer preparation.") from exc

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if halbi_token not in tokenizer.get_vocab():
        tokenizer.add_special_tokens({"additional_special_tokens": [halbi_token]})
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    tokenizer.save_pretrained(str(out))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare NLLB-200 tokenizer with hlb_Deva token.")
    parser.add_argument("--model", default=DEFAULT_PIVOT_MODEL)
    parser.add_argument("--token", default=DEFAULT_HALBI_TOKEN)
    parser.add_argument("--output", default="artifacts/tokenizer_hlb")
    args = parser.parse_args()
    out = prepare_tokenizer(args.model, args.token, args.output)
    print(f"Saved updated tokenizer to {out}")


if __name__ == "__main__":
    main()
