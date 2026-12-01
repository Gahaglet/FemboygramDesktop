#!/usr/bin/env python3
"""Build the six language packs served from langs/<id>/Shared.json.

The source is the AyuGram Languages repository:

    https://github.com/AyuGram/Languages (values/langs/<id>/Shared.json)

Clone it next to this repository and run:

    python scripts/prepare_langs.py --source ../Languages/values/langs

The output is committed: jsDelivr serves it as

    https://cdn.jsdelivr.net/gh/Gahaglet/FemboygramDesktop@main/langs/<id>/Shared.json

Keys that are not present in a pack fall back to the built-in English strings
from Telegram/Resources/langs/lang.strings, so partial translations are safe.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "langs"

LANGS = ["be", "en", "es", "pt", "ru", "uk"]

REPLACEMENTS = [
    ("AyuGram Desktop", "Femboygram Desktop"),
    ("AyuGram", "Femboygram"),
    ("exteraGram", "Femboygram"),
    ("ExteraGram", "Femboygram"),
    ("exteraless", "Femboygram"),
    ("NagramX", "Femboygram"),
    ("Nagram", "Femboygram"),
    ("Swiftgram", "Femboygram"),
    ("AyuTyan", "Femboygram"),
    ("Radolyn Labs", "Femboygram"),
    ("Radolyn", "Femboygram"),
    ("@ayugram", "@femboygram149"),
    ("ayugramreleases", "femboygram149"),
    ("ayugram.one", "github.com/Gahaglet/FemboygramDesktop"),
]

STANDALONE_EXTERA = re.compile(r"\bextera\b", re.IGNORECASE)

FORBIDDEN = (
    "AyuGram",
    "AyuTyan",
    "exteraGram",
    "ExteraGram",
    "exteraless",
    "Nagram",
    "Swiftgram",
    "Radolyn",
    "ayugram.one",
    "@ayugram",
    "ayugramreleases",
)

# The English pack is authoritative for strings whose wording we changed.
EN_OVERRIDES = {
    "SettingsWatermark": (
        "Femboygram is a community build maintained by the Femboygram team."
    ),
    "SettingsDescription_PC": (
        "Femboygram is a Telegram Desktop fork focused on customization "
        "and privacy features."
    ),
    "FirstLaunchAlert": (
        "Femboygram is **free** software. Download it only from the official "
        "**GitHub** or **@femboygram149** channel. You assume **full "
        "responsibility** for using this application with your account."
    ),
    "ExteraChatsAlert": (
        "For help with Femboygram, ask in the official **@femboygram149** "
        "channel."
    ),
    "PluginsNotAvailable_PC": (
        "Plugins are not supported by the desktop version of Femboygram yet."
    ),
    "IntroAbout": (
        "Welcome to Femboygram.\nMake Telegram your own."
    ),
    "IconExtera": "Femboygram",
    "IconAyuTyan": "Femboygram",
}

# These strings explain who develops the app, so a literal brand replacement
# would produce nonsense. Other languages fall back to the English override.
DROP_FOR_TRANSLATIONS = {
    "SettingsWatermark",
    "SettingsDescription_PC",
    "PluginsNotAvailable_PC",
    "ExteraChatsAlert",
}


def brand(text: str) -> str:
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    return STANDALONE_EXTERA.sub("Femboygram", text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    args = parser.parse_args()

    source = args.source.resolve()
    if not source.is_dir():
        print(f"language source not found: {source}", file=sys.stderr)
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        path = source / lang / "Shared.json"
        if not path.is_file():
            print(f"missing language pack: {path}", file=sys.stderr)
            return 1
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            print(f"{path}: expected a JSON object", file=sys.stderr)
            return 1

        result: dict[str, str] = {}
        for key, value in data.items():
            if not isinstance(value, str):
                continue
            if lang != "en" and key in DROP_FOR_TRANSLATIONS:
                continue
            if lang == "en" and key in EN_OVERRIDES:
                result[key] = EN_OVERRIDES[key]
            else:
                result[key] = brand(value)

        for key, value in result.items():
            for token in FORBIDDEN:
                if token in value:
                    print(
                        f"{lang}/{key}: inherited brand '{token}' survived: "
                        f"{value[:100]!r}",
                        file=sys.stderr,
                    )
                    return 1

        target = OUT / lang
        target.mkdir(parents=True, exist_ok=True)
        target.joinpath("Shared.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"{lang}: {len(result)} keys")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
