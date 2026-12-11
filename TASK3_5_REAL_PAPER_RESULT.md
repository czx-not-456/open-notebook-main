# COMs / BONET 逐字段证据核验

## 测试环境与文献

在 `docker-compose.dev.yml` 隔离开发实例中，使用已有 Notebook `notebook:o588emqryois6kur9509` 和本地 `qwen3:8b`，未重新导入 PDF，未接触 `open-notebook-runtime`。模型每篇调用一次，compare 与 survey 共用同一份逐篇提取结果；两种 Markdown 输出由这份结果生成。

| 文献 | Source ID | 解析正文长度 |
| --- | --- | ---: |
| BONET, *Generative Pretraining for Black-Box Optimization* | `source:9gw6dg3rn73d7eay81ky` | 70,763 字符 |
| COMs, *Conservative Objective Models for Effective Offline Model-Based Optimization* | `source:p3xjwzxfeafhn0b8va5x` | 50,522 字符 |

完整的逐字段对象见 [TASK3_5_VERIFIED_FIELDS.json](TASK3_5_VERIFIED_FIELDS.json)；实际输出见 [文献对比](TASK3_5_REAL_COMPARISON.md) 与 [科研调研报告](TASK3_5_REAL_SURVEY.md)。

## 逐字段结果

| 字段 | BONET | COMs |
| --- | --- | --- |
| research_problem | 已核验，`source_embedding:2hdkb83h0v9qy38m8xy2` | 已核验，`source_embedding:lkd0ph450wudcq7wcelg` |
| method | 已核验，`source_embedding:2hdkb83h0v9qy38m8xy2` | 已核验，`source_embedding:lkd0ph450wudcq7wcelg` |
| contribution | 未在文献中报告（候选证据受双栏串行干扰） | 未在文献中报告（候选证据不足） |
| experiment | 已核验，`source_embedding:qh1ksrpll2g8bgtucvq9` | 已核验，`source_embedding:13auzvncbo1vdqnixgz0` |
| result | 已核验，`source_embedding:r8oo3pi1wdp1vq7sg93c` | 已核验，`source_embedding:cxp9yqxgcse2n0tt264k` |
| limitation | 未在文献中报告（候选混入他作描述） | 未在文献中报告（候选实际为正面实验结果） |

共 **8/12** 个字段通过程序性校验。所有 8 个字段的 `source_id` 与当前论文一致，`chunk_id` 均属于对应 Source 的现有选段，`evidence` 均为该 chunk 中的原文子串。两份输出的 `[source:id]` 集合恰好是上表两篇文献，没有额外 ID；对比表及“综合分析”标记均存在。

## 关键误归属复核

BONET 的模型候选 `method.value` 曾把梯度上升与自回归模型写在一起。其可匹配的自有方法证据是开头 chunk 中的 `wetrainanautoregressivem` 和 `toriesderivedfromanoffli` 等片段；报告只使用重新绑定的原文片段，没有采用候选改写。`gradient ascent` 不出现在 BONET 最终方法字段，也不出现在两份最终报告中。BONET 候选贡献中的 `WeproposeBONET,agenward)model...` 显示明显的双栏串行，已拒绝。

COMs 的实验字段命中 `source_embedding:13auzvncbo1vdqnixgz0` 中关于连续离线 MBO 任务比较评估的片段，解决了此前实验信息整项缺失的问题。COMs 候选局限实际说的是方法对预算变化的韧性，不能当作局限；该字段已标记缺失。

## 回归与限制

后端全套测试 **1335 项通过**（含“正面结果不得归为局限”用例）；普通 Ask 的路径和 API 请求结构未改，compare/survey 的真实双论文提取与报告生成通过。Ruff lint 与格式检查通过。

当前 PDF 双栏 OCR 会把两栏文字交织，使部分通过校验的字段仍表现为断裂原文片段，报告可读性有限。`verified=true` 仅表示通过 Source、chunk、原文匹配及保守归属规则，不代表学术事实已由人工审稿。对贡献、局限等缺失字段，应回到 PDF 原文人工复核；“未在文献中报告”在这里表示当前选段没有足够可核验证据，并不证明整篇论文不存在相关信息。
