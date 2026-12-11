# 研究主题：离线黑盒优化

本报告仅涵盖当前 Notebook 中的文献。
模型从选段提取的事实需复核原文，Source 引用不等于逐句事实验证。

## 1. 研究背景与问题

- R12_BONET_Generative Pretraining for Black-Box Optimization：Many problems in science and engineering inthebudgetforonlinefunctionevaluation [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：Inthispaper,weaimtosolve … data-drivenmodelbasedopt … imization(MBO)problems,w … oalistofindadesigninputt … jectivefunctionprovideda … ccesstoonly astaticdatase … tofinputsandtheircorresp [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)

## 2. 代表性研究

- R12_BONET_Generative Pretraining for Black-Box Optimization：wetrainanautoregressivem … toriesderivedfromanoffli [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：he objective function by tra … ining a neural net with super … ressiononthetrainingdata … augmentedtwoadditionallo [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)

主要贡献：

- R12_BONET_Generative Pretraining for Black-Box Optimization：未在文献中报告
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：未在文献中报告

## 3. 方法分类与比较

按文献报告的方法逐篇列出；缺乏充分依据时不强行合并为类别。

- R12_BONET_Generative Pretraining for Black-Box Optimization：wetrainanautoregressivem … toriesderivedfromanoffli [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：he objective function by tra … ining a neural net with super … ressiononthetrainingdata … augmentedtwoadditionallo [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)

## 4. 技术发展脉络

从本组文献可观察到以下不同方法路线；发表先后和直接继承关系未由当前提取信息证实。

- R12_BONET_Generative Pretraining for Black-Box Optimization：wetrainanautoregressivem … toriesderivedfromanoffli [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：he objective function by tra … ining a neural net with super … ressiononthetrainingdata … augmentedtwoadditionallo [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)

## 5. 横向对比表

| 文献 | 研究问题 | 核心方法 | 主要贡献 | 实验 | 结果 | 局限性 |
| --- | --- | --- | --- | --- | --- | --- |
| R12_BONET_Generative Pretraining for Black-Box Optimization [source:9gw6dg3rn73d7eay81ky] | Many problems in science and engineering inthebudgetforonlinefunctionevaluation [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2) | wetrainanautoregressivem … toriesderivedfromanoffli [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2) | 未在文献中报告 | WealsorunanexperimenttocompareBONETwithanactiveBBOmethod [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:qh1ksrpll2g8bgtucvq9) | Figure11showsthatstrategy1 clearlyoutperformsstrategy2 [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:r8oo3pi1wdp1vq7sg93c) | 未在文献中报告 |
| R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization [source:p3xjwzxfeafhn0b8va5x] | Inthispaper,weaimtosolve … data-drivenmodelbasedopt … imization(MBO)problems,w … oalistofindadesigninputt … jectivefunctionprovideda … ccesstoonly astaticdatase … tofinputsandtheircorresp [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg) | he objective function by tra … ining a neural net with super … ressiononthetrainingdata … augmentedtwoadditionallo [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg) | 未在文献中报告 | ToevaluatetheefficacyofC … OMsforofflinemodel-based … optimization, we first perf … orm a comparative evaluatio … nfourcontinuousofflineMB … blemsinphysicalsciences, … obotics, proposed in the des [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:13auzvncbo1vdqnixgz0) | TheresultsdemonstratethatincreasingβresultsinimprovedstabilityofCOMs,and universally,β =0.9resultsinconsistenthighperformance. [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:cxp9yqxgcse2n0tt264k) | 未在文献中报告 |

## 6. 当前研究的共同不足

### 文献明确指出的局限

- R12_BONET_Generative Pretraining for Black-Box Optimization：未在文献中报告
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：未在文献中报告

### 系统综合归纳（综合分析）

不同研究的实验设置不可直接合并比较；需进一步核对原文的任务与评价指标。

## 7. 潜在研究方向

> 以下内容属于基于当前文献的综合分析与潜在研究方向，不代表论文作者原始结论。

可针对上列局限设计补充实验，并在相同任务与指标下复核方法差异。

## 8. 总结

研究问题：

- R12_BONET_Generative Pretraining for Black-Box Optimization：Many problems in science and engineering inthebudgetforonlinefunctionevaluation [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：Inthispaper,weaimtosolve … data-drivenmodelbasedopt … imization(MBO)problems,w … oalistofindadesigninputt … jectivefunctionprovideda … ccesstoonly astaticdatase … tofinputsandtheircorresp [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)

主要技术路线：

- R12_BONET_Generative Pretraining for Black-Box Optimization：wetrainanautoregressivem … toriesderivedfromanoffli [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：he objective function by tra … ining a neural net with super … ressiononthetrainingdata … augmentedtwoadditionallo [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)

实验与结果：

- R12_BONET_Generative Pretraining for Black-Box Optimization：WealsorunanexperimenttocompareBONETwithanactiveBBOmethod [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:qh1ksrpll2g8bgtucvq9)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：ToevaluatetheefficacyofC … OMsforofflinemodel-based … optimization, we first perf … orm a comparative evaluatio … nfourcontinuousofflineMB … blemsinphysicalsciences, … obotics, proposed in the des [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:13auzvncbo1vdqnixgz0)

- R12_BONET_Generative Pretraining for Black-Box Optimization：Figure11showsthatstrategy1 clearlyoutperformsstrategy2 [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:r8oo3pi1wdp1vq7sg93c)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：TheresultsdemonstratethatincreasingβresultsinimprovedstabilityofCOMs,and universally,β =0.9resultsinconsistenthighperformance. [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:cxp9yqxgcse2n0tt264k)

尚待解决的问题：

- R12_BONET_Generative Pretraining for Black-Box Optimization：未在文献中报告
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization：未在文献中报告

## 原文证据与引用来源

- R12_BONET_Generative Pretraining for Black-Box Optimization / research_problem: “Many problems in science and engineering inthebudgetforonlinefunctionevaluation” [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R12_BONET_Generative Pretraining for Black-Box Optimization / method: “wetrainanautoregressivem … toriesderivedfromanoffli” [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:2hdkb83h0v9qy38m8xy2)
- R12_BONET_Generative Pretraining for Black-Box Optimization / experiment: “WealsorunanexperimenttocompareBONETwithanactiveBBOmethod” [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:qh1ksrpll2g8bgtucvq9)
- R12_BONET_Generative Pretraining for Black-Box Optimization / result: “Figure11showsthatstrategy1 clearlyoutperformsstrategy2” [source:9gw6dg3rn73d7eay81ky] (chunk: source_embedding:r8oo3pi1wdp1vq7sg93c)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization / research_problem: “Inthispaper,weaimtosolve … data-drivenmodelbasedopt … imization(MBO)problems,w … oalistofindadesigninputt … jectivefunctionprovideda … ccesstoonly astaticdatase … tofinputsandtheircorresp” [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization / method: “he objective function by tra … ining a neural net with super … ressiononthetrainingdata … augmentedtwoadditionallo” [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:lkd0ph450wudcq7wcelg)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization / experiment: “ToevaluatetheefficacyofC … OMsforofflinemodel-based … optimization, we first perf … orm a comparative evaluatio … nfourcontinuousofflineMB … blemsinphysicalsciences, … obotics, proposed in the des” [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:13auzvncbo1vdqnixgz0)
- R07_COMs_Conservative Objective Models for Effective Offline Model-Based Optimization / result: “TheresultsdemonstratethatincreasingβresultsinimprovedstabilityofCOMs,and universally,β =0.9resultsinconsistenthighperformance.” [source:p3xjwzxfeafhn0b8va5x] (chunk: source_embedding:cxp9yqxgcse2n0tt264k)

> 长论文仅使用按主题选取的片段，未报告内容须复核完整原文。