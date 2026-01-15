from pathlib import Path
import statistics

root = Path('your_path/chapters_filtered')
paths = sorted(root.glob('*.txt'))
if not paths:
    print('no txt files found')
    raise SystemExit

line_counts = []
char_counts = []
for p in paths:
    text = p.read_text(encoding='utf-8', errors='ignore')
    line_counts.append(len(text.splitlines()))
    char_counts.append(len(text.replace('\n', '')))

def summary(arr):
    return min(arr), max(arr), round(statistics.mean(arr), 2)

l_min, l_max, l_avg = summary(line_counts)
c_min, c_max, c_avg = summary(char_counts)

print(f'文件数: {len(paths)}')
print(f'行数  最少 {l_min}  最多 {l_max}  均值 {l_avg}')
print(f'字数  最少 {c_min}  最多 {c_max}  均值 {c_avg}')