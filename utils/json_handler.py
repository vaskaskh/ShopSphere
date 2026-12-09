from __future__ import annotations

import json
import logging
import os
import tempfile
from datetime import date, datetime
from decimal import Decimal

from utils.exceptions import JsonFileError

logger = logging.getLogger(__name__)


class ShopJSONEncoder(json.JSONEncoder):

    def default(self, o):
        if isinstance(o, Decimal):
            return str(o)
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        if isinstance(o, set):
            return sorted(o)
        return super().default(o)


def write_json(path: str, data) -> str:
    directory = os.path.dirname(os.path.abspath(path))
    tmp_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=directory)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, cls=ShopJSONEncoder)
        os.replace(tmp_path, path)
        tmp_path = None
        return path
    except (OSError, TypeError, ValueError) as exc:
        logger.error("JSON write failed for %s: %s", path, exc)
        raise JsonFileError(f"ფაილის ჩაწერა ვერ მოხერხდა: {os.path.basename(path)}") from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def read_json(path: str):
    handle = None
    try:
        handle = open(path, "r", encoding="utf-8")
        return json.load(handle)
    except FileNotFoundError as exc:
        raise JsonFileError(f"ფაილი ვერ მოიძებნა: {os.path.basename(path)}") from exc
    except json.JSONDecodeError as exc:
        raise JsonFileError(f"ფაილი არ არის სწორი JSON (ხაზი {exc.lineno}).") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise JsonFileError("ფაილის წაკითხვა ვერ მოხერხდა.") from exc
    finally:
        if handle is not None:
            handle.close()


def loads_json(raw: bytes | str):
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8-sig")
        return json.loads(raw)
    except UnicodeDecodeError as exc:
        raise JsonFileError("ფაილი უნდა იყოს UTF-8 კოდირებით.") from exc
    except json.JSONDecodeError as exc:
        raise JsonFileError(f"ფაილი არ არის სწორი JSON (ხაზი {exc.lineno}).") from exc

