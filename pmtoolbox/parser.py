from pmtoolbox import *
from pmtoolbox.process import PM2Process


def parse_pm2_ls(stdout: str) -> List[PM2Process]:
    """Parse the stdout of pm2 -m ls into PM2Process objects.

    The format is a series of blocks like:
        +--- AppName
        key : value
        key : value
        ...
    separated by blank lines. We tolerate minor variations and whitespace.
    """
    lines = [ln.rstrip() for ln in stdout.splitlines()]

    blocks: List[List[str]] = []
    cur: List[str] = []

    for ln in lines:
        if HEADER_PATTERN.match(ln):
            if cur:
                blocks.append(cur)
                cur = []
            cur.append(ln)
        elif ln.strip() == "":
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        blocks.append(cur)

    processes: List[PM2Process] = []
    for block in blocks:
        header = HEADER_PATTERN.match(block[0])
        if not header:
            # Skip weird debris
            continue
        name = header.group("name").strip()
        data: Dict[str, str] = {}
        for ln in block[1:]:
            m = KV_PATTERN.match(ln)
            if not m:
                continue
            key = m.group("key").strip().lower()
            value = m.group("value").strip()
            data[key] = value

        processes.append(_process_from_kv(name, data))

    return processes


def _process_from_kv(name: str, kv: Dict[str, str]) -> PM2Process:
    def as_int(key: str) -> Optional[int]:
        v = kv.get(key)
        if v is None or v == "N/A":
            return None
        try:
            return int(v)
        except ValueError:
            return None

    def as_bool(key: str) -> Optional[bool]:
        v = kv.get(key)
        if v is None:
            return None
        val = v.strip().lower()
        if val in ("yes", "true", "on"):  # pm2 uses 'no' in sample
            return True
        if val in ("no", "false", "off"):
            return False
        return None

    proc = PM2Process(
        name=name,
        namespace=kv.get("namespace"),
        version=kv.get("version"),
        pid=as_int("pid"),
        pm2_id=as_int("pm2 id"),
        status=kv.get("status"),
        mode=kv.get("mode"),
        restarted=as_int("restarted"),
        uptime=_parse_uptime(kv.get("uptime")),
        memory_bytes=_parse_memory(kv.get("memory usage")),
        error_log=kv.get("error log"),
        watching=as_bool("watching"),
        pid_file=kv.get("pid file"),
    )
    return proc


def _parse_uptime(text: Optional[str]) -> Optional[timedelta]:
    if not text:
        return None
    text = text.strip().lower()
    # Fast path for pure digits -> seconds
    if text.isdigit():
        return timedelta(seconds=int(text))
    m = UPTIME_PATTERN.match(text)
    if not m:
        return None
    parts = {k: int(v) for k, v in m.groupdict(default="0").items()}
    return timedelta(days=parts["d"], hours=parts["h"], minutes=parts["m"], seconds=parts["s"])


def _parse_memory(text: Optional[str]) -> Optional[int]:
    if not text:
        return None
    m = MEM_PATTERN.match(text.strip())
    if not m:
        return None
    value = float(m.group("value"))
    unit = (m.group("unit") or "b").lower()
    # Convert to bytes
    if unit == "b":
        return int(value)
    if unit == "kb":
        return int(value * 1024)
    if unit == "mb":
        return int(value * 1024 * 1024)
    if unit == "gb":
        return int(value * 1024 * 1024 * 1024)
    return None