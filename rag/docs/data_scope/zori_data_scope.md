# Zillow ZORI 租金指标口径

适用问题：
- “这份租金数据可能代表什么口径？”
- “ZORI 是什么？”
- “Zillow 的租金指数和普通平均租金有什么区别？”
- “为什么不能把全国行简单理解为所有城市的算术平均？”

核心结论：
- Zillow Observed Rent Index，简称 ZORI，是 Zillow Research 发布的租金指标。
- Zillow 的数据页面提供不同地理层级的 ZORI 数据，包括美国整体、州、都会区、县、城市、邮编等。
- ZORI 旨在反映典型市场租金水平和随时间变化的趋势，不应简单理解为对所有挂牌租金的普通算术平均。
- 如果项目 CSV 来源于 Zillow/ZORI 类数据，应在回答中使用“租金指标”“月度租金水平”“Zillow 口径租金”等谨慎表述。

方法要点：
- Zillow 方法说明将 ZORI 描述为 repeat-rent 指数，用于衡量 asking rents 随时间的变化。
- 方法说明强调会尽量控制可出租房源组合和质量变化对指数的影响。
- Zillow 方法说明提到使用 Census/ACS 相关权重来提高代表性。
- 因此，在没有额外说明的情况下，不要把 United States 行解释成“所有城市的简单平均值”。

和项目数据的关系：
- 项目中的 `RegionName = United States` 且 `RegionType = country` 可作为美国整体基准。
- 项目中的 `RegionType = msa` 可作为都会区层面的城市/都市圈口径。
- 如果用户问“全美平均租金”，可以回答“数据中的 United States 行代表美国整体口径的租金水平”；不要断言它是所有 MSA 的简单平均。

可回答的问题：
- “ZORI 是不是普通平均租金？”
- “为什么美国整体行不能直接说成城市均值？”
- “城市 vs 美国整体对比应该用哪一行？”
- “为什么报告里要写数据口径限制？”

使用限制：
- 本文档只解释 Zillow/ZORI 类租金指标的公开方法口径。
- 项目 CSV 的具体数值仍应以清洗后的结构化数据表为准。

来源：
- Zillow Research, Housing Data: https://www.zillow.com/research/data/
- Zillow Research, Methodology: Zillow Observed Rent Index Repeat-Rent: https://www.zillow.com/research/methodology-zori-repeat-rent-27092/
