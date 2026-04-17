# 其他高频大都会区租金背景检索入口

适用问题：
- “迈阿密租金为什么高？”
- “亚特兰大租金变化可能和什么有关？”
- “波士顿租金为什么贵？”
- “凤凰城租金为什么上涨？”
- “除了纽约、洛杉矶、芝加哥、达拉斯、休斯顿，还有哪些城市资料可以查？”

使用说明：
- 本文件用于补充高频城市的 RAG 检索入口。
- 如果用户询问以下城市，应先用 tools 查看项目 CSV 中的租金事实，再用本文件和对应官方来源补充背景。
- 如果没有足够城市级资料，不要把一般住房市场因素写成确定因果。

## Miami, FL

口径提醒：
- 项目 CSV 中的 `Miami, FL` 如果 `region_type = msa`，应解释为 Miami 都会区口径。
- City of Miami 或 Miami-Dade County 资料与 MSA 口径不完全一致。

可用背景：
- Miami 官方住房资料可用于解释住房可负担性、住房成本压力和本地住房政策背景。
- Miami-Dade 住房计划和年度计划资料可用于补充区域住房需求、住房成本负担和公共住房政策背景。

谨慎表达：
- 不要把 Miami 市级住房计划直接当作整个 Miami MSA 的结论。
- 不要仅凭住房成本负担资料断言某一年租金上涨原因。

来源：
- City of Miami, Affordable Housing Master Plan: https://www.miami.gov/My-Government/Departments/Housing-Community-Development/City-of-Miami-Affordable-Housing-Master-Plan
- Miami-Dade County Public Housing and Community Development, housing plans and reports入口: https://www.miamidade.gov/global/housing/home.page

## Atlanta, GA

口径提醒：
- 项目 CSV 中的 `Atlanta, GA` 如果 `region_type = msa`，应解释为 Atlanta 都会区口径。
- City of Atlanta 和 Atlanta Housing 资料通常不等同于整个 MSA。

可用背景：
- Atlanta 官方住房行动计划和住房机构资料可用于解释住房可负担性、住房供给、住房政策目标和低收入住房需求。
- Atlanta Fed 的租赁可负担性工具可作为区域租赁负担和收入对比的辅助资料。

谨慎表达：
- 不要把“城市有住房可负担性压力”直接写成“租金上涨的唯一原因”。
- 如果用户问具体年份，应优先查 tools，再用资料做背景解释。

来源：
- City of Atlanta, One Atlanta Housing Affordability Action Plan PDF: https://www.atlantaga.gov/home/showpublisheddocument/59838/638278846516730000
- Atlanta Housing, MTW Annual Plan and reports: https://www.atlantahousing.org/
- Federal Reserve Bank of Atlanta, Southeastern Rental Affordability Tracker: https://www.atlantafed.org/community-development/data-and-tools/southeastern-rental-affordability-tracker

## Boston, MA

口径提醒：
- 项目 CSV 中的 `Boston, MA` 如果 `region_type = msa`，应解释为 Boston 都会区口径。
- Boston 市级住房政策资料和 Massachusetts statewide assessment 不完全等同于 Boston MSA。

可用背景：
- Massachusetts statewide housing needs assessment 可用于解释州级住房供给、住房需求和可负担性背景。
- Boston 官方住房资源可用于了解本地租房支持、可负担住房和住房稳定政策。

谨慎表达：
- 不要把州级住房需求直接套用为 Boston MSA 的精确结论。
- 如果用户问“Boston 为什么贵”，应结合 tools 的租金对比结果，再用州级和城市资料做背景解释。

来源：
- Massachusetts, Statewide Housing Needs Assessment: https://www.mass.gov/statewide-housing-needs-assessment
- City of Boston, Help With Housing: https://www.boston.gov/departments/housing/help-housing
- Boston Planning & Development Agency, housing resources: https://www.bostonplans.org/housing

## Phoenix, AZ

口径提醒：
- 项目 CSV 中的 `Phoenix, AZ` 如果 `region_type = msa`，应解释为 Phoenix 都会区口径。
- City of Phoenix 资料主要针对 Phoenix 市。

可用背景：
- City of Phoenix Housing Plan 和住房需求评估可用于解释住房短缺、住房可负担性、租户成本负担和住房供给政策。
- Phoenix 住房部门资料可用于补充本地住房建设、政策响应和住房需求背景。

谨慎表达：
- 不要把 Phoenix 市数据直接当作 Phoenix MSA 全部情况。
- 如果资料显示住房短缺或成本负担，只能作为可能背景，不能单独证明某年租金涨幅原因。

来源：
- City of Phoenix, Housing Phoenix Plan: https://www.phoenix.gov/administration/departments/housing/housing-phoenix-plan.html
- City of Phoenix, Housing Needs Assessment PDF: https://web-prod.phoenix.gov/content/dam/phoenix/housingsite/documents/housing-phx-plan/hou_needs_assessment.pdf
- City of Phoenix, Housing Department news and housing availability updates: https://www.phoenix.gov/newsroom/housing-news/3275.html
