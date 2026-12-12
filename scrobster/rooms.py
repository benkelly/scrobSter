"""Rooms: the inputs scrobSter listens to, and who receives each one.

A room is a microphone on this machine or a stream, such as a camera's RTSP or
RTSPS feed. A camera URL usually carries a password, so the password never
leaves the server: the API shows it as MASK, and error text from ffmpeg is
redacted before anybody can read it. Some cameras put the secret in the path
instead, such as UniFi Protect's rtsps://host:7441/<token>, so the log and
error text hide the path as well.

A browser room has no input on the server. A browser in the room, such as a
tablet by the hi-fi, records the clips and sends them with a room token.
"""
import re
import time
from urllib.parse import unquote, urlsplit

from . import config, db, events

KINDS = ("device", "stream", "browser")
STREAM_SCHEMES = ("rtsp", "rtsps", "http", "https")
MASK = "***"
NAME_MAX = 40


# --- camera URLs -------------------------------------------------------------

def _password(url):
    """The password as written in the URL, still percent-encoded, or None."""
    userinfo, at, _ = urlsplit(url).netloc.rpartition("@")
    if not at or ":" not in userinfo:
        return None
    return userinfo.partition(":")[2]


def mask_url(url):
    """The URL with its password replaced by MASK, safe to show."""
    if not url:
        return url
    password = _password(url)
    if not password:
        return url
    parts = urlsplit(url)
    userinfo, _, host = parts.netloc.rpartition("@")
    netloc = f"{userinfo.partition(':')[0]}:{MASK}@{host}"
    return parts._replace(netloc=netloc).geturl()


def log_url(url):
    """The URL with its password and its path hidden, safe for the log and for
    error text. UniFi Protect's path is a token that opens the camera, and a
    log is often pasted into an issue. The page still shows the path, through
    mask_url, so a room can be edited."""
    if not url:
        return url
    parts = urlsplit(mask_url(url))
    if parts.path in ("", "/") and not parts.query:
        return parts.geturl()
    return parts._replace(path=f"/{MASK}", query="", fragment="").geturl()


def _path_secret(url):
    """The first path segment, the part UniFi Protect uses as the token."""
    return urlsplit(url).path.strip("/").partition("/")[0]


def merge_url(new, old):
    """Apply an edited URL. A password still shown as MASK keeps the saved one,
    so the form can change a path without asking for the password again."""
    if _password(new) != MASK:
        return new
    saved = _password(old or "")
    if saved is None:
        raise ValueError(f"type the camera password in place of {MASK}")
    parts = urlsplit(new)
    userinfo, _, host = parts.netloc.rpartition("@")
    netloc = f"{userinfo.partition(':')[0]}:{saved}@{host}"
    return parts._replace(netloc=netloc).geturl()


def redact(text, url):
    """Remove a URL's password from text, such as an ffmpeg error that quotes
    the input it could not open."""
    if not text or not url:
        return text
    text = text.replace(url, log_url(url)).replace(mask_url(url), log_url(url))
    password = _password(url)
    # A very short password would also hide ordinary letters. The full URL,
    # which is what ffmpeg quotes, is already gone.
    if password and len(password) >= 4:
        for form in {password, unquote(password)}:
            text = text.replace(form, MASK)
    # A path segment as long as a token is hidden too, in case ffmpeg quotes
    # the path alone. A short one, such as "live", is left readable.
    token = _path_secret(url)
    if len(token) >= 12:
        text = text.replace(token, MASK)
    return text


def check_url(url):
    """A stream URL ffmpeg should open. Anything else, a local file for one, is
    refused, because ffmpeg would read it."""
    url = (url or "").strip()
    parts = urlsplit(url)
    if parts.scheme.lower() not in STREAM_SCHEMES or not parts.hostname:
        raise ValueError("a camera URL starts with rtsp://, rtsps://, http:// or https://"
                         " and names a host")
    if re.search(r"\s", url):
        raise ValueError("a camera URL cannot contain spaces")
    return url


# --- storage -----------------------------------------------------------------

def list_rooms():
    with db._conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM rooms ORDER BY id").fetchall()]


def get_room(room_id):
    with db._conn() as c:
        row = c.execute("SELECT * FROM rooms WHERE id=?", (room_id,)).fetchone()
    return None if row is None else dict(row)


def check_interval(value):
    """A room's own seconds between listens, or None to follow MATCH_INTERVAL."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError
        seconds = int(value)
    except (TypeError, ValueError):
        raise ValueError("the interval is a whole number of seconds") from None
    low, high = config.MATCH_INTERVAL_RANGE
    if not low <= seconds <= high:
        raise ValueError(f"a room listens every {low} to {high} seconds")
    return seconds


def check_quiet(value):
    """A room's own quiet level in dBFS, or None to follow QUIET_DBFS."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        if isinstance(value, bool):
            raise ValueError
        level = float(value)
    except (TypeError, ValueError):
        raise ValueError("the quiet level is a number of dBFS, such as -50") from None
    low, high = config.QUIET_DBFS_RANGE
    # NaN fails both comparisons, so it is refused here too.
    if not low <= level <= high:
        raise ValueError(f"a room's quiet level is {low} to {high} dBFS")
    return round(level, 1)


def _clean(fields, existing=None):
    """Check a room's fields and fill in what an edit left out."""
    room = dict(existing or {"kind": "device", "enabled": 1})
    for key in ("name", "kind", "backend", "device", "url", "enabled"):
        if key in fields and fields[key] is not None:
            room[key] = fields[key]
    name = str(room.get("name") or "").strip()
    if not name:
        raise ValueError("give the room a name")
    if len(name) > NAME_MAX:
        raise ValueError(f"keep the name to {NAME_MAX} characters")
    kind = room.get("kind")
    if kind not in KINDS:
        raise ValueError(f"a room is one of {', '.join(KINDS)}")
    # None is a choice here, back to MATCH_INTERVAL, so it is not "left out".
    interval = fields["interval"] if "interval" in fields else room.get("interval")
    # The same for the quiet level: None goes back to QUIET_DBFS.
    quiet = fields["quiet_dbfs"] if "quiet_dbfs" in fields else room.get("quiet_dbfs")
    out = {"name": name, "kind": kind, "enabled": int(bool(room.get("enabled"))),
           "backend": None, "device": None, "url": None,
           "interval": check_interval(interval), "quiet_dbfs": check_quiet(quiet)}
    if kind == "stream":
        out["url"] = check_url(merge_url(str(room.get("url") or ""),
                                         (existing or {}).get("url")))
    elif kind == "browser":
        pass  # the clips arrive over HTTP, so there is nothing to open here
    else:
        backend = str(room.get("backend") or "").strip() or None
        if backend and not re.fullmatch(r"[a-z0-9_]+", backend):
            raise ValueError("that is not an ffmpeg input format")
        out["backend"] = backend
        # Empty follows AUDIO_DEVICE, like the first room of an upgrade.
        out["device"] = str(room.get("device") or "").strip() or None
    return out


def add_room(**fields) -> dict:
    room = _clean(fields)
    with db._conn() as c:
        if c.execute("SELECT 1 FROM rooms WHERE name=?", (room["name"],)).fetchone():
            raise ValueError("another room has that name")
        room_id = c.execute(
            "INSERT INTO rooms(name, kind, backend, device, url, enabled, interval,"
            " quiet_dbfs, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (room["name"], room["kind"], room["backend"], room["device"], room["url"],
             room["enabled"], room["interval"], room["quiet_dbfs"],
             int(time.time()))).lastrowid
    return get_room(room_id)


def update_room(room_id, **fields) -> dict:
    existing = get_room(room_id)
    if existing is None:
        raise LookupError("no such room")
    room = _clean(fields, existing)
    with db._conn() as c:
        if c.execute("SELECT 1 FROM rooms WHERE name=? AND id!=?",
                     (room["name"], room_id)).fetchone():
            raise ValueError("another room has that name")
        c.execute("UPDATE rooms SET name=?, kind=?, backend=?, device=?, url=?, enabled=?,"
                  " interval=?, quiet_dbfs=? WHERE id=?",
                  (room["name"], room["kind"], room["backend"], room["device"],
                   room["url"], room["enabled"], room["interval"], room["quiet_dbfs"],
                   room_id))
    return get_room(room_id)


def delete_room(room_id):
    with db._conn() as c:
        c.execute("DELETE FROM rooms WHERE id=?", (room_id,))


# --- who receives a room -------------------------------------------------------

def members(room_id) -> list[dict]:
    """Users who chose to receive what this room hears."""
    with db._conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT u.* FROM room_members m JOIN users u ON u.id = m.user_id"
            " WHERE m.room_id=? ORDER BY u.id", (room_id,)).fetchall()]


def rooms_of(user_id) -> list[int]:
    with db._conn() as c:
        return [r[0] for r in c.execute(
            "SELECT room_id FROM room_members WHERE user_id=? ORDER BY room_id",
            (user_id,)).fetchall()]


def set_member(room_id, user_id, on: bool):
    with db._conn() as c:
        if on:
            c.execute("INSERT OR IGNORE INTO room_members(room_id, user_id) VALUES(?,?)",
                      (room_id, user_id))
        else:
            c.execute("DELETE FROM room_members WHERE room_id=? AND user_id=?",
                      (room_id, user_id))
    events.emit("member", room_id=room_id, user_id=user_id, on=bool(on))


def join_all(user_id):
    with db._conn() as c:
        c.execute("INSERT OR IGNORE INTO room_members(room_id, user_id)"
                  " SELECT id, ? FROM rooms", (user_id,))
    events.emit("member", room_id=None, user_id=user_id, on=True)
