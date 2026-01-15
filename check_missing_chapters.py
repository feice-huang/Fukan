from pathlib import Path
import re

# 目录：按文件名形如“第123章*.txt”提取章节号，找出缺失章节。
CHAPTER_DIR = Path("your_path/chapters_filtered")
CHAPTER_PATTERN = re.compile(r"第(\d+)章")


def main() -> None:
    chapters = {}
    for path in CHAPTER_DIR.glob("第*章*.txt"):
        match = CHAPTER_PATTERN.search(path.name)
        if not match:
            continue
        num = int(match.group(1))
        chapters.setdefault(num, []).append(path.name)

    if not chapters:
        print("未找到章节文件")
        return

    sorted_nums = sorted(chapters)
    start, end = sorted_nums[0], sorted_nums[-1]

    missing = [n for n in range(start, end + 1) if n not in chapters]
    dupes = {n: names for n, names in chapters.items() if len(names) > 1}

    print(f"章节范围：{start} - {end}")
    print(f"已存在章节数：{len(sorted_nums)}")

    if missing:
        print("缺失章节：", ", ".join(str(n) for n in missing))
    else:
        print("缺失章节：无")

    if dupes:
        print("重复章节：")
        for n, names in sorted(dupes.items()):
            print(f"  {n}: {', '.join(names)}")
    else:
        print("重复章节：无")


if __name__ == "__main__":
    main()

