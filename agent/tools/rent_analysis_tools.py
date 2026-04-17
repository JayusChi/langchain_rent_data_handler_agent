"""
A RAG检索与总结             -> rag_summarize
B 月度排行查询              -> monthly_rent_ranking
C 城市单月查询              -> city_month_rent
D 城市历史走势              -> city_rent_trend
E 城市 vs 美国整体对比      -> city_vs_us_comparison
F 州级平均租金排行          -> state_avg_rent_ranking
G 州内城市平均租金排行       -> state_city_rent_ranking
H 年度平均租金排行          -> annual_avg_rent_ranking
I 指定时间段涨幅排行        -> rent_growth_ranking
J 数据覆盖情况查询          -> data_coverage_query
"""
import pandas as pd
from langchain.tools import tool
from rag.rag_service import RagSummarizeService
from utils.logger_handler import logger
from utils.before_tools_handler import (
    get_city_chinese_name,
    get_state_chinese_name,
    load_rent_data,
    normalize_city_name,
    normalize_state_name,
    parse_query_month,
    parse_query_year,
)

rag = RagSummarizeService()

@tool(description="用于回答租金原因、城市背景、政策因素、住房供需、数据口径解释、报告背景说明等非结构化知识问题。"
                  "输入参数 query 应为用户的完整问题；不要用它查询具体租金数值、月度排行或涨幅，这类问题应优先使用 CSV 数据分析工具。")
def rag_summarize(query: str) -> str:
    """
    Args:
        query: 用户关于租金背景、原因、政策、供需、城市资料或数据口径的问题
    Returns:
        基于向量库参考资料生成的中文总结
    """
    return rag.rag_summarize(query)


@tool(description="查询某一个月份的租金排行榜。适用于用户问“2025年6月租金排行”“某月租金最高的前30个城市”“2024-06 top 40”等问题。"
                  "输入 month 表示月份，例如 2025-06 或 2025年6月；输入 top_n 表示返回前多少名，用户没说时默认 20。该工具基于 CSV 长表，"
                  "仅统计 region_type 为 msa 的城市/都会区，并过滤 rent 为空的数据；不要用它查询单个城市某月租金。")
def monthly_rent_ranking(month: str, top_n: int = 20) -> str:
    """
    Args:
        month: 要查询排行榜的月份，例如 2024-06、2024/06 或 2024年6月
        top_n: 返回前多少名，例如用户问“前30”就传 30，默认返回前20名
    Returns:
        指定月份的 MSA 城市月度租金排行榜
    """
    try:
        # 获取年份 月份
        year, month_num = parse_query_month(month)

        if year is None or month_num is None:
            return f"无法解析月份：{month}，请使用类似 2024-06 或 2024年6月 的格式。"

        df = load_rent_data()

        # 提取指定月份的 MSA城市数据
        month_df = df[
            (df["region_type"] == "msa")
            & (df["year"] == year)
            & (df["month"] == month_num)
        ].copy()

        if month_df.empty:
            return f"没有找到 {year}-{month_num:02d} 的租金数据。"

        month_df = month_df.dropna(subset=["rent"])

        if month_df.empty:
            return f"{year}-{month_num:02d} 没有可用租金数据，无法计算排行。"

        # 排序
        month_df = month_df.sort_values("rent", ascending=False).reset_index(drop=True)
        month_df["rank"] = month_df.index + 1

        result_df = month_df.head(top_n)
        ranking_text = "\n".join(
            f"{int(row['rank'])}. {row['region_name']}（{get_city_chinese_name(row['region_name'])}）：{row['rent']:.2f}"
            for _, row in result_df.iterrows()
        )

        return (
            f"{year}-{month_num:02d} 月度租金排行榜 Top {top_n}：\n"
            f"{ranking_text}\n\n"
            f"口径说明：本次排行基于 {len(month_df)} 个有可用租金数据的 MSA 城市/都会区，"
            f"已过滤非大都会区的记录和租金为空的记录。"
        )

    except Exception as e:
        logger.error(f"[月度租金排行查询]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"月度租金排行查询失败，错误信息为：{str(e)}"


@tool(description="查询某个城市在某一个月份的月度租金。适用于用户问“芝加哥2024年6月租金是多少”“Los Angeles, CA 在 2021-03 的租金”等问题。"
                  "输入 city 表示城市名称，可用 CSV 原始英文 region_name，例如 Chicago, IL，也支持代码中已有中文映射，"
                  "例如 芝加哥、洛杉矶、纽约；输入 month 表示月份，例如 2024-06 或 2024年6月。不要用它做月度排行榜或城市历史走势。")
def city_month_rent(city: str, month: str) -> str:
    """
    Args:
        city: 要查询的城市名称，例如 Chicago, IL 或 芝加哥
        month: 要查询的月份，例如 2024-06、2024/06 或 2024年6月
    Returns:
        指定城市在该月份的月度租金
    """
    try:
        # 获取年份 月份
        year, month_num = parse_query_month(month)

        if year is None or month_num is None:
            return f"无法解析月份：{month}，请使用类似 2024-06 或 2024年6月 的格式。"

        city_name = normalize_city_name(city)
        df = load_rent_data()

        # 提取指定城市的指定月份数据
        city_month_df = df[
            (df["region_name"].str.lower() == city_name.lower())
            & (df["year"] == year)
            & (df["month"] == month_num)
        ].copy()

        if city_month_df.empty:
            return f"没有找到 {city} 在 {year}-{month_num:02d} 的租金数据，请检查城市名称或月份是否在数据范围内。"

        city_month_df = city_month_df.dropna(subset=["rent"])

        if city_month_df.empty:
            return f"{city_name} 在 {year}-{month_num:02d} 没有可用租金数据。"

        row = city_month_df.iloc[0]

        return (
            f"{row['region_name']} 在 {year}-{month_num:02d} 的月度租金为 {row['rent']:.2f}。\n"
            f"口径说明：该数据来自 CSV 长表中的 rent 字段，地区类型为 {row['region_type']}。"
        )

    except Exception as e:
        logger.error(f"[城市单月查询]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"城市单月查询失败，错误信息为：{str(e)}"


@tool(description="查询某个城市在 CSV 数据范围内的租金历史走势。适用于用户问“芝加哥租金走势怎么样”“洛杉矶历史租金变化”“New York, NY 租金趋势”等问题。"
                  "输入 city 表示城市名称，可用 CSV 原始英文 region_name，例如 Chicago, IL，也支持代码中已有中文映射，"
                  "例如 芝加哥、洛杉矶、纽约。该工具会自动使用该城市在 CSV 中有可用租金数据的最早月份和最晚月份，不需要用户传起止时间；返回起始租金、终止租金、涨跌额、涨跌幅、最高/最低月份和年度平均走势。")
def city_rent_trend(city: str) -> str:
    """
    Args:
        city: 要查询走势的城市名称，例如 Chicago, IL 或 芝加哥
    Returns:
        指定城市在 CSV 可用时间范围内的租金走势总结
    """
    try:
        city_name = normalize_city_name(city)
        df = load_rent_data()

        # 提取指定城市的全部历史数据
        city_df = df[
            df["region_name"].str.lower() == city_name.lower()
        ].copy()

        if city_df.empty:
            return f"没有找到城市 {city} 的租金数据，请检查城市名称是否与数据中的 region_name 一致。"

        city_df = city_df.dropna(subset=["rent"])

        if city_df.empty:
            return f"{city_name} 没有可用租金数据。"

        city_df["date"] = pd.to_datetime(city_df["date"], errors="coerce")
        city_df = city_df.dropna(subset=["date"])
        city_df = city_df.sort_values("date")

        start_row = city_df.iloc[0]
        end_row = city_df.iloc[-1]
        min_row = city_df.loc[city_df["rent"].idxmin()]
        max_row = city_df.loc[city_df["rent"].idxmax()]

        start_rent = start_row["rent"]
        end_rent = end_row["rent"]
        rent_change = end_rent - start_rent

        if rent_change > 0:
            trend_text = "整体上涨"
        elif rent_change < 0:
            trend_text = "整体下降"
        else:
            trend_text = "整体持平"

        if start_rent == 0:
            growth_text = "起始租金为 0，无法计算涨跌幅"
        else:
            growth_rate = rent_change / start_rent * 100
            growth_text = f"涨跌幅为 {growth_rate:.2f}%"

        annual_df = (
            city_df.groupby("year")
            .agg(avg_rent=("rent", "mean"), month_count=("rent", "count"))
            .reset_index()
            .sort_values("year")
        )

        annual_text = "\n".join(
            f"{int(row['year'])}年：{row['avg_rent']:.2f}（基于 {int(row['month_count'])} 个月）"
            for _, row in annual_df.iterrows()
        )

        return (
            f"{city_name} 租金历史走势：{trend_text}。\n"
            f"起始月份：{start_row['date'].strftime('%Y-%m')}，租金为 {start_rent:.2f}。\n"
            f"终止月份：{end_row['date'].strftime('%Y-%m')}，租金为 {end_rent:.2f}。\n"
            f"累计变化：{rent_change:.2f}，{growth_text}。\n"
            f"最低租金月份：{min_row['date'].strftime('%Y-%m')}，租金为 {min_row['rent']:.2f}。\n"
            f"最高租金月份：{max_row['date'].strftime('%Y-%m')}，租金为 {max_row['rent']:.2f}。\n\n"
            f"年度平均租金走势：\n{annual_text}\n\n"
            f"口径说明：使用该城市在 CSV 长表中有可用 rent 的全部月份；年度平均为该年可用月份的平均月租金，未填充缺失值。"
        )

    except Exception as e:
        logger.error(f"[城市历史走势]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"城市历史走势查询失败，错误信息为：{str(e)}"


@tool(description="查询某个城市与美国整体的年度平均租金对比。适用于用户问“芝加哥和全美平均租金相比怎么样”“洛杉矶是否高于美国整体”"
                  "“New York, NY vs United States rent”等问题。输入 city 表示城市名称，可用 CSV 原始英文 region_name，"
                  "例如 Chicago, IL，也支持代码中已有中文映射，例如 芝加哥、洛杉矶、纽约。"
                  "该工具会自动使用 CSV 中双方都有可用租金数据的所有年份，按年度平均月租金进行对比，并列出每一年的城市租金、美国整体租金、差值和百分比差异。")
def city_vs_us_comparison(city: str) -> str:
    """
    Args:
        city: 要和美国整体对比的城市名称，例如 Chicago, IL 或 芝加哥
    Returns:
        指定城市与美国整体在所有可用年份的年度平均月租金对比
    """
    try:
        city_name = normalize_city_name(city)

        if city_name == "United States":
            return "该工具用于比较某个城市与美国整体；如果要查询美国整体租金，请使用城市单月查询或其他数据查询工具。"

        df = load_rent_data()

        # 提取指定城市和美国整体数据
        city_df = df[
            df["region_name"].str.lower() == city_name.lower()
        ].copy()

        us_df = df[
            (df["region_type"] == "country")
            & (df["region_name"] == "United States")
        ].copy()

        if city_df.empty:
            return f"没有找到城市 {city} 的租金数据，请检查城市名称是否与数据中的 region_name 一致。"

        if us_df.empty:
            return "没有找到美国整体 United States 的租金数据，无法进行对比。"

        city_df = city_df.dropna(subset=["rent"])
        us_df = us_df.dropna(subset=["rent"])

        if city_df.empty:
            return f"{city_name} 没有可用租金数据，无法和美国整体对比。"

        if us_df.empty:
            return "美国整体 United States 没有可用租金数据，无法进行对比。"

        city_annual_df = (
            city_df.groupby("year")
            .agg(city_avg_rent=("rent", "mean"), city_month_count=("rent", "count"))
            .reset_index()
            .sort_values("year")
        )

        us_annual_df = (
            us_df.groupby("year")
            .agg(us_avg_rent=("rent", "mean"), us_month_count=("rent", "count"))
            .reset_index()
            .sort_values("year")
        )

        comparison_df = pd.merge(city_annual_df, us_annual_df, on="year", how="inner")

        if comparison_df.empty:
            return f"{city_name} 和美国整体没有双方都可用的年度租金数据，无法进行对比。"

        comparison_df["diff"] = comparison_df["city_avg_rent"] - comparison_df["us_avg_rent"]
        comparison_df["diff_pct"] = comparison_df["diff"] / comparison_df["us_avg_rent"] * 100

        higher_count = (comparison_df["diff"] > 0).sum()
        lower_count = (comparison_df["diff"] < 0).sum()
        equal_count = (comparison_df["diff"] == 0).sum()

        start_year = int(comparison_df["year"].min())
        end_year = int(comparison_df["year"].max())

        comparison_text = "\n".join(
            f"{int(row['year'])}年：{city_name} {row['city_avg_rent']:.2f}（{int(row['city_month_count'])}个月），"
            f"美国整体 {row['us_avg_rent']:.2f}（{int(row['us_month_count'])}个月），"
            f"差值 {row['diff']:.2f}，差异 {row['diff_pct']:.2f}%"
            for _, row in comparison_df.iterrows()
        )

        return (
            f"{city_name} 与美国整体年度平均租金对比（{start_year}-{end_year}）：\n"
            f"{comparison_text}\n\n"
            f"总体结论：在 {len(comparison_df)} 个可对比年份中，"
            f"{city_name} 有 {higher_count} 年高于美国整体，{lower_count} 年低于美国整体，{equal_count} 年基本持平。\n"
            f"口径说明：城市数据使用对应 region_name 的记录，美国整体使用 region_type = country 且 region_name = United States 的记录；"
            f"年度租金为该年可用月份的平均月租金，未填充缺失值。"
        )

    except Exception as e:
        logger.error(f"[城市 vs 美国整体对比]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"城市 vs 美国整体对比查询失败，错误信息为：{str(e)}"


@tool(description="查询某一年所有州的州级平均租金排行榜。适用于用户问“2020年所有州平均租金排行”“2024年州级租金最高的前20名”"
                  "“annual state rent ranking”等问题。输入 year 表示年份，例如 2020 或 2020年；输入 top_n 表示返回前多少名，"
                  "用户没说时默认 20。该工具基于 CSV 长表，仅统计 region_type 为 msa 的城市/都会区；"
                  "州级平均租金先计算每个城市该年的年度平均月租金，再对同州城市做简单平均，不是人口加权平均，也不是官方全州平均租金。")
def state_avg_rent_ranking(year: str, top_n: int = 20) -> str:
    """
    Args:
        year: 要查询排行的年份，例如 2020 或 2020年
        top_n: 返回前多少名，例如用户问“前30”就传 30，默认返回前20名
    Returns:
        指定年份所有州的州级平均租金排行榜
    """
    try:
        # 获取年份
        query_year = parse_query_year(year)

        if query_year is None:
            return f"无法解析年份：{year}，请使用类似 2020 或 2020年 的格式。"

        try:
            top_n = int(top_n)
        except Exception:
            return f"无法解析 top_n：{top_n}，请传入正整数。"

        if top_n <= 0:
            return "top_n 必须大于 0。"

        df = load_rent_data()

        # 提取指定年份的 MSA城市数据
        year_df = df[
            (df["region_type"] == "msa")
            & (df["year"] == query_year)
        ].copy()

        if year_df.empty:
            return f"没有找到 {query_year} 年的 MSA 租金数据。"

        year_df = year_df.dropna(subset=["rent", "state_name"])

        if year_df.empty:
            return f"{query_year} 年没有可用租金数据，无法计算州级排行。"

        # 先计算每个城市该年的年度平均月租金
        city_annual_df = (
            year_df.groupby(["state_name", "region_name"])
            .agg(avg_rent=("rent", "mean"), month_count=("rent", "count"))
            .reset_index()
        )

        if city_annual_df.empty:
            return f"{query_year} 年没有可用城市年度租金数据，无法计算州级排行。"

        # 再计算州级简单平均，不做人口加权
        state_df = (
            city_annual_df.groupby("state_name")
            .agg(
                state_avg_rent=("avg_rent", "mean"),
                city_count=("region_name", "count"),
                total_month_count=("month_count", "sum"),
            )
            .reset_index()
            .sort_values("state_avg_rent", ascending=False)
            .reset_index(drop=True)
        )

        state_df["rank"] = state_df.index + 1

        result_df = state_df.head(top_n)

        ranking_text = "\n".join(
            f"{int(row['rank'])}. {row['state_name']}（{get_state_chinese_name(row['state_name'])}）：{row['state_avg_rent']:.2f}（{int(row['city_count'])} 个MSA，{int(row['total_month_count'])} 条月度记录）"
            for _, row in result_df.iterrows()
        )

        return (
            f"{query_year} 年州级平均租金排行榜 Top {top_n}：\n"
            f"{ranking_text}\n\n"
            f"口径说明：仅统计 region_type = msa 的城市/都会区；"
            f"先计算每个城市该年可用月份的平均月租金，再对同州城市做简单平均；"
            f"不是人口加权平均，也不是官方全州平均租金；缺失租金未填充。"
        )

    except Exception as e:
        logger.error(f"[州级平均租金排行]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"州级平均租金排行查询失败，错误信息为：{str(e)}"


@tool(description="查询某一年某个州内所有城市的年度平均租金排行榜。适用于用户问“2020年加州城市租金排行”“2024年CA州内租金最高的前20个城市”“德州2021年城市平均租金排名”等问题。"
                  "输入 state 表示州名或州缩写，例如 CA、加州、加利福尼亚州；输入 year 表示年份，例如 2020 或 2020年；"
                  "输入 top_n 表示返回前多少名，用户没说时默认 20。该工具基于 CSV 长表，仅统计 region_type 为 msa 的城市/都会区；"
                  "城市年度租金为该城市该年可用月份 rent 的平均值，缺失值不填充。")
def state_city_rent_ranking(state: str, year: str, top_n: int = 20) -> str:
    """
    Args:
        state: 要查询的州名或州缩写，例如 CA、加州、加利福尼亚州
        year: 要查询排行的年份，例如 2020 或 2020年
        top_n: 返回前多少名，例如用户问“前30”就传 30，默认返回前20名
    Returns:
        指定年份某州内 MSA 城市年度平均租金排行榜
    """
    try:
        # 获取年份
        query_year = parse_query_year(year)

        if query_year is None:
            return f"无法解析年份：{year}，请使用类似 2020 或 2020年 的格式。"

        try:
            top_n = int(top_n)
        except Exception:
            return f"无法解析 top_n：{top_n}，请传入正整数。"

        if top_n <= 0:
            return "top_n 必须大于 0。"

        state_name = normalize_state_name(state)
        state_chinese_name = get_state_chinese_name(state_name)
        df = load_rent_data()

        # 提取指定年份、指定州的 MSA城市数据
        state_year_df = df[
            (df["region_type"] == "msa")
            & (df["state_name"] == state_name)
            & (df["year"] == query_year)
        ].copy()

        if state_year_df.empty:
            return f"没有找到 {query_year} 年 {state} 的 MSA 租金数据，请检查州名或年份是否在数据范围内。"

        state_year_df = state_year_df.dropna(subset=["rent"])

        if state_year_df.empty:
            return f"{query_year} 年 {state_name}（{state_chinese_name}）没有可用租金数据，无法计算州内城市排行。"

        # 计算每个城市该年的年度平均月租金
        city_annual_df = (
            state_year_df.groupby("region_name")
            .agg(avg_rent=("rent", "mean"), month_count=("rent", "count"))
            .reset_index()
            .sort_values("avg_rent", ascending=False)
            .reset_index(drop=True)
        )

        if city_annual_df.empty:
            return f"{query_year} 年 {state_name}（{state_chinese_name}）没有可用城市年度租金数据，无法计算排行。"

        city_annual_df["rank"] = city_annual_df.index + 1

        result_df = city_annual_df.head(top_n)

        ranking_text = "\n".join(
            (
                f"{int(row['rank'])}. {row['region_name']}（{get_city_chinese_name(row['region_name'])}）："
                f"{row['avg_rent']:.2f}（基于 {int(row['month_count'])} 个月）"
                if get_city_chinese_name(row["region_name"])
                else f"{int(row['rank'])}. {row['region_name']}：{row['avg_rent']:.2f}（基于 {int(row['month_count'])} 个月）"
            )
            for _, row in result_df.iterrows()
        )

        return (
            f"{query_year} 年 {state_name}（{state_chinese_name}）州内城市年度平均租金排行榜 Top {top_n}：\n"
            f"{ranking_text}\n\n"
            f"口径说明：仅统计 region_type = msa 且 state_name = {state_name} 的城市/都会区；"
            f"年度租金为该城市该年可用月份的平均月租金，未填充缺失值。"
        )

    except Exception as e:
        logger.error(f"[州内城市平均租金排行]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"州内城市平均租金排行查询失败，错误信息为：{str(e)}"


@tool(description="查询某一年所有城市的年度平均租金排行榜。适用于用户问“2020年所有城市平均租金排行”“2024年年度租金最高的前20个城市”“2021年城市年度平均租金排名”等问题。"
                  "输入 year 表示年份，例如 2020 或 2020年；输入 top_n 表示返回前多少名，用户没说时默认 20。该工具基于 CSV 长表，"
                  "仅统计 region_type 为 msa 的城市/都会区；城市年度租金为该城市该年可用月份 rent 的平均值，缺失值不填充。")
def annual_avg_rent_ranking(year: str, top_n: int = 20) -> str:
    """
    Args:
        year: 要查询排行的年份，例如 2020 或 2020年
        top_n: 返回前多少名，例如用户问“前30”就传 30，默认返回前20名
    Returns:
        指定年份所有 MSA 城市年度平均租金排行榜
    """
    try:
        # 获取年份
        query_year = parse_query_year(year)

        if query_year is None:
            return f"无法解析年份：{year}，请使用类似 2020 或 2020年 的格式。"

        try:
            top_n = int(top_n)
        except Exception:
            return f"无法解析 top_n：{top_n}，请传入正整数。"

        if top_n <= 0:
            return "top_n 必须大于 0。"

        df = load_rent_data()

        # 提取指定年份的 MSA城市数据
        year_df = df[
            (df["region_type"] == "msa")
            & (df["year"] == query_year)
        ].copy()

        if year_df.empty:
            return f"没有找到 {query_year} 年的 MSA 租金数据。"

        year_df = year_df.dropna(subset=["rent"])

        if year_df.empty:
            return f"{query_year} 年没有可用租金数据，无法计算年度平均租金排行。"

        # 计算每个城市该年的年度平均月租金
        city_annual_df = (
            year_df.groupby("region_name")
            .agg(avg_rent=("rent", "mean"), month_count=("rent", "count"))
            .reset_index()
            .sort_values("avg_rent", ascending=False)
            .reset_index(drop=True)
        )

        if city_annual_df.empty:
            return f"{query_year} 年没有可用城市年度租金数据，无法计算排行。"

        city_annual_df["rank"] = city_annual_df.index + 1

        result_df = city_annual_df.head(top_n)

        ranking_text = "\n".join(
            (
                f"{int(row['rank'])}. {row['region_name']}（{get_city_chinese_name(row['region_name'])}）："
                f"{row['avg_rent']:.2f}（基于 {int(row['month_count'])} 个月）"
                if get_city_chinese_name(row["region_name"])
                else f"{int(row['rank'])}. {row['region_name']}：{row['avg_rent']:.2f}（基于 {int(row['month_count'])} 个月）"
            )
            for _, row in result_df.iterrows()
        )

        return (
            f"{query_year} 年城市年度平均租金排行榜 Top {top_n}：\n"
            f"{ranking_text}\n\n"
            f"口径说明：仅统计 region_type = msa 的城市/都会区；"
            f"年度租金为该城市该年可用月份的平均月租金，未填充缺失值。"
        )

    except Exception as e:
        logger.error(f"[年度平均租金排行]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"年度平均租金排行查询失败，错误信息为：{str(e)}"


@tool(description="查询指定起止月份之间所有城市的租金涨幅排行榜。适用于用户问“2020年1月到2025年1月哪些城市租金涨幅最大”“2019-01 到 2024-12 租金上涨最多的前20个城市”等问题。"
                  "输入 start_month 表示起始月份，例如 2020-01 或 2020年1月；输入 end_month 表示结束月份，例如 2025-01 或 2025年1月；"
                  "输入 top_n 表示返回前多少名，用户没说时默认 20。该工具仅统计 region_type 为 msa 的城市/都会区，"
                  "要求城市在起始月份和结束月份都有可用 rent；排行按百分比涨幅从高到低排序，同时返回绝对涨额。")
def rent_growth_ranking(start_month: str, end_month: str, top_n: int = 20) -> str:
    """
    Args:
        start_month: 起始月份，例如 2020-01 或 2020年1月
        end_month: 结束月份，例如 2025-01 或 2025年1月
        top_n: 返回前多少名，例如用户问“前30”就传 30，默认返回前20名
    Returns:
        指定起止月份之间所有 MSA 城市的租金涨幅排行榜
    """
    try:
        # 获取起始年月和终止年月
        start_year, start_month_num = parse_query_month(start_month)
        end_year, end_month_num = parse_query_month(end_month)

        if start_year is None or start_month_num is None:
            return f"无法解析起始月份：{start_month}，请使用类似 2020-01 或 2020年1月 的格式。"

        if end_year is None or end_month_num is None:
            return f"无法解析结束月份：{end_month}，请使用类似 2025-01 或 2025年1月 的格式。"

        start_date = pd.Timestamp(year=start_year, month=start_month_num, day=1)
        end_date = pd.Timestamp(year=end_year, month=end_month_num, day=1)

        if start_date >= end_date:
            return "结束月份必须晚于起始月份。"

        try:
            top_n = int(top_n)
        except Exception:
            return f"无法解析 top_n：{top_n}，请传入正整数。"

        if top_n <= 0:
            return "top_n 必须大于 0。"

        df = load_rent_data()

        # 提取起始月份和结束月份的 MSA城市数据
        start_df = df[
            (df["region_type"] == "msa")
            & (df["year"] == start_year)
            & (df["month"] == start_month_num)
        ].copy()

        end_df = df[
            (df["region_type"] == "msa")
            & (df["year"] == end_year)
            & (df["month"] == end_month_num)
        ].copy()

        if start_df.empty:
            return f"没有找到 {start_year}-{start_month_num:02d} 的 MSA 租金数据。"

        if end_df.empty:
            return f"没有找到 {end_year}-{end_month_num:02d} 的 MSA 租金数据。"

        start_df = start_df.dropna(subset=["rent"])
        end_df = end_df.dropna(subset=["rent"])

        if start_df.empty:
            return f"{start_year}-{start_month_num:02d} 没有可用租金数据，无法计算涨幅排行。"

        if end_df.empty:
            return f"{end_year}-{end_month_num:02d} 没有可用租金数据，无法计算涨幅排行。"

        start_df = start_df[["region_name", "rent"]].rename(columns={"rent": "start_rent"})
        end_df = end_df[["region_name", "rent"]].rename(columns={"rent": "end_rent"})

        all_city_count = len(set(start_df["region_name"]) | set(end_df["region_name"]))

        growth_df = pd.merge(start_df, end_df, on="region_name", how="inner")

        if growth_df.empty:
            return f"{start_year}-{start_month_num:02d} 到 {end_year}-{end_month_num:02d} 没有同时具备起始和结束租金的城市，无法计算涨幅排行。"

        growth_df = growth_df[growth_df["start_rent"] > 0].copy()

        if growth_df.empty:
            return f"{start_year}-{start_month_num:02d} 到 {end_year}-{end_month_num:02d} 没有起始租金大于 0 的城市，无法计算涨幅排行。"

        growth_df["rent_change"] = growth_df["end_rent"] - growth_df["start_rent"]
        growth_df["growth_rate"] = growth_df["rent_change"] / growth_df["start_rent"] * 100
        growth_df = growth_df.sort_values("growth_rate", ascending=False).reset_index(drop=True)
        growth_df["rank"] = growth_df.index + 1

        valid_city_count = len(growth_df)
        filtered_city_count = all_city_count - valid_city_count

        result_df = growth_df.head(top_n)

        ranking_text = "\n".join(
            (
                f"{int(row['rank'])}. {row['region_name']}（{get_city_chinese_name(row['region_name'])}）："
                f"{row['start_rent']:.2f} -> {row['end_rent']:.2f}，"
                f"涨额 {row['rent_change']:.2f}，涨幅 {row['growth_rate']:.2f}%"
                if get_city_chinese_name(row["region_name"])
                else f"{int(row['rank'])}. {row['region_name']}："
                     f"{row['start_rent']:.2f} -> {row['end_rent']:.2f}，"
                     f"涨额 {row['rent_change']:.2f}，涨幅 {row['growth_rate']:.2f}%"
            )
            for _, row in result_df.iterrows()
        )

        return (
            f"{start_year}-{start_month_num:02d} 到 {end_year}-{end_month_num:02d} 租金涨幅排行榜 Top {top_n}：\n"
            f"{ranking_text}\n\n"
            f"口径说明：仅统计 region_type = msa 的城市/都会区；"
            f"要求城市在起始月份和结束月份都有可用 rent，且起始租金大于 0；"
            f"本次有效城市数 {valid_city_count}，过滤城市数 {filtered_city_count}；"
            f"排行按百分比涨幅从高到低排序，缺失值未填充。"
        )

    except Exception as e:
        logger.error(f"[指定时间段涨幅排行]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"指定时间段涨幅排行查询失败，错误信息为：{str(e)}"


@tool(description="查询租金 CSV 长表的数据覆盖情况。适用于用户问“数据覆盖到什么时候”“有多少城市”“有哪些年份”“缺失值多不多”“数据范围是什么”等问题。"
                  "该工具不需要输入参数，会返回总记录数、时间范围、MSA城市数量、州数量、美国整体记录数量、租金缺失情况，以及每年的覆盖月份数、城市数和可用租金记录数。")
def data_coverage_query() -> str:
    """
    Returns:
        CSV 长表的数据覆盖情况说明
    """
    try:
        df = load_rent_data()

        if df.empty:
            return "租金 CSV 数据为空，无法查询数据覆盖情况。"

        df["date"] = pd.to_datetime(df["date"], errors="coerce")

        total_record_count = len(df)
        valid_date_df = df.dropna(subset=["date"])

        if valid_date_df.empty:
            return "租金 CSV 中没有可解析的 date 字段，无法查询时间覆盖范围。"

        start_date = valid_date_df["date"].min()
        end_date = valid_date_df["date"].max()

        region_count = df["region_name"].nunique()
        region_type_text = "\n".join(
            f"- {region_type}：{count} 条记录"
            for region_type, count in df["region_type"].value_counts(dropna=False).items()
        )

        msa_df = df[df["region_type"] == "msa"].copy()
        country_df = df[
            (df["region_type"] == "country")
            & (df["region_name"] == "United States")
        ].copy()

        msa_city_count = msa_df["region_name"].nunique()
        state_count = msa_df["state_name"].dropna().nunique()
        country_record_count = len(country_df)

        rent_available_count = df["rent"].notna().sum()
        rent_missing_count = df["rent"].isna().sum()
        rent_missing_rate = rent_missing_count / total_record_count * 100

        msa_rent_available_count = msa_df["rent"].notna().sum()
        msa_rent_missing_count = msa_df["rent"].isna().sum()
        msa_rent_missing_rate = (
            msa_rent_missing_count / len(msa_df) * 100
            if len(msa_df) > 0
            else 0
        )

        year_coverage_df = (
            msa_df.groupby("year")
            .agg(
                month_count=("month", "nunique"),
                city_count=("region_name", "nunique"),
                record_count=("region_name", "size"),
                available_rent_count=("rent", "count"),
            )
            .reset_index()
            .sort_values("year")
        )

        year_coverage_df["missing_rent_count"] = (
            year_coverage_df["record_count"] - year_coverage_df["available_rent_count"]
        )

        year_coverage_text = "\n".join(
            f"{int(row['year'])}年：覆盖 {int(row['month_count'])} 个月，"
            f"{int(row['city_count'])} 个MSA，"
            f"可用租金记录 {int(row['available_rent_count'])} 条，"
            f"缺失 {int(row['missing_rent_count'])} 条"
            for _, row in year_coverage_df.iterrows()
        )

        return (
            f"数据覆盖情况：\n"
            f"总记录数：{total_record_count} 条。\n"
            f"时间范围：{start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')}。\n"
            f"地区数量：{region_count} 个 region_name。\n"
            f"MSA城市/都会区数量：{msa_city_count} 个。\n"
            f"覆盖州数量：{state_count} 个。\n"
            f"美国整体 United States 记录数：{country_record_count} 条。\n\n"
            f"region_type 分布：\n{region_type_text}\n\n"
            f"租金字段覆盖：\n"
            f"- 全表可用 rent：{rent_available_count} 条，缺失 {rent_missing_count} 条，缺失率 {rent_missing_rate:.2f}%。\n"
            f"- MSA可用 rent：{msa_rent_available_count} 条，缺失 {msa_rent_missing_count} 条，缺失率 {msa_rent_missing_rate:.2f}%。\n\n"
            f"按年份的 MSA 覆盖情况：\n{year_coverage_text}\n\n"
            f"口径说明：本工具只统计 CSV 长表已有记录，不填充缺失值；"
            f"城市类分析默认使用 region_type = msa，United States 单独作为美国整体基准。"
        )

    except Exception as e:
        logger.error(f"[数据覆盖情况查询]查询失败，错误信息为{str(e)}", exc_info=True)
        return f"数据覆盖情况查询失败，错误信息为：{str(e)}"


# if __name__ == '__main__':
#     result = city_rent_trend("洛杉矶")
#     print(result)
