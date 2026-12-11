# Task 4A：AgentArts HTTP 调用准备

## 实际接口

分支 `feat/agentarts-integration` 从 `f19d18a` 建立。本阶段复用现有 `POST /api/search/ask/simple`，不新增适配层，也不改变科研分析逻辑。隔离开发实例的本机地址为 `http://127.0.0.1:5056/api/search/ask/simple`；`127.0.0.1` 只能供本机测试，华为云 AgentArts 无法直接访问。

请求头：`Content-Type: application/json`、`Accept: application/json`、`Authorization: Bearer <OPEN_NOTEBOOK_PASSWORD>`。API 的全局中间件读取 `OPEN_NOTEBOOK_PASSWORD`（或 Docker secret 文件）并以常量时间比较 Bearer 凭据。未配置密码时原项目会关闭鉴权，因此部署时必须设置非空强密码。现有 Bearer 共享凭据足以供 HTTP 节点调用；它是全局 API 密码，没有单独的 AgentArts 范围权限。开发实例的密码保留在 Git 忽略的 `.env.dev`，本文及提交均不含凭据。

请求 JSON 字段：

| 字段 | 要求 | 说明 |
| --- | --- | --- |
| `mode` | compare 或 survey | 省略时为普通 ask |
| `question` | 必填字符串 | compare 的分析要求；survey 可填“生成科研调研报告” |
| `notebook_id` | 必填于这两种模式 | 必须指向一个含 2–6 篇 Source 的 Notebook；也可用只含一个 ID 的 `notebook_ids` |
| `topic` | survey 可选 | 不填时系统依据论文标题概括主题 |
| `strategy_model` | 必填 Model ID | 原 Ask 接口要求；compare/survey 当前不会用它执行策略检索 |
| `answer_model` | 必填 Model ID | 逐篇证据提取所用模型 |
| `final_answer_model` | 必填 Model ID | 原 Ask 接口要求；compare/survey 报告由已核验字段构造 |

`notebook_id` 与 `notebook_ids` 合并后，在 compare/survey 中必须恰好指向一个 Notebook。当前接口仍要求三个 Model ID 都存在，即使本次模式只调用 `answer_model`。错误输入由现有 API 返回 HTTP 4xx；模型或服务故障可能返回 HTTP 5xx。

请求示例（AgentArts HTTP 节点使用同一 JSON；将占位值替换为部署实例的 ID）：

```json
{
  "mode": "compare",
  "question": "比较所选论文的研究问题、方法、实验与结果",
  "notebook_id": "notebook:<ID>",
  "strategy_model": "model:<ID>",
  "answer_model": "model:<ID>",
  "final_answer_model": "model:<ID>"
}
```

survey 将 `mode` 改为 `"survey"`，并可增加 `"topic": "离线黑盒优化"`。成功响应是一次性 `application/json`，结构为 `{"answer":"<Markdown 报告，含 [source:id]>","question":"<原问题>"}`。`answer` 含 Markdown 对比表、Source 引用及 chunk ID；不返回单独的结构化字段对象。需要逐字段 JSON 时，当前 `/simple` 不直接提供。

本地调用示例（先在当前 PowerShell 会话中通过安全方式设置 `$env:OPEN_NOTEBOOK_PASSWORD`，不要把密码写进脚本或提交）：

```powershell
$body = @{
  mode = 'survey'
  question = '生成科研调研报告'
  topic = '离线黑盒优化'
  notebook_id = 'notebook:<ID>'
  strategy_model = 'model:<ID>'
  answer_model = 'model:<ID>'
  final_answer_model = 'model:<ID>'
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:5056/api/search/ask/simple' `
  -Headers @{ Authorization = "Bearer $env:OPEN_NOTEBOOK_PASSWORD"; Accept = 'application/json' } `
  -ContentType 'application/json' -Body $body -TimeoutSec 60
```

把 `mode` 改为 `compare` 并移除 `topic` 即为对比请求。测试时从发送 HTTP 请求到收到完整响应计时；客户端超时应单独记录，不能记作成功耗时。可用不带鉴权头的 POST 验证返回 HTTP 401。

## AgentArts HTTP 节点

配置 `POST`、HTTPS 公网 API URL（路径仅 `/api/search/ask/simple`）、上述两个 JSON 请求头和 Bearer 鉴权头；Bearer 值应由 AgentArts 的密钥/凭据配置注入，不写进工作流源码。请求体按上例填 Notebook、模型 ID 和 `mode`，将响应 JSON 的 `answer` 映射到后续报告展示节点。节点需接收非流式 JSON；`/api/search/ask` 是 SSE 流式接口，不适合此节点。HTTP 节点的 50 秒超时适用于**整个模型分析请求**，不是单篇模型调用。

## 实测与 50 秒限制

在 `docker-compose.dev.yml` 隔离实例中，使用已存在的 COMs、BONET Notebook 和本地 `qwen3:8b`，分别向真实 HTTP `/simple` 接口发起认证请求。计时覆盖鉴权、数据库读取、两次逐篇模型调用和 JSON 返回；测试没有重复导入 PDF。实测结果记录如下：

| 模式 | HTTP 状态 | 耗时 | 结果 |
| --- | ---: | ---: | --- |
| compare | 无响应 | >900 秒 | 客户端在 900 秒超时；API 日志显示已进入第二篇模型调用，但未返回 JSON |
| survey | 无响应 | >60.05 秒 | 独立请求在 60.05 秒触发客户端超时，未返回 JSON |

无鉴权请求实测返回 HTTP **401**。两次认证请求均超过 50 秒，当前本地模型配置的同步接口**不能直接接入** AgentArts 50 秒 HTTP 节点。compare 在客户端超时前未完成，因此没有成功响应的实测总耗时；survey 同理。代码确认成功时由 FastAPI 返回 `AskResponse` JSON，但本次真实论文 HTTP 测试没有拿到成功响应，不能声称响应体已在本轮验证。Task 3/3.5 已通过图调用与测试验证报告内容；本轮测的是 HTTP 节点的时限。

主要耗时来自本地模型对每篇长论文的串行提取；compare 和 survey 共用相同提取流程。最小优先措施是在相同两篇论文上配置更快的模型，按本文相同方法复测；若仍超时，下一阶段再增加提交任务后返回 job ID、通过短 HTTP 轮询取得最终 JSON 的小型异步适配层。仅提高 HTTP 节点超时或给现有同步接口加 API Key 均不能解决 50 秒执行限制。本阶段不实现该适配层。

测试结束并发生会话中断后，Docker Desktop Linux 引擎的本机连接消失，`com.docker.service` 显示为 Stopped；本会话尝试启动服务但缺少所需系统权限。开发 API 当前是否可用无法复核。恢复测试环境时需由本机用户启动 Docker Desktop，再执行 `docker compose -f docker-compose.dev.yml --env-file .env.dev ps`；正式 `open-notebook-runtime` 的配置与数据未修改。

## 后续部署

保留数据库在内部网络，不对公网暴露 SurrealDB 或 Web UI。API 经 HTTPS 反向代理，仅开放必要的 `/api/search/ask/simple` 路径，并以环境变量或密钥管理服务提供 `OPEN_NOTEBOOK_PASSWORD`。AgentArts 需访问可路由的 HTTPS 域名，当前本机 `127.0.0.1:5056` 不能直接使用。部署前先用拟采用的模型和目标论文数量复测 50 秒限制，再决定同步调用或异步任务方案。
