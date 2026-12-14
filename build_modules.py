import argparse
import json
from pathlib import Path
from typing import Any


def _resolve_inside(path: str, root: Path, description: str) -> Path:
    candidate = (root / path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"{description} muss innerhalb von {root} liegen: {path}") from error
    return candidate


def build_modules(config_path: Path, project_root: Path) -> list[Path]:
    try:
        config: Any = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ValueError(f"Ungültiges JSON in {config_path}: {error}") from error

    if not isinstance(config, dict) or not isinstance(config.get("builds"), list):
        raise ValueError('Die Konfiguration muss ein Objekt mit einer Liste "builds" enthalten.')
    if not config["builds"]:
        raise ValueError('Die Liste "builds" in der Konfiguration darf nicht leer sein.')

    modules_root = (project_root / "modules").resolve()
    build_root = (project_root / "build").resolve()
    prepared: list[tuple[Path, str]] = []
    seen_outputs: set[Path] = set()

    for index, item in enumerate(config["builds"], start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Eintrag {index} in 'builds' muss ein Objekt sein.")

        output = item.get("output")
        files = item.get("files")
        if not isinstance(output, str) or not output.strip():
            raise ValueError(f"Eintrag {index}: 'output' muss ein Dateipfad sein.")
        if not isinstance(files, list) or not files:
            raise ValueError(f"Eintrag {index}: 'files' muss eine nicht-leere Liste sein.")

        output_path = _resolve_inside(output, build_root, "Der Ausgabepfad")
        if output_path in seen_outputs:
            raise ValueError(f"Der Ausgabepfad wird mehrfach verwendet: {output}")
        seen_outputs.add(output_path)

        contents = []
        for source in files:
            if not isinstance(source, str) or not source.strip():
                raise ValueError(f"Eintrag {index}: jeder Dateipfad in 'files' muss Text sein.")
            source_path = _resolve_inside(source, modules_root, "Der Quellpfad")
            if not source_path.is_file():
                raise ValueError(f"Quelldatei nicht gefunden: {source_path}")
            contents.append(source_path.read_text(encoding="utf-8"))

        combined = "\n\n".join(content.rstrip("\r\n") for content in contents) + "\n"
        prepared.append((output_path, combined))

    for output_path, content in prepared:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8", newline="\n")

    return [output_path for output_path, _ in prepared]


def main() -> int:
    project_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Fügt Markdown-Dateien aus modules zusammen.")
    parser.add_argument(
        "--config",
        type=Path,
        default=project_root / "build_config.json",
        help="Pfad zur JSON-Konfiguration (Standard: build_config.json im Projektordner)",
    )
    args = parser.parse_args()

    try:
        outputs = build_modules(args.config, project_root)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Fehler: {error}\n")

    for output in outputs:
        print(f"Erstellt: {output.relative_to(project_root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
