# 逐字段证据与归属校验（任务三点五）

## 范围与运行

从 `feat/research-survey-mvp` 的 `0f6f646` 创建独立分支 `feat/field-evidence-verification`。继续使用 Task 2 的隔离开发容器及 COMs、BONET 两篇已导入的完整 PDF；正式目录 `open-notebook-runtime` 未改动。启动与本地模型设置见 `TASK2_SETUP.md`、`TASK3_SETUP.md`。MIT License 保留。

## 实现

`open_notebook/graphs/ask.py` 的单篇提取改为六个对象字段：`research_problem`、`method`、`contribution`、`experiment`、`result`、`limitation`。每个候选字段包含 `value`、原文 `evidence`、`source_id`、`chunk_id`、`verified`。模型只能提出候选；后端独立决定 `verified`。

长论文沿用 Source 的 `source_embedding` 分块；选段保留数据库中的真实 chunk ID。若首个索引分块与正文起始一致，直接使用整个首分块作为开头证据，避免截断摘要末尾，也不重复选择同一个分块。其他角色仍从既有分块选取，并对各角色控制片段长度。正文前后补充片段及未嵌入文献使用带 Source ID 的稳定合成片段 ID（如 `source:…#opening`、`#tail`、`#full_text`），不是数据库记录 ID。短文献读取全文。逐篇模型调用使用确定性采样；后端以 Source ID 和原文短句重新定位 chunk，模型给出的 chunk ID 仅作为候选，不直接信任。模型若只返回当前 Source 的裸记录键，后端将其规范化为完整 `source:id`；其他记录键仍拒绝。通常要求短句在允许的片段中逐字出现；针对双栏 PDF OCR 将另一栏插进句子的情况，要求同一 chunk 中至少两个按顺序出现的精确文字锚点。短句附近出现“Other methods / prior work / baseline”等明显他作标记（含 OCR 去空格形式）、候选数字不在匹配到的原文中，或片段明显被另一栏的括号内容打断，均予以拒绝。多条证据候选按顺序核验，采用首条合格片段。归属不清或证据不足一律返回 `verified=false` 和“未在文献中报告”。被接受字段的 `value` 改用匹配到的**原文短句**，不把模型的改写直接当作核验事实。

compare 和 survey 从这些已过滤的字段构造表格及段落；报告末尾列出每项已接受事实的原文短句、`[source:id]` 和 chunk ID。未通过校验的模型候选不会进入最终事实段落。综合分析与未来方向仍单独标明为系统推断。普通 Ask 图路径与 API 请求形状保持不变；compare/survey 仍用现有 `/api/search/ask/simple` 或 SSE 接口。

## 本次修改文件

| 文件 | 原因 |
| --- | --- |
| `open_notebook/graphs/ask.py` | 六字段候选、Source/chunk 绑定、归属和数值校验、只消费 verified 字段的报告 |
| `prompts/ask/comparison_source.jinja` | 要求字段附原文逐字短句与实际 chunk ID |
| `tests/test_ask_graph.py` | 相关工作误归属、实验原文通过、虚构数字和报告过滤测试 |
| `CHANGELOG.md`、本文件、真实论文核验结果 | 变更记录与复核依据 |

## 验证与限制

运行后端全套测试：

```powershell
cd .\open-notebook-main
docker compose -f docker-compose.dev.yml --env-file .env.dev exec -T open_notebook /app/.venv/bin/python -m pytest /app/tests -q --disable-warnings
uvx ruff check open_notebook/graphs/ask.py tests/test_ask_graph.py
uvx ruff format --check open_notebook/graphs/ask.py tests/test_ask_graph.py
```

真实论文逐字段结果和报告样例见 `TASK3_5_REAL_PAPER_RESULT.md`、`TASK3_5_VERIFIED_FIELDS.json`、`TASK3_5_REAL_COMPARISON.md` 与 `TASK3_5_REAL_SURVEY.md`。本次校验对归属采取保守规则，因此可能把真实事实也标为缺失；原文 PDF 的双栏解析、选段遗漏与未显式标记的他作介绍仍可能造成漏检。`verified=true` 表示通过上述程序性条件，并不等于已由人工完成学术事实审稿。

本次后端全套测试为 **1335 项通过**（3 项环境警告），Ruff lint 与格式检查通过。前端和 API 的模式与请求字段未修改。
