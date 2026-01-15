# chunks_by_chapter

- 源目录：/data2/hfc/Fukan/chapters_filtered
- 输出：/data2/hfc/Fukan/chunks_by_chapter/chunks.json（单个 JSON）
- chunk 参数：min_len=400, target_len=600, max_len=800
- 覆盖章节数：280

## JSON 结构
```json
{
  "source_dir": "<原始章节目录>",
  "chunk_params": { "min_len": 400, "target_len": 600, "max_len": 800 },
  "items": [
    {
      "file": "第1章魔法少女与妖怪.txt",
      "chunks": [
        { "id": 1, "text": "..." },
        { "id": 2, "text": "..." }
      ]
    }
  ]
}
```

每个章节的所有 chunk 都存入同一个 JSON 文件，方便后续处理。