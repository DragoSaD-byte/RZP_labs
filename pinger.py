import json
import logging
import os
import signal
import sys
import threading

import psycopg


def setup_logging(log_file):
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("pinger")
    log.setLevel(logging.INFO)

    out = logging.StreamHandler(sys.stdout)
    out.addFilter(lambda r: r.levelno < logging.ERROR)
    err = logging.StreamHandler(sys.stderr)
    err.setLevel(logging.ERROR)
    handlers = [out, err]

    if log_file:
        os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    for h in handlers:
        h.setFormatter(fmt)
        log.addHandler(h)
    return log


def check(cfg, user, password, prefix, log):
    try:
        with psycopg.connect(**cfg, user=user, password=password) as conn:
            row = conn.execute("SELECT VERSION();").fetchone()
        version = row[0] if row else None
    except Exception as e: 
        log.error("Подключение/запрос не удались: %s", e)
        return

    if isinstance(version, str) and version.startswith(prefix):
        log.info("OK: %s", version)
    else:
        log.warning("Нетипичный ответ на запрос версии: %r", version)


def main():
    try:
        user = os.environ["DB_USER"]
        password = os.environ["DB_PASSWORD"]
        interval = int(os.environ.get("POLL_INTERVAL_SECONDS", "300"))
    except (KeyError, ValueError) as e:
        sys.exit(f"Ошибка переменной окружения: {e!r}")
    if interval < 1:
        sys.exit("POLL_INTERVAL_SECONDS должен быть >= 1")

    prefix = os.environ.get("EXPECTED_VERSION_PREFIX", "PostgreSQL 18")
    log = setup_logging(os.environ.get("LOG_FILE"))

    with open(os.path.join(os.path.dirname(__file__), "config.json")) as f:
        cfg = json.load(f)

    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    log.info("Старт, интервал %d с", interval)
    while not stop.is_set():
        check(cfg, user, password, prefix, log)
        stop.wait(interval)
    log.info("Остановка")


if __name__ == "__main__":
    main()