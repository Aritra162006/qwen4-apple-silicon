"""Private git snapshots outside the model's writable roots. No remotes or hooks."""

import re
import shutil
import subprocess as sp


def git(wd, *args, output=True):
    repo = wd.parent / "history.git"
    env = dict(
        PATH="/usr/bin:/bin:/opt/homebrew/bin",
        HOME=str(wd.parent),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL="/dev/null",
        GIT_AUTHOR_NAME="Local",
        GIT_AUTHOR_EMAIL="local@localhost",
        GIT_COMMITTER_NAME="Local",
        GIT_COMMITTER_EMAIL="local@localhost",
    )
    if not repo.exists():
        sp.run(
            ["/usr/bin/git", "init", "--bare", "--quiet", "--template=", repo],
            env=env,
            check=True,
        )
    return sp.run(
        [
            "/usr/bin/git",
            "--no-pager",
            "--git-dir",
            repo,
            "--work-tree",
            wd,
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
            *args,
        ],
        cwd=wd,
        env=env,
        stdout=sp.PIPE if output else None,
        text=True,
        check=True,
    ).stdout


def save(wd, label):
    from agent import sensitive

    if shutil.disk_usage(wd).free < 9 * 2**30:
        raise ValueError("Low disk")
    for p in wd.rglob("*"):
        if p.is_symlink() or p.name == ".git":
            raise ValueError("Unsafe path in copy")
        if p.is_file() and (
            p.stat().st_size > 2**21 or sensitive.search(p.read_bytes())
        ):
            raise ValueError("Oversize or sensitive file, snapshot skipped")
    git(wd, "add", "-A", "--", ".")
    if git(wd, "diff", "--cached", "--name-only"):
        git(wd, "commit", "-q", "-m", label)
    return git(wd, "rev-parse", "HEAD").strip()


def review(wd, action, args):
    if action == "history":
        git(wd, "log", "--oneline", "-30", output=False)
    elif action == "changes":
        first = git(wd, "rev-list", "--max-parents=0", "HEAD").strip()
        git(wd, "status", "--short", output=False)
        git(wd, "diff", "--no-ext-diff", "--no-textconv", first, "--", output=False)
    else:
        rev = args[0]
        if not re.fullmatch("[a-f0-9]{7,40}", rev):
            raise ValueError("Use a checkpoint hash")
        dest = wd.parent / ("recovered-" + rev)
        dest.mkdir()
        git(wd, "archive", "-o", str(dest / "snapshot.tar"), rev)
        import tarfile

        with tarfile.open(dest / "snapshot.tar") as t:
            t.extractall(dest, filter="data")
        print(dest)
