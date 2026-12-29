# Environment at archival

- Apple M4 arm64, 10 CPU cores, 16 GiB unified memory. Clang target arm64-apple-darwin27.2.0. Xcode 27.3 build 27C47, Apple clang 21.0.0 (clang-2100.5.3.3), CMake 4.5.2, Git 2.51.0. These are local observations, not minimum versions.
- Homebrew Python 3.15.3 for core scripts. Offline verification uses standard library and a system patch utility. Mac-specific launchers use sandbox-exec, sysctl, vm_stat and related platform tools. Preserve /opt/homebrew/bin/python3 or adapt local.yml and the isolated copy. The /Users and /private rules in sandbox profiles are intentional restrictions.
- Node 24.23.0 and [npm lock](../work/harness/package-lock.json). DeepSeek Harness, Engram and codebase-memory-mcp versions and provenance are in [notices](../THIRD_PARTY_NOTICES.md).
- Optional conversion uses Python 3.12.13, uv 0.11.23, NumPy 2.5.5 and regex 2026.12.31 per installed metadata. Local codec experiments load Homebrew liblz4 and libzstd. Visual validation needs ffmpeg and ffprobe. Exact codec and media tool versions were not pinned.
- [Release artifacts and hashes](downloads.md) include the b13759 source and macOS arm64 runtime. The binary release page is the locator. Use its arm64 macOS tarball matching the recorded checksum. [Build flags](../optimization-20261229-0314/scripts/build.sh) disable the UI, examples, tests and shared libraries and embed Metal.
