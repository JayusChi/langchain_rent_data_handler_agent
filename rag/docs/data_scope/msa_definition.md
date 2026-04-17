# MSA 都会统计区口径说明

适用问题：
- “MSA 是什么？”
- “为什么 Los Angeles, CA 不一定等于洛杉矶市行政边界？”
- “region_type = msa 应该怎么解释？”

核心结论：
- MSA 是 Metropolitan Statistical Area，即都会统计区。
- Census 对 metropolitan 和 micropolitan statistical areas 的说明引用 OMB 标准：这类区域由一个或多个县或同等单位组成，包含至少一个核心人口区，以及与该核心区具有高度社会和经济整合的周边地区。
- 因此，MSA 是统计区域，不等同于单个城市政府的行政边界。

用于租金分析的解释：
- `region_type = msa` 可作为“城市/都会区”口径使用，但报告中更严谨的说法是“都会区”或“城市都会区”。
- 用户问“洛杉矶租金”时，如果数据行是 `Los Angeles, CA` 且类型为 `msa`，回答应说明这是 Los Angeles 都会区口径，而不是只代表洛杉矶市行政辖区。
- 用户问“纽约租金”时，同理需要注意是否为 New York 都会区口径。

可回答的问题：
- “为什么这个城市数据和市政府报告不完全一致？”
- “MSA 和 city 有什么区别？”
- “能不能把 MSA 当成城市？”

使用限制：
- 对普通用户可以简化说“城市/都会区”。
- 在正式报告或用户问口径时，应明确说明 MSA 不是行政市界。

来源：
- U.S. Census Bureau, Metropolitan and Micropolitan Statistical Areas: https://www.census.gov/programs-surveys/metro-micro/about.html
