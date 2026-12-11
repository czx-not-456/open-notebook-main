# AgentArts 科研知识库首批材料

本目录包含两篇真实论文的逐字段知识文件：

| 文件 | 论文 | Open Notebook Source ID |
| --- | --- | --- |
| `COMs_verified.md` | *Conservative Objective Models for Effective Offline Model-Based Optimization* | `source:p3xjwzxfeafhn0b8va5x` |
| `BONET_verified.md` | *Generative Pretraining for Black-Box Optimization* | `source:9gw6dg3rn73d7eay81ky` |

## 数据来源与使用边界

文件直接由项目根目录的 `TASK3_5_VERIFIED_FIELDS.json` 生成，核验背景见 `TASK3_5_REAL_PAPER_RESULT.md`。没有重新调用大模型，也没有从 PDF 补充作者、年份、实验数字或论文观点。

每篇依次包含基本信息、研究问题、核心方法、主要创新点、实验设计与结果、研究局限。每个字段保留 `verified` 状态、Source ID、chunk ID 和原文证据。**只有 `verified=true` 的字段可作为当前已核验事实。** `verified=false` 表示当前选段没有足够可核验的证据；知识文件明确保留缺失状态，不代表整篇论文必然未讨论该内容。

PDF 双栏 OCR 使部分原文片段断裂。文件中的“已核验字段值”可能是系统对多个原文片段的拼接，省略号不表示连续原文；“原文证据”文本块逐条保留 JSON 中的原始字符与换行，不能将拼接值当作论文完整原句。`verified=true` 是程序性 Source/chunk/片段核验，不等于人工审稿，也不提供 PDF 页码级定位。

## 导入 AgentArts

1. 在 AgentArts 中创建或选择科研知识库，将 `COMs_verified.md` 和 `BONET_verified.md` 作为两个独立 Markdown 文档上传。`README.md` 是使用说明，不作为论文事实导入。
2. 保留 Markdown 标题和字段元数据，使检索片段能够携带论文名、Source ID、chunk ID 与核验状态。导入后在知识库预览中检查这四项是否仍出现在相关片段中。
3. 在 AgentArts 的检索或提示词中要求：只引用 `verified=true` 的字段；引用时保留 `[source:id]` 对应的 Source ID 与 chunk ID；对 `verified=false` 字段回答“当前选段缺少可核验证据”。不得用模型常识补齐缺失字段。
4. 用 COMs 实验、BONET 方法和两篇论文的缺失字段各做一次检索抽查。若切分将状态与证据分开，应调整知识库切分设置或文档切分方式，再导入验证。

本目录只提供知识库导入材料，不包含 AgentArts 工作流、接口密钥或运行配置。
