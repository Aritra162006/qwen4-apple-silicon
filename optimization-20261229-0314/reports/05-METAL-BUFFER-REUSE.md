# Metal Buffer Reuse

MEASURED on M4. 32 × 512 KiB test slots, eight workers, 512 projections per trial. Single-piece shared pool 92.68 ms versus 128.11 ms generic median. One persistent pool replaces 512 transient per-piece buffer creations per trial by code path. Event commands also change, so this does not isolate allocation time alone. Runtime default slots are 2 MiB. See results/matched.jsonl.
