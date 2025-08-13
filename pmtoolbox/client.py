from pmtoolbox import *
from pmtoolbox.process import PM2Process
from pmtoolbox.parser import parse_pm2_ls

class PM2Client:
    """Thin wrapper around the pm2 CLI.

    This class runs pm2 -m ls, parses its intentionally janky text output,
    and gives you structured objects you can actually use.

    Chef's note: if pm2 isn't on PATH, set pm2_path to an absolute path.
    """

    def __init__(self, pm2_path: Optional[str] = None):
        self.pm2_path = pm2_path or shutil.which("pm2")
        if not self.pm2_path:
            raise PM2Error("pm2 not found on PATH. Install pm2 or provide pm2_path.")

    # ------------------------------ Public API ----------------------------- #

    def list(self) -> List[PM2Process]:
        """Return all processes from pm2 -m ls as PM2Process objects."""
        stdout = self._run(["-m", "ls"], capture_output=True)
        procs = parse_pm2_ls(stdout)
        for p in procs:
            p._client = self
        return procs

    def by_name(self) -> Dict[str, PM2Process]:
        """Dictionary of processes keyed by name (last wins on duplicates)."""
        return {p.name: p for p in self.list() if p.name}

    def by_id(self) -> Dict[int, PM2Process]:
        """Dictionary of processes keyed by pm2 id."""
        return {int(p.pm2_id): p for p in self.list() if p.pm2_id is not None}

    def get(self, key: str | int) -> Optional[PM2Process]:
        """Fetch a single process by name or pm2 id.

        Returns None if not found. Fresh snapshot each call.
        """
        if isinstance(key, int) or (isinstance(key, str) and key.isdigit()):
            return self.by_id().get(int(key))
        return self.by_name().get(str(key))

    def refresh_all(self) -> List[PM2Process]:
        """Re-run pm2 -m ls and return a fresh list."""
        return self.list()

    # ----------------------------- CLI plumbing ---------------------------- #

    def _run(self, args: Iterable[str], capture_output: bool = False) -> str:
        cmd = [self.pm2_path, *args]
        try:
            cp = subprocess.run(
                cmd,
                check=True,
                text=True,
                capture_output=capture_output,
            )
        except subprocess.CalledProcessError as e:
            # Include any stderr for maximum diagnostic juice
            msg = e.stderr.strip() if e.stderr else str(e)
            raise PM2Error(f"pm2 command failed: {' '.join(cmd)} {msg}") from e
        return cp.stdout if capture_output else ""