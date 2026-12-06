# GSM8K test protocol / Protocolo GSM8K

`gsm8k_test.jsonl` is the GSM8K test split used for every quality number in
this repository. The evaluator:

- shuffles with `seed=42`, takes the first 100 rows;
- uses the same system prompt as `scripts/eval_gsm8k.py`;
- greedy decoding (`temperature=0`, `top_p=1`, `top_k=1`);
- `reasoning_effort=high`, `max_tokens=1536`;
- concurrency 4 (unless stated otherwise);
- extracts the last `#### <number>` or the last number.

The frozen receipts are in `results/512k/gsm8k-100.json`,
`results/256k/gsm8k-100.json`, `results/q4kxl-256k/gsm8k-100.json` and
`results/official/verify-256k/`.

`gsm8k_test.jsonl` is included for convenience. Check the GSM8K dataset license
before redistributing it.
