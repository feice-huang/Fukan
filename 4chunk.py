import json
import re
from pathlib import Path
from typing import List, Dict, Any

# 输入/输出目录
INPUT_DIR = Path("your_path/chapters_filtered")
OUTPUT_DIR = Path("your_path/chunks_by_chapter")
OUTPUT_JSON = OUTPUT_DIR / "chunks.json"
README_FILE = OUTPUT_DIR / "README.md"

def split_chapter_to_chunks(
    text: str,
    min_len: int = 400,
    target_len: int = 600,
    max_len: int = 800,
) -> List[str]:

    def char_len(s: str) -> int:
        return len(s.replace("\n", "").strip())

    # ---------- 1. 原始段落 ----------
    # 之前用空行分段，许多文本只有单换行导致整章成一段。
    # 改为逐行分段，遇空行跳过。
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]

    # ---------- 2. 构造 Block（合并连续对话行） ----------
    blocks: List[Dict] = []
    i = 0

    while i < len(paragraphs):
        p = paragraphs[i]

        # 连续对话行
        if p.startswith("“"):
            dialog_lines = [p]
            i += 1
            while i < len(paragraphs) and paragraphs[i].startswith("“"):
                dialog_lines.append(paragraphs[i])
                i += 1

            block_text = "\n\n".join(dialog_lines)
            blocks.append({
                "type": "dialogue_block",
                "text": block_text,
                "char_len": char_len(block_text)
            })
        else:
            blocks.append({
                "type": "normal",
                "text": p,
                "char_len": char_len(p)
            })
            i += 1

    # ---------- 3. 按 Block 切 chunk ----------
    chunks = []
    current_blocks = []
    current_len = 0

    for idx, block in enumerate(blocks):
        b_len = block["char_len"]

        if not current_blocks:
            current_blocks.append(block)
            current_len = b_len
            continue

        new_len = current_len + b_len

        # 是否邻接对话块（前或后）
        prev_is_dialogue = current_blocks[-1]["type"] == "dialogue_block"
        curr_is_dialogue = block["type"] == "dialogue_block"

        # ---- 情况 1：未到 target ----
        if new_len < target_len:
            current_blocks.append(block)
            current_len = new_len
            continue

        # ---- 情况 2：可切，但不能破坏对话结构 ----
        if min_len <= current_len <= max_len:
            if not prev_is_dialogue and not curr_is_dialogue:
                chunks.append(
                    "\n\n".join(b["text"] for b in current_blocks)
                )
                current_blocks = [block]
                current_len = b_len
                continue

        # ---- 情况 3：超过 max，仍然不能拆对话块 ----
        if new_len > max_len:
            # 如果当前或下一个是对话块，强行一起走
            if prev_is_dialogue or curr_is_dialogue:
                current_blocks.append(block)
                current_len = new_len
            else:
                chunks.append(
                    "\n\n".join(b["text"] for b in current_blocks)
                )
                current_blocks = [block]
                current_len = b_len
            continue

        # 默认继续累积
        current_blocks.append(block)
        current_len = new_len

    # ---------- 4. 收尾 ----------
    if current_blocks:
        joined = "\n\n".join(b["text"] for b in current_blocks)
        if char_len(joined) >= min_len or not chunks:
            chunks.append(joined)
        else:
            chunks[-1] += "\n\n" + joined

    return chunks


def chunk_one_file(
    path: Path,
    min_len: int = 400,
    target_len: int = 600,
    max_len: int = 800,
) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    chunks = split_chapter_to_chunks(
        text, min_len=min_len, target_len=target_len, max_len=max_len
    )

    return {
        "file": path.name,
        "chunks": [{"id": i, "text": ck.strip()} for i, ck in enumerate(chunks, 1)],
    }


def write_readme(total_files: int, min_len: int, target_len: int, max_len: int) -> None:
    README_FILE.write_text(
        "\n".join(
            [
                "# chunks_by_chapter",
                "",
                f"- 源目录：{INPUT_DIR}",
                f"- 输出：{OUTPUT_JSON.name}（单个 JSON）",
                f"- chunk 参数：min_len={min_len}, target_len={target_len}, max_len={max_len}",
                f"- 覆盖章节数：{total_files}",
                "",
                "## JSON 结构",
                "```json",
                '{',
                '  "source_dir": "<原始章节目录>",',
                '  "chunk_params": { "min_len": 400, "target_len": 600, "max_len": 800 },',
                '  "items": [',
                '    {',
                '      "file": "第1章魔法少女与妖怪.txt",',
                '      "chunks": [',
                '        { "id": 1, "text": "..." },',
                '        { "id": 2, "text": "..." }',
                '      ]',
                '    }',
                '  ]',
                '}',
                "```",
                "",
                "每个章节的所有 chunk 都存入同一个 JSON 文件，方便后续处理。",
            ]
        ),
        encoding="utf-8",
    )


def main():
    min_len = 400
    target_len = 600
    max_len = 800

    files = sorted(p for p in INPUT_DIR.glob("*.txt") if p.is_file())
    if not files:
        print("no txt files found")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    items = []
    for f in files:
        item = chunk_one_file(
            f, min_len=min_len, target_len=target_len, max_len=max_len
        )
        items.append(item)

    payload = {
        "source_dir": str(INPUT_DIR),
        "chunk_params": {
            "min_len": min_len,
            "target_len": target_len,
            "max_len": max_len,
        },
        "items": items,
    }

    OUTPUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    write_readme(total_files=len(items), min_len=min_len, target_len=target_len, max_len=max_len)

    print(f"处理完成：{len(items)} 个章节，已写入 {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
