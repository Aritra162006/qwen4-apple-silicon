# Qwen4 model inventory

The base [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8) is lineage only. The deployed qwen4exp weights were the two Ora 2.6 bpw GGUF shards with embedded NextN. Quantization varies by tensor, including IQ2_XXS, IQ2_XS and IQ2_S routed blocks. The separate DFlash2 Q8_0 GGUF was a llama.cpp draft. The Q4_0 sel4 pack and restricted vocabulary served Strata draft experiments. The MLX T3 loop adapter was a separate depth experiment, precision unspecified. Card licenses below come from saved metadata. Check base and derivative terms before use. No weights are distributed.

Use the exact linked assets and save to the indicated paths. Verify each with `shasum -a 256 FILE` against its entry. The archive-time hashes of both Ora shards, drafts and adapter agree with stored LFS hashes. Only after restoring every variant use `shasum -a 256 -c archive/models.sha256`. The optional variants are unnecessary for B6.

## Conversion recipe

Use the original b13759 arm64 distribution and unpack Strata as described in [reconstruction](reconstruction-guide.md). Create work/packenv with Python 3.12.13, NumPy 2.5.5 and regex 2026.12.31, the versions recorded in the old environment. Run from root with ample disk headroom.

```sh
work/packenv/bin/python prepare_strata.py
work/packenv/bin/python work/strata/presets/qwen4-gsq-iq3xxs-metal/build_draft_vocab.py --tokenizer-dir work/ora-metal/pack/tokenizer --out work/ora-metal/draft_vocab.bin
```

The custom writer splits the first shard into 40 blocks. It converts only 15 mismatched gate/up pairs via float32 to Q8_0, bounds reconstruction error, and invokes iq_pack.py with --compat-bf16. The resulting mixed trunk, dense arena, indices and tokenizer inherit source terms. Conversion records live in conversion/. The generated vocabulary recipe is inferred from the saved preset. Exact regeneration of derivative bytes, original download availability and numerical equivalence remain unverified. See [problems](../docs/problems.md) before interpreting alternative backend tests.

### `models/Qwen4-35B-A3B-Ora-2.6bpw-00001-of-00002.gguf`

[oracomputing/Qwen4-35B-A3B-Ora-GGUF @ 9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b](https://huggingface.co/oracomputing/Qwen4-35B-A3B-Ora-GGUF/resolve/9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b/Qwen4-35B-A3B-Ora-2.6bpw-00001-of-00002.gguf) · apache-2.0  
11,868,602,656 bytes · SHA-256 `76d60580d7a213024e579e729b12a2d9405ed359b08aa3073ef8094617738558`

### `models/Qwen4-35B-A3B-Ora-2.6bpw-00002-of-00002.gguf`

[oracomputing/Qwen4-35B-A3B-Ora-GGUF @ 9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b](https://huggingface.co/oracomputing/Qwen4-35B-A3B-Ora-GGUF/resolve/9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b/Qwen4-35B-A3B-Ora-2.6bpw-00002-of-00002.gguf) · apache-2.0  
11,520,258,240 bytes · SHA-256 `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4`

### `work/dflash2-Qwen4-35B-A3B-Q8_0.gguf`

[foobarbif/Qwen4-35B-A3B-DFlash2-GGUF @ 90c21e219ee542ceaf02bb5e55adaf34688e7c56](https://huggingface.co/foobarbif/Qwen4-35B-A3B-DFlash2-GGUF/resolve/90c21e219ee542ceaf02bb5e55adaf34688e7c56/dflash2-Qwen4-35B-A3B-Q8_0.gguf) · apache-2.0  
431,124,512 bytes · SHA-256 `1e439e77bc50babc765e0797434f5b30856005e05d64ad2ce21759bc5409704a`

### `work/ora-metal/dflash2-q4_0-sel4.pack`

[alesha-pro/Qwen4-35B-A3B-GSQ-RCO-Uncensored-GGUF @ 029c75da9a01cdffd7fe3146d24bc28c05737813](https://huggingface.co/alesha-pro/Qwen4-35B-A3B-GSQ-RCO-Uncensored-GGUF/resolve/029c75da9a01cdffd7fe3146d24bc28c05737813/dflash2-q4_0-sel4.pack) · apache-2.0  
222,655,488 bytes · SHA-256 `5998c27230a728413d0011a3f9522ea9f856b1ccd8d7f078c4a3335b62ff008b`

### `work/ora-metal/draft_vocab.bin`

Derived locally from Ora, see recipe below  
342,444 bytes · SHA-256 `2e723f60effb582448c9d5e27942e4d339cfdd1744a80b1555c1815804cee0ed`

### `work/ora-metal/loop_adapter_mlx.json`

[sliderforthewin/Looped-Qwen4-35B-A3B @ 1574631bdf25566d969a65292cc41234da4228c8](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/resolve/1574631bdf25566d969a65292cc41234da4228c8/mlx/default_t3/loop_adapter_mlx.json) · mit  
799 bytes · SHA-256 `b7ad4f04d3fd4265a3a7a4ad7a08de13ef24db60d0053e0c539336e63c0cc0f8`

### `work/ora-metal/loop_adapter_mlx.safetensors`

[sliderforthewin/Looped-Qwen4-35B-A3B @ 1574631bdf25566d969a65292cc41234da4228c8](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/resolve/1574631bdf25566d969a65292cc41234da4228c8/mlx/default_t3/loop_adapter_mlx.safetensors) · mit  
24,515,568 bytes · SHA-256 `48a982575a45f3da3a5afb3845418cf8ba154d68e696b377ee6262486d498d66`

### `work/ora-metal/trunk40.gguf`

Derived locally from Ora, see recipe below  
17,568,415,040 bytes · SHA-256 `15c2f102e5d095583684c88428adc42cb1118730414e7d135620701d14090c78`

### `work/ora-metal/pack/compat-bf16.json`

Derived locally from Ora, see recipe below  
32,323 bytes · SHA-256 `3a86045e9a42e0599d23f620d4991a6ac153d9ccd433504a6bc5ffc157e4d3c0`

### `work/ora-metal/pack/conversions.json`

Derived locally from Ora, see recipe below  
126,912 bytes · SHA-256 `e16bafb708b7881d0e7cb633f7044a7bea19b74bdf51dc09116a1490c772a64a`

### `work/ora-metal/pack/dense.bin`

Derived locally from Ora, see recipe below  
809,652,736 bytes · SHA-256 `377cf90cebb5091f2cdcb68750973a15c58c5ee8db4ff8e78a385b486e4f4ffc`

### `work/ora-metal/pack/index.txt`

Derived locally from Ora, see recipe below  
77,151 bytes · SHA-256 `2bf077b652281217c11ff744dce1b68b2a4c2c619efd80a8e8deec235272c52f`

### `work/ora-metal/pack/native_experts.txt`

Derived locally from Ora, see recipe below  
2,656 bytes · SHA-256 `b1f03b7cb210a7239730317fc5fa213392a02a04dbdc6ef74675ada957976211`

### `work/ora-metal/pack/tokenizer/tokenizer.json`

Derived locally from Ora, see recipe below  
523 bytes · SHA-256 `c931255288f4b36a41a5dab6e5d764c139fd9b69e29711c6cef1839369b986d2`

### `work/ora-metal/pack/tokenizer/merges.txt`

Derived locally from Ora, see recipe below  
3,353,258 bytes · SHA-256 `4ba698529766c7a2f5052083ea10cdf2485577f5237a332ee291054eb11e3332`

### `work/ora-metal/pack/tokenizer/chat_template.jinja`

Derived locally from Ora, see recipe below  
11,670 bytes · SHA-256 `fa5c7fb06ab489f810663114f507c0473460162d89721c3b6b85081a1b65da4f`

### `work/ora-metal/pack/tokenizer/token_type.json`

Derived locally from Ora, see recipe below  
744,960 bytes · SHA-256 `4b6efcb1612066847b5ad7522d44908d311484f022bd521f470daa621c29db36`

### `work/ora-metal/pack/tokenizer/vocab.json`

Derived locally from Ora, see recipe below  
5,737,005 bytes · SHA-256 `4ba64f0332abcfb0b600b7df1537d1e836e68009d5fb7cdb77339738dc6365c4`