# 多篇文献对比分析 MVP（任务二）

## 版本与隔离

- 源码副本：`open-notebook-main`，基于上游提交 `6590c0514ab57cfccad6b3a72ba63d6da474b164`（1.16.0）；功能分支 `feat/literature-comparison-mvp`。
- 任务一运行目录 `../open-notebook-runtime` 继续使用官方 `lfnovo/open_notebook:v1-latest` 镜像、原端口和原数据库。本任务未修改该目录。
- 本任务开发实例使用 `docker-compose.dev.yml`，独立的 SurrealDB 和 `dev_*_data` 目录，API 绑定本机 `5056`。后端使用官方镜像，并只读挂载本地后端源码与提示词；前端由宿主机 Next.js 开发服务器在 `8503` 提供。
- 保留上游 `LICENSE`（MIT）和版权声明。`.env.dev`、`frontend/.env.local` 与数据目录都由 Git 忽略。

## 实现

现有 Ask 的 `notebook_ids` 用于选择 Notebook，新增 `mode: "compare"`。普通 Ask 默认仍为 `mode: "ask"`。对比模式从该 Notebook 读取 2–6 篇已关联 Source 的正文，逐篇调用当前配置的回答模型，按固定 JSON 字段提取研究问题、方法、创新点、实验与结果、局限性。这样每篇文献都有一次分析机会，不依赖全局向量检索的 top-k 排序。

结果由后端生成 Markdown 对比表及分节报告，逐项附上真实的 `[source:id]`。没有文本依据时输出“未在文献中报告”；技术先后和继承关系缺乏日期或直接证据时明确声明无法判断。模型返回的伪造引用标记会被转义。对比模式复用原有 Ask 流式事件、结果组件与“保存到 Notebook”入口，未增加新页面或数据库。

每篇正文目前只发送开头 16,000 字符给模型，以限制本地模型耗时和上下文长度；正文被截断时，报告会标注范围。它适合演示与短文献，不保证覆盖长论文后半部分的实验或局限性。所有内容仍需回到原文复核，Source 级引用不能当作页码级证据。

## 启动

先确认 Docker Desktop、宿主机 Ollama 和任务一所述 `qwen3:4b` 模型可用。首次启动在 PowerShell 中执行：

```powershell
cd .\open-notebook-main
Copy-Item .env.dev.example .env.dev
# 在 .env.dev 中填入两个各自随机生成的值；不要提交该文件。
docker compose -f docker-compose.dev.yml --env-file .env.dev up -d --pull never
docker compose -f docker-compose.dev.yml --env-file .env.dev ps
curl.exe http://127.0.0.1:5056/health
```

在开发实例的 `http://127.0.0.1:5056/docs` 或前端 Manage → Models 中，按任务一的方法配置 Ollama 连接与聊天模型。开发数据库独立，不会自动复制任务一的模型配置或文献。嵌入模型只有普通 Ask 或向量检索需要；对比模式按 Source 正文读取。

前端依赖按项目 `frontend/package-lock.json` 安装。创建被忽略的 `frontend/.env.local`：

```text
API_URL=http://127.0.0.1:5056
INTERNAL_API_URL=http://127.0.0.1:5056
```

再启动前端：

```powershell
cd .\frontend
npm ci
npm run dev -- -p 8503
```

访问 `http://127.0.0.1:8503/search`，在 Ask 中选中**一个**含 2–6 篇文献的 Notebook，勾选“多篇文献对比”，输入研究主题或对比问题后提交。若本机已运行开发实例，不要重复导入测试文献。停止开发容器使用 `docker compose -f docker-compose.dev.yml --env-file .env.dev down`；不要加 `-v`，数据目录也会保留。

## API 与测试

现有 `POST /api/search/ask/simple` 返回 JSON，`POST /api/search/ask` 返回 SSE。请求示例（模型和 Notebook ID 请替换为开发实例中真实值）：

```json
{
  "question": "比较这些论文的研究问题、方法、实验结果和局限性",
  "mode": "compare",
  "notebook_ids": ["notebook:example"],
  "strategy_model": "model:example",
  "answer_model": "model:example",
  "final_answer_model": "model:example"
}
```

`mode` 可省略，此时沿用普通 Ask。API 密码通过 `Authorization: Bearer <本机密码>` 请求头发送，不写入脚本或仓库。对比响应的 `answer` 为 Markdown 文本。流式接口沿用 `answer`、`final_answer`、`complete` 事件。

验证命令：

```powershell
cd .\open-notebook-main
uvx ruff check api/models.py api/routers/search.py open_notebook/graphs/ask.py tests/test_ask_graph.py tests/test_comparison_stream.py
uvx ruff format --check api/models.py api/routers/search.py open_notebook/graphs/ask.py tests/test_ask_graph.py tests/test_comparison_stream.py
docker compose -f docker-compose.dev.yml --env-file .env.dev exec open_notebook /app/.venv/bin/python -m pytest /app/tests/test_ask_graph.py /app/tests/test_comparison_stream.py -q
cd .\frontend
npm run lint
npm run test -- src/lib/hooks/use-ask.test.tsx src/lib/locales/index.test.ts
npm run build
```

容器内若没有 pytest，先执行 `docker compose -f docker-compose.dev.yml --env-file .env.dev exec open_notebook uv pip install pytest pytest-asyncio`。这两个包已在上游 `pyproject.toml` 的开发依赖中；重建容器后可能需要重新安装。

本机实测：开发 API `/health` 为 `healthy`；两篇 Source 的对比返回 Markdown 表、分节分析、两篇各自的 `source:id`、缺失信息标记；两个 ID 均可经 `GET /api/sources/{id}` 定位。省略 `mode` 的单篇普通 Ask 正常回答并引用原 Source。开发前端 `/search` 返回 HTTP 200，构建通过。详见 [comparison-test-result.md](comparison-test-result.md)。测试材料是任务一 PDF 的文本副本和一篇明确标记为测试用途的合成短文，并非两篇真实科研论文；没有据此宣称科研结论准确性，也未验证前端点击或 PDF 页码定位。

本次回归：后端 17 项通过；前端 Ask 与多语言 32 项通过；Ruff 检查及格式检查通过；前端 lint 为 0 错误、52 条仓库现有警告；正式构建通过。

## 修改位置与下一步接口建议

| 位置 | 本次修改 |
| --- | --- |
| `api/models.py`、`api/routers/search.py` | Ask 请求增加模式；复用简单响应和 SSE 路由 |
| `open_notebook/graphs/ask.py`、`prompts/ask/comparison_source.jinja` | 逐篇提取，生成带来源的表格与报告 |
| `frontend/src/app/(dashboard)/search/page.tsx`、`frontend/src/lib/hooks/use-ask.ts`、`frontend/src/lib/types/search.ts` | Ask 页勾选对比模式并传给原有流式接口 |
| `frontend/src/lib/locales/*/index.ts` | 所有语言加入对比模式文案；非中文新增文案暂为英文 |
| `tests/test_ask_graph.py`、`tests/test_comparison_stream.py`、`frontend/src/lib/hooks/use-ask.test.tsx` | 逐篇提取、引用与流式请求的回归测试 |
| `docker-compose.dev.yml`、`.env.dev.example`、`.gitignore` | 独立开发环境和密钥排除 |
| `CHANGELOG.md`、本文件、`comparison-test-result.md` | 变更记录、运行说明和实测输出 |

后续 AgentArts 可先调用现有 `POST /api/search/ask/simple`，传 `mode: "compare"`、Notebook ID 和模型 ID，直接获得结构化 Markdown；需要过程输出时调用 SSE 版本。若要让 Open Notebook 主动调用 AgentArts，适配位置为 `api/routers/` 中的薄路由及 `open_notebook/ai/` 的模型或服务层，服务端管理密钥，不在浏览器保存华为云凭据。具体鉴权与请求字段须以届时 AgentArts 官方 API 文档为准；本任务未实现集成。
