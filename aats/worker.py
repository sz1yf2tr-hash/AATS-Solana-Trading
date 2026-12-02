"""Independent paper-only worker; run one instance on a persistent host."""
import argparse
import json
import logging
import os
import signal
import threading
from pathlib import Path
from datetime import datetime, timezone
from .paper_trading import PaperEngine
from .integration import run_live_cycle


def run_worker(cycle, stop, status_path, interval=60, once=False):
    if not 10 <= interval <= 3600:
        raise ValueError('Interval must be 10–3600 seconds')
    path = Path(status_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    while not stop.is_set():
        try:
            report = cycle()
            failures = 0
            status = {'state': 'OK', 'report': report}
        except Exception as exc:
            failures += 1
            status = {'state': 'ERROR', 'error_type': type(exc).__name__}
            logging.warning('Cycle failed: %s', type(exc).__name__)
        status.update(time=datetime.now(timezone.utc).isoformat(), failures=failures)
        tmp = path.with_suffix(path.suffix + '.tmp')
        tmp.write_text(json.dumps(status, allow_nan=False), encoding='utf-8')
        tmp.replace(path)
        if once:
            return failures == 0
        stop.wait(min(3600, interval * 2 ** min(failures, 5)))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--interval', type=int, default=60)
    args = parser.parse_args()
    rpc = os.environ.get('HELIUS_RPC_URL', '')
    if not rpc:
        parser.error('HELIUS_RPC_URL must be configured')
    db = Path(os.environ.get('AATS_DB_PATH', 'paper.sqlite3')).resolve()
    db.parent.mkdir(parents=True, exist_ok=True)
    # OS releases lock even if worker crashes. Linux hosting only.
    import fcntl
    with open(str(db)+'.worker.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = PaperEngine(str(db))
        stop = threading.Event()
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *_: stop.set())
        return 0 if run_worker(lambda: run_live_cycle(ledger, rpc), stop, str(db)+'.status.json', args.interval, args.once) else 1

if __name__ == '__main__':
    raise SystemExit(main())
