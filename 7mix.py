import json
import random
from pathlib import Path

# ========= 配置 =========
base_dir = Path("your_path")
cont_file = base_dir / "sft_continuation.jsonl"
expand_file = base_dir / "sft_summary_expand.jsonl"
out_file = base_dir / "sft_fukan.json"

ratio_cont = 6
ratio_expand = 4
seed = 42
# =======================

random.seed(seed)

def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

cont_lines = load_jsonl(cont_file)
expand_lines = load_jsonl(expand_file)

Nc = len(cont_lines)
Ns = len(expand_lines)

k = min(Nc // ratio_cont, Ns // ratio_expand)

num_cont = k * ratio_cont
num_expand = k * ratio_expand

print(f"Continuation: {Nc} → {num_cont}")
print(f"Summary-expand: {Ns} → {num_expand}")
print(f"Total: {num_cont + num_expand}")

# 随机采样
cont_sampled = random.sample(cont_lines, num_cont)
expand_sampled = random.sample(expand_lines, num_expand)

# 混合并打乱
mixed = cont_sampled + expand_sampled
random.shuffle(mixed)

# 写出
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(mixed, f, ensure_ascii=False, indent=2)

print(f"✅ Mixed dataset written to JSON array: {out_file}")
