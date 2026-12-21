"""Testes da lógica sem interface. Execute: python -m pytest tests  (ou python tests/test_logic.py)"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ["NEXUS_DATA_DIR"] = tempfile.mkdtemp()

from nexus.core.db import Database  # noqa: E402
from nexus.modules.file_manager import engine  # noqa: E402
from nexus.modules.hardware.sensors import parse_lhm, parse_nvidia  # noqa: E402
from nexus.modules.shortcuts.hotkeys import parse  # noqa: E402
from nexus.modules.shortcuts.store import ShortcutStore, normalize  # noqa: E402
from nexus.modules.startup.manager import extract_exe  # noqa: E402


def test_extract_exe():
    assert extract_exe('"C:\\Program Files\\A\\a.exe" -x') == "C:\\Program Files\\A\\a.exe"
    assert extract_exe("C:\\Program Files\\A\\a.exe -silent") == "C:\\Program Files\\A\\a.exe"
    assert extract_exe("notepad.exe") == "notepad.exe"


def test_hotkey_parse():
    assert parse("Ctrl+Alt+N") == (0x3, ord("N"))
    assert parse("Ctrl+F5") == (0x2, 0x74)
    for bad in ("N", "Shift+N", "Ctrl+", "Ctrl+Ç"):
        try:
            parse(bad)
            raise AssertionError(bad)
        except ValueError:
            pass


def test_sensor_parsers():
    g = parse_nvidia("NVIDIA GeForce RTX 3060, 12, 1024, 12288, 45\n")
    assert g[0]["util"] == 12 and g[0]["temp"] == 45 and g[0]["mem_total"] == 12288 * 1024 ** 2
    assert parse_nvidia("X, [N/A], [N/A], [N/A], [N/A]")[0]["temp"] is None
    cpu, gpu, disks = parse_lhm([{"Identifier": "/intelcpu/0/temperature/0", "Name": "CPU Package", "Value": 51.0},
                                 {"Identifier": "/gpu-nvidia/0/temperature/0", "Name": "GPU Core", "Value": 40},
                                 {"Identifier": "/nvme/0/temperature/0", "Name": "Temperature", "Value": 33}])
    assert (cpu, gpu, len(disks)) == (51.0, 40, 1)
    assert parse_lhm([]) == (None, None, [])


def test_shortcuts():
    s = ShortcutStore(Database(":memory:"))
    sid = s.add("Google", "Site", "google.com", favorite=True)
    assert s.get(sid)["target"] == "https://google.com"
    assert normalize("Pasta", ' "C:\\x" ') == "C:\\x"
    assert len(s.favorites()) == 1
    s.delete(sid)
    assert s.all() == []


def test_organizer_duplicates_undo():
    db = Database(":memory:")
    with tempfile.TemporaryDirectory() as d:
        for n, c in (("a.jpg", b"1"), ("b.pdf", b"2"), ("c.mp3", b"3"), ("d.zip", b"4"), ("e.xyz", b"5"), ("f.JPG", b"1")):
            Path(d, n).write_bytes(c)
        plan = engine.build_plan(d)
        cats = {os.path.basename(m.src): m.category for m in plan}
        assert cats["a.jpg"] == "Imagens" and cats["f.JPG"] == "Imagens" and cats["e.xyz"] == "Outros"
        assert all(os.path.exists(m.src) for m in plan), "prévia não deve mover nada"
        _, ok, errs = engine.apply_moves(db, plan)
        assert ok == 6 and not errs and not Path(d, "a.jpg").exists() and Path(d, "Imagens", "a.jpg").exists()
        dups = engine.find_duplicates(d, 1, lambda: False, lambda m: None)
        assert len(dups) == 1 and len(dups[0][1]) == 2
        big = engine.find_large(d, 1, 10, lambda: False, lambda m: None)
        assert len(big) == 6
        batch, n = engine.last_batch(db)
        restored, errs = engine.undo_batch(db, batch)
        assert restored == 6 and not errs and Path(d, "a.jpg").exists() and not Path(d, "Imagens").exists()
        assert engine.last_batch(db) is None


def test_name_collision():
    db = Database(":memory:")
    with tempfile.TemporaryDirectory() as d:
        Path(d, "Documentos").mkdir()
        Path(d, "Documentos", "x.pdf").write_bytes(b"old")
        Path(d, "x.pdf").write_bytes(b"new")
        engine.apply_moves(db, engine.build_plan(d))
        assert Path(d, "Documentos", "x.pdf").read_bytes() == b"old"
        assert Path(d, "Documentos", "x (1).pdf").read_bytes() == b"new"


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("OK", k)
