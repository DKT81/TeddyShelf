"""Queued M4B export from verified web chapters; originals remain untouched."""

from pathlib import Path
import json
import os
import uuid

from . import media
from .storage import Settings, atomic_json
from .web_tools import sha256
from .web_downloads import saved_result


def escape_metadata(value):
    value = str(value).replace("\r", " ").replace("\n", " ")
    for character in ("\\", "=", ";", "#"):
        value = value.replace(character, "\\" + character)
    return value


def execute(payload, work, log):
    settings = Settings(**payload["settings"])
    target = Path(payload["m4b"]).resolve()
    options = payload["chapters"]
    # Validate every source against its download receipt, even on retry.
    results = [saved_result(option) for option in options]
    if not results or any(result is None for result in results):
        raise ValueError("Zuerst alle ausgewählten Kapitel vollständig herunterladen.")
    fingerprint = {
        "sources": [r["sha256"] for r in results],
        "title": payload["book"]["title"],
        "chapters": [o["entry"]["title"] for o in options],
    }
    receipt = target.with_suffix(".m4b.teddyshelf-export.json")
    if target.exists():
        previous = json.loads(receipt.read_text("utf-8")) if receipt.is_file() else {}
        if previous.get("request") == fingerprint and previous.get("sha256") == sha256(
            target
        ):
            return {"status": "Lokal gespeichert", "message": str(target)}
        raise ValueError("Zieldatei existiert bereits; keine Datei überschrieben")
    target.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    inputs = work / "chapters.txt"
    metadata = work / "chapters.ffmetadata"
    inputs.write_text(
        "".join(
            "file '"
            + str(Path(r["path"]).resolve()).replace("\\", "/").replace("'", "'\\''")
            + "'\n"
            for r in results
        ),
        encoding="utf-8",
    )
    content = ";FFMETADATA1\ntitle=" + escape_metadata(payload["book"]["title"]) + "\n"
    elapsed = 0
    for option, result in zip(options, results):
        duration = media.probe(result["path"], settings.ffprobe)["duration"]
        end = elapsed + round(duration * 1000)
        content += (
            f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={elapsed}\nEND={end}\ntitle="
            + escape_metadata(option["entry"]["title"])
            + "\n"
        )
        elapsed = end
    metadata.write_text(content, encoding="utf-8")
    temporary = target.with_name("." + target.stem + "-" + uuid.uuid4().hex + ".m4b")
    try:
        log("Konvertieren", payload["book"]["title"])
        media.run(
            [
                media.binary("ffmpeg", settings.ffmpeg),
                "-v",
                "error",
                "-xerror",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                inputs,
                "-f",
                "ffmetadata",
                "-i",
                metadata,
                "-map",
                "0:a:0",
                "-map_metadata",
                "1",
                "-map_chapters",
                "1",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                "-n",
                temporary,
            ],
            settings.timeout,
        )
        media.decoded_duration(temporary, settings.ffmpeg, timeout=settings.timeout)
        decoded = json.loads(
            media.run(
                [
                    media.binary("ffprobe", settings.ffprobe),
                    "-v",
                    "error",
                    "-show_chapters",
                    "-of",
                    "json",
                    temporary,
                ]
            )
        )
        if [c.get("tags", {}).get("title") for c in decoded["chapters"]] != [
            o["entry"]["title"] for o in options
        ]:
            raise ValueError("M4B-Kapitelprüfung fehlgeschlagen")
        atomic_json(receipt, {"request": fingerprint, "sha256": sha256(temporary)})
        if os.name == "nt":
            os.rename(temporary, target)
        else:
            os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return {"status": "Lokal gespeichert", "message": str(target)}
