import os
import re
from pathlib import Path
from collections import defaultdict

# ========= 配置 =========
INPUT_FILE = "你的真名已经被我识破了.txt"
OUTPUT_DIR = "chapters_raw"
FILTERED_DIR = "chapters_filtered"

MIN_CHARS = 300   # 过短章节阈值（你可以调）

# =======================

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(FILTERED_DIR, exist_ok=True)


def normalize_line(line: str) -> str:
    """去除全角空格"""
    return line.replace("　", "").strip()


CHINESE_DIGITS = {
    "零": 0,
    "〇": 0,
    "○": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}

CHINESE_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10_000, "亿": 100_000_000}


def chinese_num_to_int(num_str: str) -> int | None:
    """
    将中文数字（可包含零/十/百/千/万/亿）转为整数。
    若无法解析则返回 None。
    """
    # 若本身是阿拉伯数字直接转换
    if re.fullmatch(r"\d+", num_str):
        try:
            return int(num_str)
        except ValueError:
            return None

    # 处理中文数字
    total = 0
    section = 0
    number = 0
    for ch in num_str:
        if ch in CHINESE_DIGITS:
            number = CHINESE_DIGITS[ch]
        elif ch in CHINESE_UNITS:
            unit = CHINESE_UNITS[ch]
            if unit == 10 and number == 0:
                # “十” 视为“一十”
                number = 1
            section += number * unit
            number = 0
            if unit >= 10_000:
                total += section
                section = 0
        else:
            return None
    return total + section + number if (section or number or total) else None


def normalize_chapter_title(title: str) -> str:
    """
    将章节标题中的中文数字转换为阿拉伯数字，保持其余部分不变。
    例如：第二百八十五章 阴暗 -> 第285章 阴暗
    """
    m = re.match(r"第([0-9零〇○一二两三四五六七八九十百千万亿]+)章(.*)", normalize_line(title))
    if not m:
        return normalize_line(title)
    num_raw = m.group(1)
    suffix = m.group(2).strip()
    num = chinese_num_to_int(num_raw)
    if num is None:
        return normalize_line(title)
    new_title = f"第{num}章"
    if suffix:
        new_title += suffix
    return new_title


def split_by_chapter(text: str):
    """
    按“第X章”硬切，支持阿拉伯数字与中文数字
    返回 [(chapter_title, chapter_text)]
    """
    # 覆盖“第248章”及“第二百八十五章”这类写法，只在行首匹配
    # 并显式忽略“第一章”“第1章”这类标题，以防正文中提及被误切
    pattern = re.compile(
        r"(?m)^\s*(第([0-9零〇○一二两三四五六七八九十百千万亿]+)章[^\n]*)"
    )

    def is_first_chapter(num_str: str) -> bool:
        return num_str in {"一"}

    results = []
    last_title = None
    last_pos = 0

    for match in pattern.finditer(text):
        title_raw = normalize_line(match.group(1))
        num_str = match.group(2)

        if is_first_chapter(num_str):
            # 不作为切分点，继续向后找
            continue

        if last_title is None:
            last_title = title_raw
            last_pos = match.end()
            continue

        content = text[last_pos : match.start()]
        results.append((last_title, content))

        last_title = title_raw
        last_pos = match.end()

    if last_title is not None:
        results.append((last_title, text[last_pos:]))

    return results


def remove_duplicate_titles(title: str, content: str):
    """
    删除正文开头重复出现的章节名
    """
    lines = content.splitlines()
    cleaned = []

    for line in lines:
        line_n = normalize_line(line)
        if line_n == title:
            continue
        cleaned.append(line)

    return "\n".join(cleaned).strip()


def remove_leading_tabs(text: str) -> str:
    """
    去掉每行开头的制表符与全角空格
    """
    return "\n".join(line.lstrip("\t\u3000 ") for line in text.splitlines())

# ========= Step 1：按章切分 =========
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    raw_text = f.read()

chapters = split_by_chapter(raw_text)

name_counter = defaultdict(int)
saved_files = []

for title, content in chapters:
    norm_title = normalize_chapter_title(title)
    content = remove_duplicate_titles(title, content)
    content = remove_leading_tabs(content)

    safe_title = norm_title.replace("/", "_")
    name_counter[safe_title] += 1

    suffix = ""
    if name_counter[safe_title] > 1:
        suffix = f"__dup{name_counter[safe_title]}"

    filename = f"{safe_title}{suffix}.txt"
    path = Path(OUTPUT_DIR) / filename

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    saved_files.append(path)

print(f"第一次切分完成：{len(saved_files)} 个章节文件")


# ========= Step 2：规则过滤 + 重命名 =========
final_name_counter = defaultdict(int)

for file_path in saved_files:
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read().strip()

    if len(text) < MIN_CHARS:
        continue

    # 去掉 __dup 后缀
    clean_name = re.sub(r"__dup\d+", "", file_path.stem)
    final_name_counter[clean_name] += 1

    suffix = ""
    if final_name_counter[clean_name] > 1:
        suffix = f"_{final_name_counter[clean_name]}"

    final_filename = f"{clean_name}{suffix}.txt"
    final_path = Path(FILTERED_DIR) / final_filename

    with open(final_path, "w", encoding="utf-8") as f:
        f.write(text)

print(f"过滤完成：{len(os.listdir(FILTERED_DIR))} 个有效章节")
