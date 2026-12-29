# From a coding request to expert reads

## Agent and runtime

```mermaid
flowchart TD
  CLI["mac · local project copy"] --> A["agent.py · task and tool policy"]
  A --> R["retrieval.py · ranked excerpts"]
  R --> H["DeepSeek Harness · sandboxed tools"]
  H --> G["bridge.py · graph lookup"]
  H --> E["Engram · per-project state"]
  H --> P["Loopback proxy · budget.py"]
  P --> L["llama.cpp b13759 · Metal + CPU"]
  S["runtime.py · pressure and swap guards"] --> L
  L --> M["Ora shards · lazy tables and routed weights"]
  H --> C["checkpoints.py · review and recovery"]
```

Read [runtime.py](../runtime.py) for launch and lifetime, [agent.py](../agent.py) for interception and [retrieval.py](../retrieval.py) for context selection. The saved client ceiling was 16K. The populated ladder called the server separately. The animation tooling tests changes to synthetic scenes and timing. It supplies no evidence of unrestricted repository autonomy.

## Original transfer

```mermaid
flowchart LR
  ID["Layer + expert IDs"] --> Plan{"Bank hit?"}
  Plan -->|yes| GPU["Metal compute"]
  Plan -->|miss| Read["Reader pool · pread"]
  Read --> Stage["Staging slot"]
  Stage --> Temp["Generic setter · temporary source"]
  Temp --> Blit["Blit and signal"]
  Blit --> Bank["Ready bank slot"]
  Bank --> GPU
```

## B6 experimental transfer

```mermaid
flowchart TD
  Jobs["Demand plan · optional deduplication"] --> Test{"Compatible shared destination?"}
  Test -->|yes| Alias{"Disjoint ranges?"}
  Alias -->|yes| Direct["Parallel pread into shared bank"]
  Alias -->|no| Ordered["Ordered fallback"]
  Test -->|no| Pool["Fallback · reusable pool when enabled"]
  Pool --> Flush["Flush pending slots before reuse"]
  Flush --> Fence["Wait for submitted copies"]
  Fence --> Ready["Publish ready ranges"]
  Direct --> Ready
  Ordered --> Ready
  Ready --> Compute["Consume in original order"]
```

[Patch](../optimization-20261229-0314/patches/B6.patch) · [Matched test](../optimization-20261229-0314/tests/matched.cpp). Direct eligibility requires matching Metal device, shared storage, mapped address and valid bounds. The test exercises selected pieces. Runtime ordering across full inference remains unqualified.

## Compaction and recovery candidate

```mermaid
flowchart TD
  Start["Read slot capacity · cap at 16K"] --> Fit{"Template + output fit?"}
  Fit -->|yes| Run["Request generation"]
  Fit -->|no| Sum["Reconcile tool results · summarize without tools"]
  Sum --> Save["Commit validated journal epoch"]
  Save --> Retry{"Fits after recount?"}
  Retry -->|yes| Run
  Retry -->|no| Refuse["Stop safely"]
  Run --> Intent["Persist tool intent before relay"]
  Intent --> Result["Record result on later request"]
  Intent -->|interruption| Resume["Reload journal and reconcile hashes"]
  Resume -->|ambiguous effect| Refuse
  Resume -->|resolved| Start
```

[Isolated Harness](../optimization-20261229-0314/harness/) · [Protocol fixture](../optimization-20261229-0314/tests/protocol.py). The proxy and Harness persist separate state. Journals can contain private material and are excluded from this archive.
