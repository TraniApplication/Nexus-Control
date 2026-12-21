"""Lógica do organizador de arquivos (sem interface, testável).

Regras de segurança: nada é apagado aqui. Movimentações são registradas no banco para permitir desfazer.
"""
import hashlib
import os
import shutil
import time
from collections import defaultdict
from dataclasses import dataclass

CATEGORIES = {
    "Imagens": "jpg jpeg png gif bmp webp tiff tif svg ico heic raw cr2 nef psd",
    "Vídeos": "mp4 mkv avi mov wmv flv webm m4v mpg mpeg 3gp",
    "Documentos": "pdf doc docx xls xlsx ppt pptx txt rtf odt ods odp csv md epub",
    "Músicas": "mp3 wav flac aac ogg wma m4a opus mid",
    "Compactados": "zip rar 7z tar gz bz2 xz iso",
    "Programas": "exe msi bat cmd apk jar",
}
EXT2CAT = {e: c for c, exts in CATEGORIES.items() for e in exts.split()}
IGNORE = {"desktop.ini", "thumbs.db"}


def category_of(name: str) -> str:
    return EXT2CAT.get(os.path.splitext(name)[1].lower().lstrip("."), "Outros")


@dataclass
class Move:
    src: str
    dst: str
    category: str


def _unique(dst: str, taken: set) -> str:
    base, ext = os.path.splitext(dst)
    cand, n = dst, 1
    while os.path.exists(cand) or cand.lower() in taken:
        cand = f"{base} ({n}){ext}"
        n += 1
    return cand


def build_plan(root: str, mode: str = "categoria"):
    """Prévia: lista de movimentos. mode: 'categoria' ou 'extensao'. Só arquivos da pasta escolhida."""
    moves, taken = [], set()
    for name in sorted(os.listdir(root)):
        src = os.path.join(root, name)
        if not os.path.isfile(src) or name.lower() in IGNORE or name.startswith("."):
            continue
        if mode == "extensao":
            ext = os.path.splitext(name)[1].lstrip(".").upper()
            folder = ext if ext else "SEM EXTENSÃO"
        else:
            folder = category_of(name)
        dst = _unique(os.path.join(root, folder, name), taken)
        taken.add(dst.lower())
        moves.append(Move(src, dst, folder))
    return moves


def apply_moves(db, moves):
    batch = int(time.time() * 1000)
    ok, errors = 0, []
    for m in moves:
        try:
            os.makedirs(os.path.dirname(m.dst), exist_ok=True)
            shutil.move(m.src, m.dst)
            db.x("INSERT INTO file_ops(batch,src,dst,ts) VALUES(?,?,?,?)", (batch, m.src, m.dst, time.time()))
            ok += 1
        except Exception as e:  # noqa: BLE001
            errors.append(f"{os.path.basename(m.src)}: {e}")
    return batch, ok, errors


def last_batch(db):
    r = db.q("SELECT batch, COUNT(*) n FROM file_ops WHERE undone=0 GROUP BY batch ORDER BY batch DESC LIMIT 1")
    return (r[0]["batch"], r[0]["n"]) if r else None


def undo_batch(db, batch):
    restored, errors = 0, []
    for r in db.q("SELECT * FROM file_ops WHERE batch=? AND undone=0 ORDER BY id DESC", (batch,)):
        src, dst = r["src"], r["dst"]
        if not os.path.exists(dst):
            errors.append(f"{os.path.basename(dst)}: arquivo não está mais no destino")
        elif os.path.exists(src):
            errors.append(f"{os.path.basename(src)}: já existe um arquivo no local de origem")
        else:
            try:
                os.makedirs(os.path.dirname(src), exist_ok=True)
                shutil.move(dst, src)
                db.x("UPDATE file_ops SET undone=1 WHERE id=?", (r["id"],))
                restored += 1
                try:
                    os.rmdir(os.path.dirname(dst))   # só remove se ficou vazia
                except OSError:
                    pass
            except Exception as e:  # noqa: BLE001
                errors.append(f"{os.path.basename(dst)}: {e}")
    return restored, errors


def find_large(root, min_bytes, limit, cancel, progress):
    found, n = [], 0
    for dp, _, files in os.walk(root):
        for f in files:
            p = os.path.join(dp, f)
            try:
                if not os.path.islink(p):
                    s = os.path.getsize(p)
                    if s >= min_bytes:
                        found.append((s, p))
            except OSError:
                pass
            n += 1
            if n % 500 == 0:
                progress(f"{n} arquivos analisados…")
                if cancel():
                    break
        if cancel():
            break
    found.sort(reverse=True)
    return found[:limit]


def _hash(path, full=True, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        if not full:
            h.update(f.read(65536))
        else:
            while b := f.read(chunk):
                h.update(b)
    return h.hexdigest()


def find_duplicates(root, min_size, cancel, progress):
    by_size, n = defaultdict(list), 0
    for dp, _, files in os.walk(root):
        for f in files:
            p = os.path.join(dp, f)
            try:
                if not os.path.islink(p):
                    s = os.path.getsize(p)
                    if s >= min_size:
                        by_size[s].append(p)
            except OSError:
                pass
            n += 1
            if n % 500 == 0:
                progress(f"{n} arquivos listados…")
                if cancel():
                    return []
    groups, cand = [], [(s, ps) for s, ps in by_size.items() if len(ps) > 1]
    for i, (size, paths) in enumerate(cand):
        if cancel():
            return []
        progress(f"Comparando conteúdo {i + 1}/{len(cand)}…")
        quick = defaultdict(list)
        for p in paths:
            try:
                quick[_hash(p, full=False)].append(p)
            except OSError:
                pass
        for ps in quick.values():
            if len(ps) < 2:
                continue
            full = defaultdict(list)
            for p in ps:
                try:
                    full[_hash(p)].append(p)
                except OSError:
                    pass
            groups += [(size, sorted(g)) for g in full.values() if len(g) > 1]
    groups.sort(key=lambda g: g[0] * (len(g[1]) - 1), reverse=True)
    return groups
