# ACS 租金负担与住房可负担性口径说明

适用问题：
- “租金高是不是代表不可负担？”
- “rent burden 是什么意思？”
- “为什么报告里要同时看租金和收入？”

核心概念：
- 租金负担通常指租户住房成本占收入比例过高。常见阈值是住房成本超过家庭收入 30% 为 cost-burdened，超过 50% 为 severely cost-burdened。
- ACS 常用 `gross rent` 或 `gross rent as a percentage of household income` 观察租房成本负担，其中 gross rent 通常包括租金以及部分公用事业和燃料成本。
- Census 2023 ACS 资料显示，美国大量租户家庭住房成本超过收入 30%，说明租赁可负担性不能只看租金绝对水平。

如何用于本项目：
- 项目 CSV 中的 `rent` 是市场租金水平，不包含家庭收入，也不直接给出可负担性。
- 如果用户问“哪个城市最难负担”，不能只按租金最高排行回答；应说明项目数据只支持租金水平比较，真正的可负担性还需要收入、家庭规模和公用事业成本。
- 如果用户问“为什么某城市租金高但压力不一定最大”，可解释为高收入城市可能租金高但收入也高，低收入城市即使租金较低也可能成本负担严重。

回答建议：
- 把“租金高”与“租金负担重”分开表达。
- 报告中可加入一句：“本项目租金数据不含收入，因此不能直接计算租金负担率；若需可负担性分析，应接入 ACS 收入和 gross rent 指标。”

谨慎表达：
- 不要把项目中的 `rent` 当成 ACS gross rent。
- 不要把城市租金排名直接解释为可负担性排名。

来源：
- Census Bureau, Nearly Half of Renter Households Are Cost-Burdened: https://www.census.gov/newsroom/press-releases/2024/renter-households-cost-burdened-race.html
- Census Bureau, Largest Annual Real Increase in Gross Rental Costs Since 2011: https://www.census.gov/library/stories/2024/09/acs-rent-burden.html
- HUD, Utility Allowances and Resources: https://www.hud.gov/helping-americans/public-housing-energy-branch-util

