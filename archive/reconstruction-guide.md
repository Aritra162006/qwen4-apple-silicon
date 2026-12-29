# Restoring the project

Use a disposable working copy with ample free space. Keep an untouched copy of the archive. All paths below start at repository root unless enclosed in a subshell. The repository keeps the historical relative layout because benchmark wrappers read and transform sibling scripts.

## 1 · Offline review

From the directory containing the bundle use `git clone qwen4-apple-silicon.bundle restored` and enter restored. Alternatively extract the engineering tarball for a history-free copy. No weights or services are needed for these checks.

```sh
python3 -B scripts/verify.py
python3 -B scripts/charts.py
python3 -B speed_summary.py
(cd optimization-20261229-0314/harness && python3 -B test_phase.py)
```

Expect verified records, six SVGs, the adaptive 17.38 row and two passing test groups. `python3 -B scripts/verify.py --trace` reconstructs the synthetic routing trace once and verifies its SHA-256. The original trace contains layer and expert indices. No conversation text is needed.

## 2 · Source-only replay

Set the following variables in the same shell. Copy the retained original audit source.tgz into the new audit directory, or fetch the pinned upstream source from [downloads](downloads.md).

```sh
A=audit-20261229-0210
O=optimization-20261229-0314
python3 -B scripts/verify.py --source "$A/source.tgz"
```

The script verifies the source hash and replays the audit and B6 independently in temporary directories. Expect both hash checks to pass. B6 is cumulative against clean b13759, including qpool.h. Do not stack it on the audit or B5. B5 fragments are historical. The old metal.py generator is obsolete and excluded.

To build on a compatible Mac with the [recorded toolchain](dependency-manifest.md), run `bash "$O/scripts/rebuild.sh"` once in a fresh checkout. It builds B1, applies audit.diff with -p3 for B2, reverses that patch, applies B6.patch and builds the transfer tests. The archive adds a Git discovery ceiling so subdirectory patch application targets the extracted tree. For the original extended check also unpack the audit tree and apply its patch separately.

```sh
tar xzf "$A/source.tgz" -C "$A"
(cd "$A/llama.cpp-b13759" && patch -s -p3 -i "../../$O/patches/audit.diff")
(cd "$O" && python3 -B tests/check.py)
```

## 3 · Optional launcher restoration

Use the external releases only if rebuilding the local installation. Review downloads and terms first. Restore work/llama13759.tgz from the b13759 release. The other release locators are recorded in logs. This step requires network access.

```sh
mkdir -p data/checks data/projects models work/llama13759 bin
python3 work/get.py engram codebase-memory-mcp
grep -E 'work/(llama13759|engram|codebase-memory-mcp)\.tgz$' archive/downloads.sha256 | shasum -a 256 -c -
tar xzf work/llama13759.tgz -C work/llama13759
tar xzf work/engram.tgz -C bin engram
tar xzf work/codebase-memory-mcp.tgz -C bin codebase-memory-mcp
npm ci --prefix work/harness
command -v node > node.path
printf '%s\n' "$PWD/work/llama13759/llama-b13759/llama-server" > runtime.path
cp runtime.path "$O/harness/runtime.path"
```

Use the [model manifest](model-manifest.md) to restore only what you need. For the two main shards, `python3 weights.py` uses pinned metadata, checks space and verifies SHA-256. Optional Strata setup uses `python3 work/get.py Strata`, extraction into work/strata with --strip-components 1 and `python3 work/getkernels.py`. Preserve the included tools. The unrelated optional Gemma path is outside this reconstruction.

## 4 · Historical commands, only for a future controlled experiment

For the fixture provider, reserve ports 19371 and 19372, use disposable project state, then run `(cd "$O" && bash scripts/project.sh && python3 -B tests/protocol.py)`. Expect three summary epochs, three completed reads and a resume. This uses the installed Harness. The offline test above needs neither ports nor npm.

The matched test requires restored model files and builds. Use `(cd "$O" && python3 scripts/layout.py && python3 scripts/guard.py builds/matched)`. Expect 16 records with 512 exact pieces each. Times vary. [Report 22](../optimization-20261229-0314/reports/22-REPRODUCTION-AND-ROLLBACK.md) describes historical server trials. Keep pressure safeguards enabled, stop on any warning, and avoid repeating known pressure failures. The original launcher uses upstream binaries. B6 was never promoted.

Raw private state, generated responses, obsolete build trees and some raw diagnostic inputs were deliberately omitted. Scripts that aggregate those logs or resume a historical session cannot work from this snapshot alone. Historical hashes refer to the original paths and contents. Clean installation, full builds and live inference were not repeated during archival.
