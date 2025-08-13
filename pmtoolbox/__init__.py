from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Dict, Iterable, List, Optional

UPTIME_PATTERN = re.compile(r"^(?:(?P<d>\d+)d)?(?:(?P<h>\d+)h)?(?:(?P<m>\d+)m)?(?:(?P<s>\d+)s)?$", re.I)
MEM_PATTERN = re.compile(r"^(?P<value>[0-9]\.?[0-9]+)\s(?P<unit>kb|mb|gb|b)?$", re.I)
HEADER_PATTERN = re.compile(r"^\+---\s+(?P<name>.+?)\s*$")
KV_PATTERN = re.compile(r"^(?P<key>[A-Za-z\s]+):\s*(?P<value>.*)$")


class PM2Error(RuntimeError):
    """Generic wrapper for pm2-related failures.

    No sugar-coating here: when pm2 borks, this exception gets hurled.
    """


