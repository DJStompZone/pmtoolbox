from pmtoolbox import *


@dataclass
class PM2Process:
    """Represents a single PM2 process entry parsed from pm2 -m ls.

    Attributes:
        name: Application name appearing after the "+---" banner.
        namespace: PM2 namespace (usually "default").
        version: Package/application version, or "N/A".
        pid: OS process ID (int) if running, else None.
        pm2_id: PM2's internal numeric id.
        status: Text status like "online", "stopped", "errored".
        mode: PM2 mode ("fork" or "cluster").
        restarted: How many times PM2 has restarted the app.
        uptime: Uptime as a timedelta, if available.
        memory_bytes: RSS memory usage in bytes, if available.
        error_log: Path to the error log file, if present.
        watching: Whether file watching is on.
        pid_file: Path to the PM2 pid file, if present.
        _client: Backref to the PM2Client that fetched this, used for actions.
    """

    name: str
    namespace: Optional[str] = None
    version: Optional[str] = None
    pid: Optional[int] = None
    pm2_id: Optional[int] = None
    status: Optional[str] = None
    mode: Optional[str] = None
    restarted: Optional[int] = None
    uptime: Optional[timedelta] = None
    memory_bytes: Optional[int] = None
    error_log: Optional[str] = None
    watching: Optional[bool] = None
    pid_file: Optional[str] = None

    _client: "PM2Client" = field(default=None, repr=False, compare=False)

    # -------------------- Convenience & control methods -------------------- #

    def refresh(self) -> "PM2Process":
        """Re-fetch this process' info from pm2 and update fields in place.

        Returns self for easy chaining. Requires that this instance was
        created by a PM2Client (so _client is set)."""
        if not self._client:
            raise PM2Error("This PM2Process is detached; no client to refresh from.")
        updated = self._client.get(self.name) or (self.pm2_id is not None and self._client.get(self.pm2_id))
        if not updated:
            raise PM2Error(f"Process '{self.name or self.pm2_id}' not found on refresh.")
        for f in (
            "namespace",
            "version",
            "pid",
            "pm2_id",
            "status",
            "mode",
            "restarted",
            "uptime",
            "memory_bytes",
            "error_log",
            "watching",
            "pid_file",
        ):
            setattr(self, f, getattr(updated, f))
        return self

    # Control wrappers. These all pass through to pm2 and then refresh.

    def stop(self) -> "PM2Process":
        """pm2 stop <name|id> and refresh."""
        self._require_client()
        self._client._run(["stop", self._identity()])
        return self.refresh()

    def start(self) -> "PM2Process":
        """pm2 start <name|id> and refresh.

        Note: starting by name assumes an existing pm2 config/ecosystem.
        """
        self._require_client()
        self._client._run(["start", self._identity()])
        return self.refresh()

    def restart(self) -> "PM2Process":
        """pm2 restart <name|id> and refresh."""
        self._require_client()
        self._client._run(["restart", self._identity()])
        return self.refresh()

    def send_signal(self, signal: str) -> "PM2Process":
        """pm2 sendSignal <SIGNAL> <name|id> and refresh.

        Example: proc.send_signal("SIGTERM")."""
        self._require_client()
        self._client._run(["sendSignal", signal, self._identity()])
        return self.refresh()

    def trigger(self, action: str) -> "PM2Process":
        """pm2 trigger <name|id> <action> and refresh.

        For modules supporting pmx actions (rare but handy)."""
        self._require_client()
        self._client._run(["trigger", self._identity(), action])
        return self.refresh()

    # Helpers
    def _require_client(self) -> None:
        if not self._client:
            raise PM2Error("This PM2Process is detached; action requires a client.")

    def _identity(self) -> str:
        return str(self.pm2_id if self.pm2_id is not None else self.name)

    def repr(self) -> str:
        return (
            f"PM2Process(name={self.name!r}, id={self.pm2_id}, status={self.status!r}, "
            f"pid={self.pid}, mem={self.memory_bytes}B, uptime={self.uptime})"
        )