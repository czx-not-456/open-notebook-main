# Task 4A.1：模型更换与 AgentArts HTTP 性能验证

## 环境与模型

从 `feat/agentarts-integration` 的 `52a4911` 继续，仅使用 `docker-compose.dev.yml` 隔离开发实例；正式 `open-notebook-runtime` 的配置和数据未修改，科研分析代码未修改。Docker 引擎可连接，但开发 Compose 栈起初未运行，已启动现有栈。开发 API 为 `http://127.0.0.1:5056/api/search/ask/simple`，仅绑定本机。

通过带 Bearer 鉴权的 `GET /api/models` 查询，开发数据库中只有以下模型：

| Model ID | 名称 | Provider | 类型 |
| --- | --- | --- | --- |
| `model:11i54a37xretkniagj9v` | `qwen3:4b` | Ollama | language |
| `model:79hvp7ducw01fh2q5sye` | `qwen3:8b` | Ollama | language |
| `model:3x9pue5nwo0jij1l2aro` | `all-minilm` | Ollama | embedding |

**DeepSeek V4 Flash 未在该开发实例中配置**，因此无法在不新增模型凭据的前提下实测它。本轮选择已有的较小语言模型 `qwen3:4b`；三个必填模型参数均使用其 Model ID。初次 HTTP 调用因本机 Ollama 服务未运行，compare/survey 均返回 HTTP 502（分别耗时 1.39 秒、0.48 秒）。启动已安装的 Ollama 服务并确认 `qwen3:4b` 已安装后，重新进行以下正式计时；502 不计入性能结论。

## 真实 HTTP 测试

Notebook：`notebook:o588emqryois6kur9509`，包含已导入的 COMs (`source:p3xjwzxfeafhn0b8va5x`) 与 BONET (`source:9gw6dg3rn73d7eay81ky`)。请求使用 `POST /api/search/ask/simple`、`Authorization: Bearer <开发实例密码>`、JSON 请求体；`mode` 分别为 `compare`、`survey`，survey 增加 `topic: 离线黑盒优化`。无重复导入，客户端从发送请求到完整 JSON 响应计时，并设置 180 秒上限。具体请求字段和鉴权见 `TASK4_SETUP.md`。

| 模式 | 本轮模型 | 完整请求耗时 | HTTP 状态码 | 实际响应 |
| --- | --- | ---: | --- | --- |
| compare | `qwen3:4b` | >180.05 秒 | 无；客户端超时 | 未收到 JSON |
| survey | `qwen3:4b` | >180.10 秒 | 无；客户端超时 | 未收到 JSON |

API 日志显示实际调用了 `qwen3:4b`，且 compare 在超时附近进入第二篇论文的模型调用。survey 测试在 compare 客户端超时后启动，服务器仍可能短暂处理前一个请求，因此 survey 计时可能受到资源竞争影响；但两项均远超 40/50 秒目标。测试后已重启隔离开发 API，清理超时请求。

**验收未通过。** 两种模式均没有在 40 秒内返回完整 JSON，也没有在 50 秒内完成。因本轮没有取得成功响应，无法对 `qwen3:4b` 的报告正文、`[source:id]`、chunk ID 或逐字段核验结果做实际响应检查；不能把 Task 3.5 的旧模型结果当成本轮响应。现有代码会在成功时通过 `AskResponse` 返回 `answer` 和 `question`，但本轮性能测试没有验证这一成功路径。

主要瓶颈是当前同步接口对两篇长论文逐篇调用本地模型，等待全部完成后才返回。根据任务要求，**本阶段不再尝试同步调用优化**，也不修改分析逻辑或引入其他模型配置。

## 最小异步任务接口设计（待确认，未实现）

保留现有 Ask 图与 `AskRequest`，仅在 API 层增加两个入口：

1. `POST /api/research/jobs`：沿用 Bearer 鉴权及 compare/survey 请求体，校验 Notebook 和模型后立即返回 HTTP 202、不可预测的 `job_id` 与 `status: queued`。
2. `GET /api/research/jobs/{job_id}`：沿用 Bearer 鉴权，返回 `queued/running/completed/failed`；完成时返回现有 `AskResponse` 形式的 `answer`、`question`，保留 Markdown、Source 引用和 chunk ID。

后台任务直接调用现有 Ask 图，不重写逐篇分析。任务状态和最终 JSON 可存于**现有 SurrealDB**，不新增数据库；设定过期时间，并对失败与服务重启后的中断任务返回明确状态。AgentArts 先用一个 HTTP 节点提交，再由后续节点按间隔轮询，每次 HTTP 请求均在 50 秒内结束。此设计仍需核对 AgentArts 工作流总时长和轮询能力；本阶段没有开发或部署它。

## 复测前提

若之后能在隔离开发实例中配置 DeepSeek V4 Flash 或其他快速模型，应继续使用同一 Notebook、真实 `/simple` HTTP 请求分别复测 compare/survey。只有两次均在 40 秒内返回 HTTP 200、完整 JSON，并检查报告中的两篇 Source 引用与核验字段后，才能宣布同步接口符合验收标准。任何模型密钥只放在本地环境或密钥管理服务，不写入代码或 Git。
