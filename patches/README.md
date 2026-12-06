# Patches

No binary patches are required for this recipe.

The engine is pinned to the `alesha-pro/Strata` fork, branch `qwen4-opt`,
commit `3c7556d`. That branch already contains the Qwen4 speed work used here.
The only source-level fix in our pipeline is the tokenizer rule change
`pre: qwen4` → `qwen35`, which is done by `scripts/fix_tokenizer.py` on the
pack's `tokenizer.json`; it is needed by this branch's `server.py`.

`scripts/make_profile.py` writes the 40-layer × 256-expert STRP profile.

If you update Strata, re-validate the tokenizer intake and the q4_lite geometry
before trusting the numbers in this repository.
