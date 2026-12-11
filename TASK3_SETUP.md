# 长论文覆盖与科研调研报告 MVP（任务三）

## 分支和运行环境

从 Task 2 提交 `b8f4646` 创建 `feat/research-survey-mvp`。沿用 `docker-compose.dev.yml` 的隔离数据库和 API `127.0.0.1:5056`，前端开发服务器为 `127.0.0.1:8503`。原版 `open-notebook-runtime` 未改动，仍可作为回退环境；MIT License 保留。启动和模型配置参见 `TASK2_SETUP.md`。

## 长论文处理

短于 6,500 字符的 Source 使用完整正文。长论文先从其 `source_embedding` 表按 Source ID 查询**已有分块**，再按研究问题、方法、实验、结果和局限性五组关键词选择不同分块，并加入正文开头和结尾。选段去重后送入 Task 2 的单篇 JSON 提取流程，模型输入正文预算约 6,500 字符。未建立 Embedding 的长 Source 回退到 Open Notebook 自带的 `chunk_text()` 分块，仍按相同规则选段。未增加数据库或新的 RAG 服务。

此机制保证会考虑多个区域，不能保证找到论文的所有重要句子。PDF 文字抽取中可能有断词，关键词命中率会下降。报告会提示长文只分析选段；“未在文献中报告”实际表示所选证据中未找到，须复核完整原文。Source 引用仍不含页码。

本地模型可能输出无法解析的 JSON；此时只对该篇文献用更短的跨章节选段重试一次，仍失败则明确标记该篇提取失败。模型输出的实验数字必须逐项出现在送入该次模型的选段中，否则整项标为“未在文献中报告”。这能拦截无依据数字，但无法证明其他非数字叙述准确，仍需人工核对原文。

**已发现的问题：**真实 BONET 对比中，模型把论文对其他方法的“gradient ascent”描述归到 BONET 本身；COMs 的实验字段有遗漏。这说明当前 Source 级引用和数值过滤不足以保证逐句事实准确。两份实测输出已醒目标注为待核验示例，不应直接用于参赛报告的科研事实部分。后续需增加逐字段原文证据片段及归属校验；这超出本次最小改动范围。

## 调研报告模式

原 Ask 请求增加 `mode: "survey"` 和可选 `topic`。它与 compare 共用同一个 Notebook 的逐篇结构化提取结果，在同一次请求内不重复调用每篇论文的模型。报告包含研究主题、问题、代表性研究、方法比较、技术脉络、对比表、局限、潜在方向和总结。论文事实逐条附真实 `[source:id]`；系统归纳与未来建议明确分区，缺失字段保留缺失标记。若未填写主题，标题会明确标记为“系统根据所选文献标题生成的主题概括”。

前端复用 Ask 页面：在 Ask、文献对比、科研调研报告三种模式间切换；选择一个含 2–6 篇 Source 的 Notebook；输入框在 survey 模式下作为可选主题；结果继续显示 Markdown 并可保存为笔记。其他语言新增标签目前为英文，简体与繁体中文已翻译。

## API 示例

`POST http://127.0.0.1:5056/api/search/ask/simple` 返回 JSON 的 `answer`（Markdown）；`POST /api/search/ask` 返回原有 SSE 事件。使用 `Authorization: Bearer <开发实例密码>`，密码只保存在被 Git 忽略的 `.env.dev`。

```json
{
  "mode": "survey",
  "question": "生成科研调研报告",
  "topic": "离线黑盒优化",
  "notebook_id": "notebook:<实际 ID>",
  "strategy_model": "model:<实际 ID>",
  "answer_model": "model:<实际 ID>",
  "final_answer_model": "model:<实际 ID>"
}
```

`topic` 可省略；当前 `question` 和三个模型 ID 仍按既有 Ask API 要求提供。`mode` 省略为普通 Ask；`mode: "compare"` 沿用 Task 2。后续 AgentArts 最简方案是从其 HTTP 节点调用这个 `/simple` 端点，传 Notebook 与模型 ID、可选主题，由服务端保管认证信息；本任务未实现任何 AgentArts 代码。

## 验证

在开发数据库中建立独立 Notebook，导入已有 PDF **Conservative Objective Models for Effective Offline Model-Based Optimization (COMs)** 与 **Generative Pretraining for Black-Box Optimization (BONET)**。Source ID 分别为 `source:p3xjwzxfeafhn0b8va5x` 与 `source:9gw6dg3rn73d7eay81ky`。提取正文长度分别为 50,522 与 70,763 字符。跨章节选段的位置和实际输出见 `real-paper-comparison-test-result.md`；调研报告示例见 `real-paper-survey-example.md`。

后端全套测试：`docker compose -f docker-compose.dev.yml --env-file .env.dev exec -T open_notebook /app/.venv/bin/python -m pytest /app/tests -q --disable-warnings`；前端：在 `frontend` 中执行 `npm run test`、`npm run lint -- --quiet`、`npm run build`；Python 格式：`uvx ruff check ...` 与 `uvx ruff format --check ...`。开发容器安装 pytest 方法见 Task 2 文档。

本次后端全套测试 1324 项通过；前端 Ask 与多语言测试 33 项通过；前端构建、lint（0 错误）和 Python lint 通过。真实论文测试使用开发实例中新登记的本机 `qwen3:8b`，不改变正式环境模型。

普通 Ask 在开发 API 上省略 `mode` 后实时返回 HTTP 200，答案仍引用原测试 Source；真实论文 compare 与 survey 均返回 HTTP 200 和双论文 Source 引用。**科研事实核验仍未通过**，见上文已知问题及两份实测输出。

## 修改文件

| 文件 | 原因 |
| --- | --- |
| `open_notebook/graphs/ask.py` | 按 Source 选取长文跨章节证据；复用逐篇提取生成 survey |
| `prompts/ask/comparison_source.jinja` | 明确模型看到的是选段 |
| `api/models.py`、`api/routers/search.py` | survey 模式、可选主题及 SSE/JSON 输出 |
| `frontend/src/app/(dashboard)/search/page.tsx`、`frontend/src/lib/hooks/use-ask.ts`、`frontend/src/lib/types/search.ts` | Ask 页选择 survey 并传递主题 |
| `frontend/src/lib/locales/*/index.ts` | 新增 UI 文案 |
| `tests/test_ask_graph.py`、`tests/test_comparison_stream.py` | 后半部分选段、引用、survey 和 SSE 回归 |
| `CHANGELOG.md`、本文件、两份实测输出 | 变更记录与可复核结果 |
