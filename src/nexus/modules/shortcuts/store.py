import shlex
import subprocess

from ...core.paths import IS_WIN
from ...core.winutil import open_target

KINDS = ["Programa", "Pasta", "Site"]


def normalize(kind: str, target: str) -> str:
    target = target.strip().strip('"')
    if kind == "Site" and "://" not in target:
        target = "https://" + target
    return target


class ShortcutStore:
    def __init__(self, db):
        self.db = db

    def all(self):
        return self.db.q("SELECT * FROM shortcuts ORDER BY name COLLATE NOCASE")

    def get(self, sid):
        r = self.db.q("SELECT * FROM shortcuts WHERE id=?", (sid,))
        return r[0] if r else None

    def favorites(self):
        return self.db.q("SELECT * FROM shortcuts WHERE favorite=1 ORDER BY launches DESC, name COLLATE NOCASE")

    def add(self, name, kind, target, args="", hotkey="", favorite=False):
        return self.db.x("INSERT INTO shortcuts(name,kind,target,args,hotkey,favorite) VALUES(?,?,?,?,?,?)",
                         (name.strip(), kind, normalize(kind, target), args.strip(), hotkey, int(favorite)))

    def update(self, sid, name, kind, target, args="", hotkey="", favorite=False):
        self.db.x("UPDATE shortcuts SET name=?,kind=?,target=?,args=?,hotkey=?,favorite=? WHERE id=?",
                  (name.strip(), kind, normalize(kind, target), args.strip(), hotkey, int(favorite), sid))

    def delete(self, sid):
        self.db.x("DELETE FROM shortcuts WHERE id=?", (sid,))

    def set_favorite(self, sid, fav):
        self.db.x("UPDATE shortcuts SET favorite=? WHERE id=?", (int(fav), sid))

    def launch(self, sid):
        r = self.get(sid)
        if not r:
            raise RuntimeError("Atalho não encontrado.")
        try:
            if r["kind"] == "Programa" and r["args"]:
                subprocess.Popen([r["target"], *shlex.split(r["args"], posix=not IS_WIN)])
            else:
                open_target(r["target"])
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"Não foi possível abrir “{r['name']}”: {e}") from e
        self.db.x("UPDATE shortcuts SET launches=launches+1 WHERE id=?", (sid,))
        return r["name"]

    def launch_safe(self, sid, toast):
        try:
            toast(f"Abrindo “{self.launch(sid)}”…", "ok")
        except Exception as e:  # noqa: BLE001
            toast(str(e), "erro")
