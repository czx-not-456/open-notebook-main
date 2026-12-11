# 真实论文对比验证记录

- 论文：COMs（`source:p3xjwzxfeafhn0b8va5x`，解析正文 50,522 字符）；BONET（`source:9gw6dg3rn73d7eay81ky`，解析正文 70,763 字符）。均为此前项目本地已有的完整 PDF，仅导入独立开发数据库。
- 覆盖：COMs 选段来自正文开头、约 26,189、35,893、38,371 字符处与结尾；BONET 来自开头、约 61,022、65,892、68,580 字符处与结尾。后半部分已进入模型输入，未发现只读取前缀的问题。
- 引用：下文两篇论文各出现 11 次 `[source:id]`；未找到的信息保留“未在文献中报告”。引用可定位 Source，不含页码。
- **事实核验未通过：**BONET 的“gradient ascent on the input space”出现在模型方法描述中，但原文该短语出现在其他方法的讨论附近，不能据此归为 BONET 的方法。下文保留 API 原始输出以展示缺陷；该句不得作为论文事实引用。COMs 的实验字段未能提取，属于明显遗漏。其他非数字叙述尚未逐句人工核实。
- 数值校验：早期一次模型输出了原文不存在的 `-6.231`，因此加入了数字与送入模型选段逐项匹配的保护；本记录来自加入保护后的请求。该保护无法消除方法归属错误。

以下为 API 原始对比输出（含上述已标记错误）：

## 文献横向对比

| 文献 | 研究问题 | 核心方法 | 创新点 | 实验设计与结果 | 局限性 |
| --- | --- | --- | --- | --- | --- |
| R12_BONET_Generative Pretraining for Black-Box Optimization [source:9gw6dg3rn73d7eay81ky] | Optimizing expensive black-box functions over high-dimensional spaces in the offline black-box optimization (BBO) setting, where an offline dataset is available but online function evaluations are limited. [source:9gw6dg3rn73d7eay81ky] | BONET, a generative model pre-trained on offline data to approximate the black-box function. It uses an autoregressive model trained on fixed-length trajectories from the offline dataset, enabling gradient ascent on the input space to find the optimal point. [source:9gw6dg3rn73d7eay81ky] | Proposing BONET as a novel framework for offline BBO, contrasting with prior methods that relied on iterative online solving. The innovation lies in leveraging generative pretraining to approximate the function directly from offline data. [source:9gw6dg3rn73d7eay81ky] | Compared BONET with active BayesOpt, showing superior performance on several tasks. Ablation studies on noise robustness showed performance drops with increasing noise, but BONET remained reasonably robust. Results included scores like 285.110 under 0% noise and 137.485 under 100% noise. BONET's proposed points were significantly larger than dataset maxima, indicating generalization. [source:9gw6dg3rn73d7eay81ky] | The method's practical performance was suboptimal due to the forward model generating sub-optimal points. Comparisons with active methods were deemed unfair as they used more queries than the budget allowed. Oracle-based improvements did not consistently enhance performance across all tasks. [source:9gw6dg3rn73d7eay81ky] |
| R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization [source:p3xjwzxfeafhn0b8va5x] | Solving data-driven model-based optimization (MBO) problems where the goal is to find a design input that maximizes an unknown objective function using only a static dataset of inputs and their corresponding objective values. [source:p3xjwzxfeafhn0b8va5x] | Training a neural network model of the objective function via supervised regression on training data, augmented with two additional loss terms: (1) maximizing predictions on training data and (2) minimizing predictions on adversarially generated designs to enforce conservative estimates. [source:p3xjwzxfeafhn0b8va5x] | Introducing two loss terms to explicitly enforce conservative predictions, mitigating overestimation errors caused by distributional shift and improving optimizer robustness against low-scoring or invalid inputs. [source:p3xjwzxfeafhn0b8va5x] | 未在文献中报告 [source:p3xjwzxfeafhn0b8va5x] | 未在文献中报告 [source:p3xjwzxfeafhn0b8va5x] |

## 研究方法的联系与区别

下列方法描述逐篇列出；相同术语不自动证明方法等价。

- R12_BONET_Generative Pretraining for Black-Box Optimization: BONET, a generative model pre-trained on offline data to approximate the black-box function. It uses an autoregressive model trained on fixed-length trajectories from the offline dataset, enabling gradient ascent on the input space to find the optimal point. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization: Training a neural network model of the objective function via supervised regression on training data, augmented with two additional loss terms: (1) maximizing predictions on training data and (2) minimizing predictions on adversarially generated designs to enforce conservative estimates. [source:p3xjwzxfeafhn0b8va5x]

## 技术发展脉络

仅凭当前提取字段无法可靠确定发表先后及技术继承关系；需核对原文日期和明确的引用关系。

## 各研究的优点与局限

创新点（原文提取）：

- R12_BONET_Generative Pretraining for Black-Box Optimization: Proposing BONET as a novel framework for offline BBO, contrasting with prior methods that relied on iterative online solving. The innovation lies in leveraging generative pretraining to approximate the function directly from offline data. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization: Introducing two loss terms to explicitly enforce conservative predictions, mitigating overestimation errors caused by distributional shift and improving optimizer robustness against low-scoring or invalid inputs. [source:p3xjwzxfeafhn0b8va5x]

局限性（原文提取）：

- R12_BONET_Generative Pretraining for Black-Box Optimization: The method's practical performance was suboptimal due to the forward model generating sub-optimal points. Comparisons with active methods were deemed unfair as they used more queries than the budget allowed. Oracle-based improvements did not consistently enhance performance across all tasks. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization: 未在文献中报告 [source:p3xjwzxfeafhn0b8va5x]

## 综合研究结论

以下是各文献报告的结果，不将不同实验直接合并为统一效果：

- R12_BONET_Generative Pretraining for Black-Box Optimization: Compared BONET with active BayesOpt, showing superior performance on several tasks. Ablation studies on noise robustness showed performance drops with increasing noise, but BONET remained reasonably robust. Results included scores like 285.110 under 0% noise and 137.485 under 100% noise. BONET's proposed points were significantly larger than dataset maxima, indicating generalization. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization: 未在文献中报告 [source:p3xjwzxfeafhn0b8va5x]

## 当前研究空白与未来方向

可能的研究空白仅从上述局限性推导，属于后续研究建议，不能视为论文已经验证的结论。可优先设计针对各项局限性的补充实验，并核对原文证据。

## 原文证据与引用来源

- R12_BONET_Generative Pretraining for Black-Box Optimization [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization [source:p3xjwzxfeafhn0b8va5x]

> 部分文献正文较长，按研究问题、方法、实验、结果和局限性选取了跨章节片段；未报告表示所选片段中未找到，结论需结合完整原文复核。
