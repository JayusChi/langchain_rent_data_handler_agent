# Census HVS 租赁空置率口径说明

适用问题：
- “空置率和租金有什么关系？”
- “可以用什么外部指标解释租赁市场松紧？”
- “疫情期间住房空置率数据有什么注意事项？”

指标说明：
- Census Housing Vacancies and Homeownership Survey, 简称 HVS，提供美国住房空置率、租赁空置率、自有住房空置率和住房占有情况。
- Census 说明 HVS 的租赁空置率被政府和经济预测者用于衡量经济状况，也常用于观察租赁市场松紧。
- FRED 也收录 Census 的美国租赁空置率序列，便于时间序列检索和可视化。

如何用于本项目：
- 项目 CSV 中的 `rent` 是租金水平，不包含空置率。
- 如果用户问“为什么租金上涨/下降”，可把 HVS 租赁空置率作为宏观背景指标：空置率较低通常意味着可出租房源紧张，空置率上升可能意味着市场供给或需求压力缓和。
- HVS 是全国/区域统计资料，不应用来替代项目中的城市月度租金计算。

疫情期间注意事项：
- Census HVS 页面提醒，2020 和 2021 年疫情期间收集的 HVS 数据需要谨慎解释。
- 如果报告分析 2020-2021 年租金走势，应提示疫情期间数据收集、迁移和家庭形成都可能出现异常。

回答建议：
- 对具体城市租金数值，仍优先调用结构化数据 tools。
- 对宏观解释，可以写“租赁空置率是判断租赁市场松紧的辅助指标，但不能单独证明某城市租金变化原因”。

来源：
- Census Bureau, Housing Vacancies and Homeownership: https://www.census.gov/housing/hvs/
- FRED, Rental Vacancy Rate in the United States: https://fred.stlouisfed.org/data/RRVRUSQ156N
- HUD USER, National Housing Market Summary: https://www.huduser.gov/portal/ushmc/home.html

