"""Isolated same-slot cache probe. No project access or prompt logging."""

import fcntl
import secrets

from live import call, record

lock = open("data/agent.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
prefix = "Synthetic pad " + secrets.token_hex(4) + " red" * 512
for i, number in enumerate(("27", "83", "56")):
    response, row = call(
        prefix + "\nReturn only the number " + number + ".",
        "prefix" + str(i),
        limit=10,
        cache=i < 2,
    )
    row.update(cache_enabled=i < 2, exact=response.strip() == number)
    record(row)
    if not row["exact"] or row["pressure"] != 1 or row["swap_delta"] > 384:
        raise SystemExit("Probe stopped")
