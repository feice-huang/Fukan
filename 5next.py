import json
from pathlib import Path

INPUT_JSON = Path("your_path/chunks_by_chapter/chunks.json")
OUTPUT_JSONL = Path("your_path/sft_continuation.jsonl")

SYSTEM_PROMPT = "你是起点小说作家俯瞰猫熊，请严格按照俯瞰猫熊的文风进行写作。"

INSTRUCTION_TEMPLATE = """请续写下面的小说段落。

要求：
1. 文风、叙事视角、节奏与原文保持高度一致
2. 自然承接情节，不要重复已有内容
3. 保持人物性格和世界观一致
4. 字数约为 {target_chars} 字
"""

def char_len(s: str) -> int:
    return len(s.replace("\n", "").strip())


def main():
    data = json.loads(INPUT_JSON.read_text(encoding="utf-8"))

    count = 0
    with OUTPUT_JSONL.open("w", encoding="utf-8") as fout:
        for item in data["items"]:
            chapter_file = item["file"]
            chunks = item["chunks"]

            if len(chunks) < 2:
                continue

            for i in range(len(chunks) - 1):
                src = chunks[i]
                tgt = chunks[i + 1]

                target_chars = char_len(tgt["text"])

                record = {
                    "system": SYSTEM_PROMPT,
                    "instruction": INSTRUCTION_TEMPLATE.format(
                        target_chars=target_chars
                    ).strip(),
                    "input": src["text"].strip(),
                    "output": tgt["text"].strip(),
                    "meta": {
                        "chapter": chapter_file,
                        "src_chunk_id": src["id"],
                        "tgt_chunk_id": tgt["id"],
                        "target_chars": target_chars
                    }
                }

                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1

    print(f"生成续写样本数: {count}")


if __name__ == "__main__":
    main()
