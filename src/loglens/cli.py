import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from loglens.generator import generate_lines
from loglens.report import analyze_file, analyze_lines, format_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="loglens", description="Analyse des logs web.")
    commands = parser.add_subparsers(dest="command", required=True)

    generate = commands.add_parser("generate", help="génère un fichier de logs synthétique")
    generate.add_argument("path", type=Path)
    generate.add_argument("--lines", type=int, default=50_000)
    generate.add_argument("--seed", type=int, default=42)

    analyze = commands.add_parser("analyze", help="analyse un fichier de logs")
    analyze.add_argument("path", help="fichier à lire, ou - pour l'entrée standard")
    analyze.add_argument("--threshold", type=float, default=0.75, help="seuil de regroupement")
    analyze.add_argument("--json", action="store_true", help="affiche le rapport en JSON")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        args.path.parent.mkdir(parents=True, exist_ok=True)
        with args.path.open("w", encoding="utf-8", newline="\n") as file:
            file.writelines(f"{line}\n" for line in generate_lines(args.lines, args.seed))
        print(f"{args.lines} lignes écrites dans {args.path}")
        return 0

    try:
        if args.path == "-":
            lines = (line.rstrip("\r\n") for line in sys.stdin)
            report = analyze_lines(lines, args.threshold)
        else:
            report = analyze_file(args.path, args.threshold)
    except OSError as error:
        print(f"loglens: {args.path}: {error.strerror or error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    else:
        print(format_report(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
