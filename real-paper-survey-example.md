# 实际生成的科研调研报告示例（事实核验未通过）

本报告由隔离开发实例基于 COMs 和 BONET 两篇真实 PDF 生成。BONET 方法描述中的“gradient ascent”存在已发现的归属错误，见 `real-paper-comparison-test-result.md`；以下保留原始 API 输出作为功能示例，不应作为已核实的科研结论。

# 研究主题：Offline black-box optimization

本报告仅涵盖当前 Notebook 中的文献。

## 1. 研究背景与问题

- R12_BONET_Generative Pretraining for Black-Box Optimization：Optimizing expensive black-box functions over high-dimensional spaces using offline datasets to reduce the budget for online function evaluations. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：Solving data-driven model-based optimization (MBO) problems where the goal is to find a design input that maximizes an unknown objective function using only a static dataset of inputs and their corresponding objective values. [source:p3xjwzxfeafhn0b8va5x]

## 2. 代表性研究

- R12_BONET_Generative Pretraining for Black-Box Optimization：BONET, a generative model pretrained on offline data to approximate the black-box function, enabling gradient ascent on the input space for optimization. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：COMs trains a model of the objective function via supervised regression on training data, augmented with two additional loss terms to enforce conservative predictions. These terms maximize predictions on training data and minimize predictions on adversarially generated designs. [source:p3xjwzxfeafhn0b8va5x]

主要贡献：

- R12_BONET_Generative Pretraining for Black-Box Optimization：Proposes a generative pretraining framework for offline black-box optimization (BBO), contrasting with prior methods that relied on iterative online solving. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：Introduces conservative objective models (COMs) to prevent erroneous overestimation in learned models caused by distributional shift, ensuring the optimizer avoids low-scoring or invalid inputs. [source:p3xjwzxfeafhn0b8va5x]

## 3. 方法分类与比较

按文献报告的方法逐篇列出；缺乏充分依据时不强行合并为类别。

- R12_BONET_Generative Pretraining for Black-Box Optimization：BONET, a generative model pretrained on offline data to approximate the black-box function, enabling gradient ascent on the input space for optimization. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：COMs trains a model of the objective function via supervised regression on training data, augmented with two additional loss terms to enforce conservative predictions. These terms maximize predictions on training data and minimize predictions on adversarially generated designs. [source:p3xjwzxfeafhn0b8va5x]

## 4. 技术发展脉络

从本组文献可观察到以下不同方法路线；发表先后和直接继承关系未由当前提取信息证实。

- R12_BONET_Generative Pretraining for Black-Box Optimization：BONET, a generative model pretrained on offline data to approximate the black-box function, enabling gradient ascent on the input space for optimization. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：COMs trains a model of the objective function via supervised regression on training data, augmented with two additional loss terms to enforce conservative predictions. These terms maximize predictions on training data and minimize predictions on adversarially generated designs. [source:p3xjwzxfeafhn0b8va5x]

## 5. 横向对比表

| 文献 | 研究问题 | 核心方法 | 创新点 | 实验设计与结果 | 局限性 |
| --- | --- | --- | --- | --- | --- |
| R12_BONET_Generative Pretraining for Black-Box Optimization [source:9gw6dg3rn73d7eay81ky] | Optimizing expensive black-box functions over high-dimensional spaces using offline datasets to reduce the budget for online function evaluations. [source:9gw6dg3rn73d7eay81ky] | BONET, a generative model pretrained on offline data to approximate the black-box function, enabling gradient ascent on the input space for optimization. [source:9gw6dg3rn73d7eay81ky] | Proposes a generative pretraining framework for offline black-box optimization (BBO), contrasting with prior methods that relied on iterative online solving. [source:9gw6dg3rn73d7eay81ky] | Outperformed active BayesOpt baselines on multiple tasks (e.g., D'Kitty task scores: 291.08 vs. 213.917). Noise ablation showed robustness (score drops from 285.110 to 137.485 with 100% noise). Random baseline experiments confirmed BONET's ability to find higher-value points than uniform sampling. [source:9gw6dg3rn73d7eay81ky] | The method does not perform well in practice due to the forward model providing sub-optimal points. Comparisons with active methods are unfair as they exceed the query budget. [source:9gw6dg3rn73d7eay81ky] |
| R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization [source:p3xjwzxfeafhn0b8va5x] | Solving data-driven model-based optimization (MBO) problems where the goal is to find a design input that maximizes an unknown objective function using only a static dataset of inputs and their corresponding objective values. [source:p3xjwzxfeafhn0b8va5x] | COMs trains a model of the objective function via supervised regression on training data, augmented with two additional loss terms to enforce conservative predictions. These terms maximize predictions on training data and minimize predictions on adversarially generated designs. [source:p3xjwzxfeafhn0b8va5x] | Introduces conservative objective models (COMs) to prevent erroneous overestimation in learned models caused by distributional shift, ensuring the optimizer avoids low-scoring or invalid inputs. [source:p3xjwzxfeafhn0b8va5x] | 未在文献中报告 [source:p3xjwzxfeafhn0b8va5x] | 未在文献中报告 [source:p3xjwzxfeafhn0b8va5x] |

## 6. 当前研究的共同不足

### 文献明确指出的局限

- R12_BONET_Generative Pretraining for Black-Box Optimization：The method does not perform well in practice due to the forward model providing sub-optimal points. Comparisons with active methods are unfair as they exceed the query budget. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：未在文献中报告 [source:p3xjwzxfeafhn0b8va5x]

### 系统综合归纳

不同研究的实验设置不可直接合并比较；需进一步核对原文的任务与评价指标。

## 7. 潜在研究方向

> 以下内容属于基于当前文献的综合分析与潜在研究方向，不代表论文作者原始结论。

可针对上列局限设计补充实验，并在相同任务与指标下复核方法差异。

## 8. 总结

研究问题：

- R12_BONET_Generative Pretraining for Black-Box Optimization：Optimizing expensive black-box functions over high-dimensional spaces using offline datasets to reduce the budget for online function evaluations. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：Solving data-driven model-based optimization (MBO) problems where the goal is to find a design input that maximizes an unknown objective function using only a static dataset of inputs and their corresponding objective values. [source:p3xjwzxfeafhn0b8va5x]

主要技术路线：

- R12_BONET_Generative Pretraining for Black-Box Optimization：BONET, a generative model pretrained on offline data to approximate the black-box function, enabling gradient ascent on the input space for optimization. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：COMs trains a model of the objective function via supervised regression on training data, augmented with two additional loss terms to enforce conservative predictions. These terms maximize predictions on training data and minimize predictions on adversarially generated designs. [source:p3xjwzxfeafhn0b8va5x]

实验与结果：

- R12_BONET_Generative Pretraining for Black-Box Optimization：Outperformed active BayesOpt baselines on multiple tasks (e.g., D'Kitty task scores: 291.08 vs. 213.917). Noise ablation showed robustness (score drops from 285.110 to 137.485 with 100% noise). Random baseline experiments confirmed BONET's ability to find higher-value points than uniform sampling. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：未在文献中报告 [source:p3xjwzxfeafhn0b8va5x]

尚待解决的问题：

- R12_BONET_Generative Pretraining for Black-Box Optimization：The method does not perform well in practice due to the forward model providing sub-optimal points. Comparisons with active methods are unfair as they exceed the query budget. [source:9gw6dg3rn73d7eay81ky]
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：未在文献中报告 [source:p3xjwzxfeafhn0b8va5x]

> 长论文仅使用按主题选取的片段，未报告内容须复核完整原文。
