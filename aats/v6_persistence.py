"""Local SQLite ledger checkpoints, single worker only."""
import sqlite3, os, tempfile, json, math
from contextlib import closing
from pathlib import Path

def checkpoint(source, target):
    target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=target.parent,suffix='.sqlite'); os.close(fd)
    try:
        with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Invalid checkpoint')
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def restore(source,target):
    if not Path(source).is_file(): return False
    if Path(target).exists(): raise ValueError('Refusing to overwrite active ledger')
    checkpoint(source,target); return True

def json_safe(value):
    if isinstance(value, float) and not math.isfinite(value): return None
    if isinstance(value, dict): return {k: json_safe(v) for k,v in value.items()}
    if isinstance(value, (list, tuple)): return [json_safe(v) for v in value]
    return value

def record_cycle(db, result):
    with sqlite3.connect(db) as c:
        c.execute('CREATE TABLE IF NOT EXISTS cycle_log(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, result TEXT NOT NULL)')
        c.execute('INSERT INTO cycle_log(result) VALUES (?)',(json.dumps(json_safe(result),allow_nan=False),))

def cycle_count(db):
    with sqlite3.connect(db) as c:
        c.execute('CREATE TABLE IF NOT EXISTS cycle_log(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, result TEXT NOT NULL)')
        return c.execute('SELECT COUNT(*) FROM cycle_log').fetchone()[0]
