"""Offline end-to-end checks for grouped chapters and real M4B navigation."""

from dataclasses import asdict
from pathlib import Path
import json

from PySide6.QtCore import Qt
import pytest

from teddystudio import library, media, web_downloads as web
from teddystudio.storage import Settings, Store, atomic_json
from teddystudio.web_tools import sha256
from teddystudio.web_audiobook import execute


@pytest.fixture
def chapters(sample, tmp_path):
    settings = Settings()
    entries = [
        {
            "index": n,
            "id": str(n),
            "url": f"https://example.org/{n}",
            "title": f"Chapter {n}",
            "duration": 4.2,
            "error": "",
        }
        for n in (3, 1)
    ]
    snapshot = {"id": "b" * 32, "title": "Demo", "entries": entries}
    payloads = web.make_payloads(
        snapshot,
        entries,
        tmp_path / "downloads",
        "audio",
        {},
        settings,
        audiobook={"title": "Demo book", "series": "Demo series", "episode": 2},
    )
    for payload in payloads:
        options = payload["web"]
        target = web.output_path(options)
        target.parent.mkdir(parents=True, exist_ok=True)
        media.run([media.binary("ffmpeg"), "-v", "error", "-i", sample, target])
        web.write_audio_tags(target, options)
        atomic_json(
            Path(str(target) + ".teddyshelf-web.json"),
            {
                "mode": "audio",
                "url": options["entry"]["url"],
                "title": options["entry"]["title"],
                "index": options["entry"]["index"],
                "position": options["position"],
                "batch": options["batch"],
                "audiobook": options["audiobook"],
                "sha256": sha256(target),
                "duration": 4.2,
            },
        )
    return settings, snapshot, payloads


def test_grouped_scan_and_incomplete_download(chapters, tmp_path):
    settings, snapshot, payloads = chapters
    paths = [web.output_path(p["web"]) for p in payloads]
    assert paths[0].parent == paths[1].parent
    assert paths[0].name.startswith("001-")
    books = library.scan(paths[0].parent, settings, tmp_path / "cache")
    assert len(books) == 1
    book = books[0]
    assert (book.title, book.series, book.episode) == ("Demo book", "Demo series", 2)
    assert [t.title for t in book.tracks] == ["Chapter 3", "Chapter 1"]
    assert not book.order_pending and not any(t.error for t in book.tracks)
    paths[1].unlink()
    incomplete = library.scan(paths[0].parent, settings, tmp_path / "cache")[0]
    assert incomplete.status == "Prüfen" and incomplete.tracks[0].error


def test_m4b_has_named_chapters_and_verifiable_retry(chapters, tmp_path):
    settings, snapshot, payloads = chapters
    target = tmp_path / "book.m4b"
    work = tmp_path / "work"
    work.mkdir()
    payload = {
        "settings": asdict(settings),
        "book": {"title": "Demo book"},
        "m4b": str(target),
        "chapters": [p["web"] for p in payloads],
    }
    result = execute(payload, work, lambda *args: None)
    info = json.loads(
        media.run(
            [
                media.binary("ffprobe"),
                "-v",
                "error",
                "-show_chapters",
                "-of",
                "json",
                target,
            ]
        )
    )
    assert [c["tags"]["title"] for c in info["chapters"]] == ["Chapter 3", "Chapter 1"]
    assert execute(payload, work, lambda *args: None) == result
    target.write_bytes(b"changed")
    with pytest.raises(ValueError):
        execute(payload, work, lambda *args: None)


def test_grouped_sources_create_valid_taf_chapters(chapters, tmp_path):
    from teddystudio import taf

    settings, snapshot, payloads = chapters
    paths = [web.output_path(p["web"]) for p in payloads]
    book = library.scan(paths[0].parent, settings, tmp_path / "cache")[0]
    pcm = tmp_path / "test.pcm"
    try:
        media.concat_pcm([t.path for t in book.tracks], pcm)
        target = tmp_path / "book.taf"
        taf.create(pcm, target, [0, book.tracks[0].duration])
        taf.validate(target, expected=book.duration, chapters=2)
    finally:
        pcm.unlink(missing_ok=True)


def test_queue_groups_select_chapter_jobs(app, chapters, tmp_path):
    from teddystudio.ui_jobs import JobsPage
    from teddystudio.queue import Worker

    settings, snapshot, payloads = chapters
    store = Store(tmp_path / "queue.sqlite")
    for payload in payloads:
        store.add_job(web.JOB_KIND, payload)
    page = JobsPage(store, Worker(store, settings=settings))
    assert page.web_groups.topLevelItemCount() == 1
    root = page.web_groups.topLevelItem(0)
    assert root.childCount() == 2
    root.setSelected(True)
    assert len(page.table.selectionModel().selectedRows()) == 2
    page.web_groups.clearSelection()
    root.child(0).setSelected(True)
    assert len(page.table.selectionModel().selectedRows()) == 1
    page.close()


def test_grouped_gui_handoff_reorder_and_subset(app, chapters, tmp_path, monkeypatch):
    from teddystudio.ui_web import WebPage

    settings, snapshot, payloads = chapters
    store = Store(tmp_path / "library.sqlite")

    class Worker:
        def start(self):
            pass

        def pause_all(self):
            pass

        def cancel(self, ids):
            pass

    received = []
    page = WebPage(
        store, settings, Worker(), lambda: None, lambda *a: None, received.extend
    )
    for payload in payloads:
        identifier = store.add_job(web.JOB_KIND, payload)
        store.update_job(identifier, "Lokal gespeichert", 1)
    # Mixed legacy batches must ignore video during audio handoff, rather than
    # opening a modal "missing chapter" dialog in the packaged acceptance test.
    video = json.loads(json.dumps(payloads[0]))
    video["web"]["mode"] = "video"
    video["web"]["entry"]["index"] = 2
    video["web"]["position"] = 3
    identifier = store.add_job(web.JOB_KIND, video)
    store.update_job(identifier, "Lokal gespeichert", 1)
    page.reload_batches(snapshot["id"])
    page.mode.setCurrentIndex(0)
    monkeypatch.setattr(page, "task", lambda work, done: done(work(lambda _: None)))
    page.table.setCurrentCell(1, 1)
    page.move_chapter(-1)
    page.handoff(True)
    assert len(received) == 1
    assert [t.title for t in received[0].tracks] == ["Chapter 1", "Chapter 3"]
    received.clear()
    page.table.item(1, 1).setCheckState(Qt.CheckState.Unchecked)
    page.handoff(True)
    assert len(received[0].tracks) == 1 and not received[0].tracks[0].error
    assert all(web.output_path(p["web"]).is_file() for p in payloads)
    page.timer.stop()
    page.close()
