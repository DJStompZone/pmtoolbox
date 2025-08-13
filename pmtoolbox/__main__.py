import argparse

from pmtoolbox.client import PM2Client

def main():
    """Tiny CLI for quick sanity checks.

    Examples:
        python -m pmtoolbox              # prints table
        python -m pmtoolbox restart 1    # restarts pm2 id 1
        python -m pmtoolbox stop MooseWRLDSMP
    """

    parser = argparse.ArgumentParser(description="PM2 monitor & control via pm2 -m ls parsing")
    subparsers = parser.add_subparsers(dest="cmd")

    # list
    parser.add_argument("--pm2", dest="pm2_path", default=None, help="Path to pm2 binary (optional)")

    # actions
    for act in ("restart", "stop", "start"):
        sp = subparsers.add_parser(act)
        sp.add_argument("target", help="Process name or pm2 id")

    sig = subparsers.add_parser("signal")
    sig.add_argument("signal")
    sig.add_argument("target")

    args = parser.parse_args()

    client = PM2Client(pm2_path=args.pm2_path)

    if not args.cmd:
        items = client.list()
        # Lightweight, no deps table output
        if not items:
            print("(no pm2 processes found)")
        else:
            # widths
            namew = max(len(p.name) for p in items)
            idw = max(len(str(p.pm2_id)) if p.pm2_id is not None else 1 for p in items)
            statusw = max(len(p.status or "") for p in items)

            header = f"{'NAME'.ljust(namew)}  {'ID'.rjust(idw)}  STATUS{''*(statusw-6)}  PID     MEM(bytes)  UPTIME"
            print(header)
            print("-" * len(header))
            for p in items:
                uptime = str(p.uptime) if p.uptime else "?"
                mem = str(p.memory_bytes) if p.memory_bytes is not None else "?"
                pid = str(p.pid) if p.pid is not None else "?"
                pm2_id = str(p.pm2_id) if p.pm2_id is not None else "?"
                status = (p.status or "?")
                print(f"{p.name.ljust(namew)}  {pm2_id.rjust(idw)}  {status.ljust(statusw)}  {pid.rjust(6)}  {mem.rjust(10)}  {uptime}")
    else:
        target = args.target if hasattr(args, "target") else None
        if args.cmd == "signal":
            proc = client.get(target)
            if not proc:
                raise SystemExit(f"No such process: {target}")
            proc.send_signal(args.signal)
        else:
            proc = client.get(target)
            if not proc:
                raise SystemExit(f"No such process: {target}")
            getattr(proc, args.cmd)()
        print(f"{args.cmd} -> {proc}")



if __name__ == "__main__":
    main()
