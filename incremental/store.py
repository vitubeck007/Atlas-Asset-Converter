"""Estado privado de uma biblioteca. A única revisão ativa é a confirmada em SQLite."""
import hashlib
import json
import os
import sqlite3
import stat
import time
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def key(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile("w", dir=file.parent, delete=False, encoding="utf8")
    try:
        with temp:
            json.dump(data, temp, ensure_ascii=False, indent=2)
        # No Windows, um leitor pode impedir a troca atômica até fechar o relatório.
        for attempt in range(6):
            try:
                os.replace(temp.name, file)
                return
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep(0.025 * 2**attempt)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def progress(work, state, **info):
    row = dict(time=datetime.now(timezone.utc).isoformat(), state=state, **info)
    save(work/"status.json", row)
    with (work/"events.jsonl").open("a", encoding="utf8") as stream:
        stream.write(encode(row)+"\n")


@contextmanager
def exclusive(work):
    work.mkdir(parents=True, exist_ok=True)
    with (work/"runner.lock").open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Atualização já em execução nesta biblioteca") from exc
        yield


def stamp(info):
    return f"{info.st_size}:{info.st_mtime_ns}:{info.st_ctime_ns}"


def regular(file):
    st = file.lstat()
    if not stat.S_ISREG(st.st_mode) or getattr(st, "st_file_attributes", 0) & 1024:
        raise ValueError(f"Arquivo ausente ou redirecionado: {file}")
    return stamp(st)


def schema(db):
    db.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE IF NOT EXISTS sources(path TEXT PRIMARY KEY, sha TEXT, active INTEGER);
    CREATE TABLE IF NOT EXISTS cache(path TEXT PRIMARY KEY, stamp TEXT, sha TEXT);
    CREATE TABLE IF NOT EXISTS packs(code TEXT PRIMARY KEY COLLATE NOCASE, file TEXT, sha TEXT, stamp TEXT);
    CREATE TABLE IF NOT EXISTS outputs(code TEXT REFERENCES packs, dest TEXT, recipe TEXT, PRIMARY KEY(code,dest));
    CREATE TABLE IF NOT EXISTS deps(path TEXT REFERENCES sources, code TEXT, dest TEXT,
        PRIMARY KEY(path,code,dest), FOREIGN KEY(code,dest) REFERENCES outputs);
    CREATE TABLE IF NOT EXISTS history(revision TEXT PRIMARY KEY, created TEXT, report TEXT);
    CREATE TABLE IF NOT EXISTS pending(path TEXT PRIMARY KEY REFERENCES sources, reason TEXT);
    CREATE TABLE IF NOT EXISTS batches(code TEXT PRIMARY KEY REFERENCES packs, role TEXT, ordinal INTEGER,
        UNIQUE(role,ordinal));
    """)


def attach(db, code, item):
    dest = item["destination"]
    db.execute("INSERT INTO outputs VALUES(?,?,?)", (code,dest,encode(item)))
    db.executemany("INSERT INTO deps VALUES(?,?,?)", [(s,code,dest) for s in set(dependencies(item))])


def dependencies(item):
    if "components" in item:
        return item["components"]
    if "layers" in item:
        return item["layers"]
    return [item["source"]] + ([item["frame"]["source"]] if "frame" in item else [])


@contextmanager
def library(root, work, identity, seed=None):
    root, work = Path(root).resolve(strict=True), Path(work).resolve()
    if not root.is_dir() or root.is_relative_to(work) or work.is_relative_to(root):
        raise ValueError("A origem e a área de trabalho precisam ser pastas separadas")
    with exclusive(work), closing(sqlite3.connect(work/"inventory.sqlite3")) as db:
        schema(db)
        stored = dict(db.execute("SELECT k,value FROM meta"))
        expected = encode([str(root),identity])
        if stored and stored.get("library") != expected:
            raise ValueError("Área vinculada a outra biblioteca ou perfil")
        try:
            if not stored:
                with db:
                    db.execute("INSERT INTO meta VALUES('library',?)", (expected,))
                    initial = seed(db, work) if seed else "empty"
                    db.execute("INSERT INTO meta VALUES('head',?)", (initial,))
                progress(work,"initialized",revision=initial)
            yield db
        except BaseException as exc:
            progress(work,"interrupted",error=repr(exc))
            raise
