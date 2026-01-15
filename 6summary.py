import requests
import json
from pathlib import Path
from tqdm import tqdm

VLLM_URL = "http://localhost:8010/v1/chat/completions"
MODEL_NAME = "Qwen/Qwen3-8B"

INPUT_JSON = Path("your_path/chunks_by_chapter/chunks.json")
OUTPUT_JSONL = Path("your_path/sft_summary_expand.jsonl")

SUMMARY_SYSTEM = (
    "你是一个小说内容分析助手。"
    "你的任务是将小说段落压缩为客观、中性的内容摘要。"
    "不要模仿原文文风，不要加入评价，不要使用修辞。"
)

SUMMARY_INSTRUCTION = """请将下面的小说段落总结为一段客观摘要。

要求：
1. 不要使用代词，直接使用人物名称
2. 只保留关键情节、人物行为和因果关系
3. 不使用原文句式
4. 不超过 120 字
"""

EXPAND_SYSTEM = "你是起点小说作家俯瞰猫熊，请严格按照俯瞰猫熊的文风进行写作。"

EXPAND_INSTRUCTION_TEMPLATE = """根据下面的剧情摘要，将其扩写为完整的小说正文。

要求：
1. 严格按照俯瞰猫熊的文风进行写作
2. 情节完整展开，包含必要的描写和对话
3. 不要新增摘要中不存在的关键情节
4. 字数约为 {target_chars} 字
"""



def call_vllm(system, user, max_tokens=256):
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    resp = requests.post(VLLM_URL, json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()



def char_len(s: str) -> int:
    return len(s.replace("\n", "").strip())


def main():
    data = json.loads(INPUT_JSON.read_text(encoding="utf-8"))
    total = 0

    with OUTPUT_JSONL.open("w", encoding="utf-8") as fout:
        for item in tqdm(data["items"], desc="chapters"):
            chapter = item["file"]

            for chunk in tqdm(item["chunks"], desc=f"{chapter}", leave=False):
                original_text = chunk["text"].strip()
                target_chars = char_len(original_text)

                # 1️⃣ 生成 summary
                summary = call_vllm(
                    SUMMARY_SYSTEM,
                    SUMMARY_INSTRUCTION + "\n\n" + original_text,
                    max_tokens=256
                )
                # 打印当前 summary，便于检查
                print(f"[{chapter} | chunk {chunk['id']}] summary:\n{summary}\n")

                # 2️⃣ 构造扩写样本
                record = {
                    "system": EXPAND_SYSTEM,
                    "instruction": EXPAND_INSTRUCTION_TEMPLATE.format(
                        target_chars=target_chars
                    ).strip(),
                    "input": f"【剧情摘要】\n{summary}",
                    "output": original_text,
                    "meta": {
                        "chapter": chapter,
                        "chunk_id": chunk["id"],
                        "target_chars": target_chars
                    }
                }

                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                total += 1

    print(f"生成 summary→扩写 样本数: {total}")


if __name__ == "__main__":
    main()
