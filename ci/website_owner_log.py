"""Private, local POSIX journal. Keep the trust directory outside the data volume."""
import fcntl
import hmac
import os
import secrets
import stat
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from website_library import encode, parse, require

ZERO = "0" * 64


def _private(path, directory=False):
    mode = path.lstat()
    require((stat.S_ISDIR(mode.st_mode) if directory else
             stat.S_ISREG(mode.st_mode) and mode.st_nlink == 1)
            and mode.st_uid == os.getuid() and not mode.st_mode & 0o077,
            "private owner-only storage required")


def _sync(directory):
    fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _create(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_EXCL | os.O_CREAT, 0o600), "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    _sync(path.parent)


class Journal:
    """A missing file or crash between fsyncs blocks further decisions, never resets."""
    def __init__(self, data, trust):
        data, trust = Path(data).absolute(), Path(trust).absolute()
        for path in (data, trust):
            _private(path, True)
            require(path.resolve() == path, "unsafe storage path")
        require(data != trust and data not in trust.parents and trust not in data.parents,
                "separate trust directory required")
        self.log = data / "owner.jsonl"
        self.key = trust / "journal.key"
        self.anchor = trust / "journal.head"

    def initialize(self, enrollment):
        require(not any(p.exists() for p in (self.key, self.anchor, self.log)),
                "existing or partial enrollment")
        _create(self.key, secrets.token_bytes(32))
        _create(self.log, b"")
        _create(self.anchor, ZERO.encode())
        self._commit(lambda rows: dict(event="enrollment", **enrollment), initial=True)

    @staticmethod
    def _tag(key, record):
        return hmac.digest(key, encode(record).encode(), "sha256").hex()

    @contextmanager
    def _locked(self, initial=False):
        for path in (self.key, self.anchor, self.log):
            _private(path)
        with self.log.open("r+b") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            key = self.key.read_bytes()
            require(len(key) == 32, "invalid audit key")
            rows, head = [], ZERO
            for line in stream:
                row = parse(line.decode())
                tag = row.pop("tag")
                require(row["seq"] == len(rows) + 1 and row["prev"] == head
                        and hmac.compare_digest(self._tag(key, row), tag)
                        and line == (encode(dict(row, tag=tag)) + "\n").encode(),
                        "journal authentication failed")
                head = tag
                rows.append(row)
            require(hmac.compare_digest(head, self.anchor.read_text("ascii")),
                    "audit head mismatch, possible truncation")
            require((not rows if initial else rows and rows[0]["event"] == "enrollment"),
                    "missing or duplicate enrollment")
            yield stream, key, rows, head

    def audit(self):
        with self._locked() as (_, _, rows, head):
            return rows, head

    def _commit(self, decide, initial=False):
        with self._locked(initial) as (stream, key, rows, head):
            now = int(time.time())
            require(not rows or now >= rows[-1]["time"], "system clock moved backwards")
            row = dict(decide(rows), seq=len(rows)+1, time=now, prev=head)
            tag = self._tag(key, row)
            stream.write((encode(dict(row, tag=tag)) + "\n").encode())
            stream.flush()
            os.fsync(stream.fileno())
            with tempfile.NamedTemporaryFile(dir=self.anchor.parent, delete=False) as temp:
                temp.write(tag.encode())
                temp.flush()
                os.fsync(temp.fileno())
            os.replace(temp.name, self.anchor)
            _sync(self.anchor.parent)
            return tag

    def key_check(self, policy, counter):
        def confirm(rows):
            require(rows[0]["policy"] == policy, "enrollment changed")
            last = next(r["counter"] for r in reversed(rows) if "counter" in r)
            require(counter > last or counter == last == 0, "counter regression")
            return dict(event="key-check", policy=policy, counter=counter)
        return self._commit(confirm)

    def issue(self, ticket, digest, manifest):
        def start(rows):
            require(rows[0]["policy"] == manifest["policy"], "enrollment changed")
            require(not any(r.get("ticket") == ticket or
                            (r["event"] == "accepted" and r["digest"] == digest) for r in rows),
                    "duplicate ticket or decision")
            return dict(event="issued", digest=digest, ticket=ticket, manifest=manifest)
        return self._commit(start)

    def finish(self, ticket, digest, check, ttl):
        # Serialize the read/check/consume sequence even across multiple processes.
        def consume(rows):
            issued = rows[-1]
            require(issued["event"] == "issued" and issued["ticket"] == ticket
                    and issued["digest"] == digest, "stale or consumed challenge")
            result = dict(event="rejected", ticket=ticket, digest=digest)
            try:
                comment_id, counter, proof_hash = check()
                require(int(time.time()) - issued["time"] < ttl, "expired")
                previous = [r for r in rows if r["event"] == "accepted"]
                last = previous[-1] if previous else rows[0]
                require(type(comment_id) is int and comment_id > last.get("comment_id", 0),
                        "reused decision")
                prior = next(r["counter"] for r in reversed(rows) if "counter" in r)
                require(counter > prior or counter == prior == 0,
                        "authenticator counter regression")
                result.update(event="accepted", comment_id=comment_id, counter=counter,
                              proof_sha256=proof_hash)
            except Exception:
                # A failed attempt consumes the challenge. Never persist raw exceptions.
                pass
            return result
        tag = self._commit(consume)
        rows, _ = self.audit()
        # A concurrent decision can append only after the current fsync.
        require(any(r["event"] == "accepted" and r["ticket"] == ticket
                    and r["digest"] == digest for r in rows), "decision rejected")
        return tag
