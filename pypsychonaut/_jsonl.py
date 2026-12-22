"""Resume of a JSONL output file."""
from __future__ import annotations

import json
import os


def mend_last_line(path) -> None:
    """Repair a last line that a stopped crawl left without its line break.

    A complete row gets the line break. A cut row is dropped, so the crawl
    fetches it again, and the next row is not glued to it.
    """
    if not os.path.exists(path):
        return
    with open(path, "rb+") as fh:
        start, last = 0, b""
        for line in fh:
            start += len(last)
            last = line
        if not last or last.endswith(b"\n"):
            return
        try:
            json.loads(last)
        except ValueError:
            fh.truncate(start)
        else:
            fh.seek(0, os.SEEK_END)
            fh.write(b"\n")
