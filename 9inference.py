"""
简单推理脚本：加载 Qwen3-8B + LoRA 适配器进行对话生成。
参考配置（fukan.yaml）：
- model_name_or_path: Qwen/Qwen3-8B
- adapter_name_or_path: your_save_path/qwen3-8b/lora/sft
- template: qwen3_nothink（通过 chat_template_kwargs 关闭 thinking）
- infer_backend: huggingface
"""

from typing import List, Dict
from pathlib import Path
import json

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, GenerationConfig
from peft import PeftModel
from tqdm import tqdm


MODEL_PATH = "Qwen/Qwen3-8B"
ADAPTER_PATH = "your_save_path/qwen3-8b/lora/sft"
INPUT_JSONL = Path("your_path/sft_summary_expand.jsonl")
OUTPUT_JSONL = Path("your_path/sft_summary_expand_infer.jsonl")


def load_model(
    model_path: str = MODEL_PATH,
    adapter_path: str = ADAPTER_PATH,
    device_map: str = "auto",
    dtype: str = "bfloat16",
):
    tokenizer = AutoTokenizer.from_pretrained(
        model_path,
        trust_remote_code=True,
    )

    base_model = AutoModelForCausalLM.from_pretrained(
        model_path,
        torch_dtype=getattr(torch, dtype),
        device_map=device_map,
        trust_remote_code=True,
    )

    model = PeftModel.from_pretrained(base_model, adapter_path)
    model.eval()

    return tokenizer, model


def build_prompt(
    tokenizer,
    messages: List[Dict[str, str]],
    add_generation_prompt: bool = True,
):
    """
    使用 chat_template，显式关闭 thinking。
    """
    return tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=add_generation_prompt,
        chat_template_kwargs={"enable_thinking": False},
    )


def generate(
    tokenizer,
    model,
    messages: List[Dict[str, str]],
    max_new_tokens: int = 256,
    temperature: float = 0.7,
    top_p: float = 0.9,
):
    prompt = build_prompt(tokenizer, messages)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

    gen_config = GenerationConfig(
        max_new_tokens=max_new_tokens,
        temperature=temperature,
        top_p=top_p,
        do_sample=True,
    )

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            generation_config=gen_config,
        )

    generated = outputs[0][inputs.input_ids.shape[1]:]
    return tokenizer.decode(generated, skip_special_tokens=True)


def run_batch():
    tokenizer, model = load_model()

    records = []
    with open(INPUT_JSONL, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))

    outputs = []
    for rec in tqdm(records, desc="inference"):
        system = rec.get("system", "")
        instruction = rec.get("instruction", "")
        user_input = rec.get("input", "")

        user_msg = f"{instruction}\n\n{user_input}".strip()
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ]

        resp = generate(tokenizer, model, messages, max_new_tokens=512)
        outputs.append(
            {
                "system": system,
                "instruction": instruction,
                "input": user_input,
                "output": resp,
                "meta": rec.get("meta", {}),
            }
        )

    with open(OUTPUT_JSONL, "w", encoding="utf-8") as f:
        for obj in outputs:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    print(f"完成推理：{len(outputs)} 条，输出：{OUTPUT_JSONL}")

if __name__ == "__main__":
    run_batch()
