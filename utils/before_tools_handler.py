import pandas as pd
from utils.paths import get_abs_path

# 城市名称映射
city_name_mapping = {
    "美国": "United States",
    "全美": "United States",
    "纽约": "New York, NY",
    "洛杉矶": "Los Angeles, CA",
    "芝加哥": "Chicago, IL",
    "达拉斯": "Dallas, TX",
    "休斯顿": "Houston, TX",
    "华盛顿": "Washington, DC",
    "费城": "Philadelphia, PA",
    "迈阿密": "Miami, FL",
    "亚特兰大": "Atlanta, GA",
    "波士顿": "Boston, MA",
    "凤凰城": "Phoenix, AZ",
    "旧金山": "San Francisco, CA",
    "河滨": "Riverside, CA",
    "底特律": "Detroit, MI",
    "西雅图": "Seattle, WA",
    "明尼阿波利斯": "Minneapolis, MN",
    "圣地亚哥": "San Diego, CA",
    "坦帕": "Tampa, FL",
    "丹佛": "Denver, CO",
    "巴尔的摩": "Baltimore, MD",
    "圣路易斯": "St. Louis, MO",
    "奥兰多": "Orlando, FL",
    "夏洛特": "Charlotte, NC",
    "圣安东尼奥": "San Antonio, TX",
    "波特兰": "Portland, OR",
    "萨克拉门托": "Sacramento, CA",
    "匹兹堡": "Pittsburgh, PA",
    "辛辛那提": "Cincinnati, OH",
    "奥斯汀": "Austin, TX",
    "拉斯维加斯": "Las Vegas, NV",
    "堪萨斯城": "Kansas City, MO",
    "哥伦布": "Columbus, OH",
    "印第安纳波利斯": "Indianapolis, IN",
    "克利夫兰": "Cleveland, OH",
    "圣何塞": "San Jose, CA",
    "纳什维尔": "Nashville, TN",
    "杰克逊维尔": "Jacksonville, FL",
    "密尔沃基": "Milwaukee, WI",
    "俄克拉荷马城": "Oklahoma City, OK",
    "罗利": "Raleigh, NC",
    "孟菲斯": "Memphis, TN",
    "里士满": "Richmond, VA",
    "路易斯维尔": "Louisville, KY",
    "新奥尔良": "New Orleans, LA",
    "盐湖城": "Salt Lake City, UT",
    "哈特福德": "Hartford, CT",
    "布法罗": "Buffalo, NY",
    "伯明翰": "Birmingham, AL",
    "罗切斯特": "Rochester, NY",
    "图森": "Tucson, AZ",
    "檀香山": "Urban Honolulu, HI",
    "塔尔萨": "Tulsa, OK",
    "弗雷斯诺": "Fresno, CA",
    "奥马哈": "Omaha, NE",
    "阿尔伯克基": "Albuquerque, NM",
    "贝克斯菲尔德": "Bakersfield, CA",
    "奥尔巴尼": "Albany, NY",
    "诺克斯维尔": "Knoxville, TN",
    "巴吞鲁日": "Baton Rouge, LA",
    "埃尔帕索": "El Paso, TX",
    "查尔斯顿": "Charleston, SC",
    "博伊西": "Boise City, ID",
    "科罗拉多斯普林斯": "Colorado Springs, CO",
}

# 城市英文名称中文映射
city_english_name_mapping = {
    english_name: chinese_name
    for chinese_name, english_name in city_name_mapping.items()
    if english_name != "United States"
}

city_english_name_mapping["United States"] = "美国整体"

# 州名称映射
state_name_mapping = {
    "阿拉巴马": "AL",
    "阿拉巴马州": "AL",
    "阿拉斯加": "AK",
    "阿拉斯加州": "AK",
    "亚利桑那": "AZ",
    "亚利桑那州": "AZ",
    "阿肯色": "AR",
    "阿肯色州": "AR",
    "加利福尼亚": "CA",
    "加利福尼亚州": "CA",
    "加州": "CA",
    "科罗拉多": "CO",
    "科罗拉多州": "CO",
    "康涅狄格": "CT",
    "康涅狄格州": "CT",
    "特拉华": "DE",
    "特拉华州": "DE",
    "华盛顿特区": "DC",
    "哥伦比亚特区": "DC",
    "佛罗里达": "FL",
    "佛罗里达州": "FL",
    "佐治亚": "GA",
    "乔治亚": "GA",
    "佐治亚州": "GA",
    "乔治亚州": "GA",
    "夏威夷": "HI",
    "夏威夷州": "HI",
    "爱达荷": "ID",
    "爱达荷州": "ID",
    "伊利诺伊": "IL",
    "伊利诺伊州": "IL",
    "印第安纳": "IN",
    "印第安纳州": "IN",
    "爱荷华": "IA",
    "爱荷华州": "IA",
    "堪萨斯": "KS",
    "堪萨斯州": "KS",
    "肯塔基": "KY",
    "肯塔基州": "KY",
    "路易斯安那": "LA",
    "路易斯安那州": "LA",
    "缅因": "ME",
    "缅因州": "ME",
    "马里兰": "MD",
    "马里兰州": "MD",
    "马萨诸塞": "MA",
    "马萨诸塞州": "MA",
    "麻省": "MA",
    "密歇根": "MI",
    "密歇根州": "MI",
    "明尼苏达": "MN",
    "明尼苏达州": "MN",
    "密西西比": "MS",
    "密西西比州": "MS",
    "密苏里": "MO",
    "密苏里州": "MO",
    "蒙大拿": "MT",
    "蒙大拿州": "MT",
    "内布拉斯加": "NE",
    "内布拉斯加州": "NE",
    "内华达": "NV",
    "内华达州": "NV",
    "新罕布什尔": "NH",
    "新罕布什尔州": "NH",
    "新泽西": "NJ",
    "新泽西州": "NJ",
    "新墨西哥": "NM",
    "新墨西哥州": "NM",
    "纽约州": "NY",
    "北卡罗来纳": "NC",
    "北卡罗来纳州": "NC",
    "北卡": "NC",
    "北达科他": "ND",
    "北达科他州": "ND",
    "俄亥俄": "OH",
    "俄亥俄州": "OH",
    "俄克拉荷马": "OK",
    "俄克拉荷马州": "OK",
    "俄勒冈": "OR",
    "俄勒冈州": "OR",
    "宾夕法尼亚": "PA",
    "宾夕法尼亚州": "PA",
    "罗德岛": "RI",
    "罗德岛州": "RI",
    "南卡罗来纳": "SC",
    "南卡罗来纳州": "SC",
    "南卡": "SC",
    "南达科他": "SD",
    "南达科他州": "SD",
    "田纳西": "TN",
    "田纳西州": "TN",
    "得克萨斯": "TX",
    "得克萨斯州": "TX",
    "德克萨斯": "TX",
    "德克萨斯州": "TX",
    "德州": "TX",
    "犹他": "UT",
    "犹他州": "UT",
    "佛蒙特": "VT",
    "佛蒙特州": "VT",
    "弗吉尼亚": "VA",
    "弗吉尼亚州": "VA",
    "华盛顿州": "WA",
    "西弗吉尼亚": "WV",
    "西弗吉尼亚州": "WV",
    "威斯康星": "WI",
    "威斯康星州": "WI",
    "怀俄明": "WY",
    "怀俄明州": "WY",
}

# 州缩写中文名称映射
state_code_name_mapping = {
    "AL": "阿拉巴马州",
    "AK": "阿拉斯加州",
    "AZ": "亚利桑那州",
    "AR": "阿肯色州",
    "CA": "加利福尼亚州",
    "CO": "科罗拉多州",
    "CT": "康涅狄格州",
    "DE": "特拉华州",
    "DC": "华盛顿特区",
    "FL": "佛罗里达州",
    "GA": "佐治亚州",
    "HI": "夏威夷州",
    "ID": "爱达荷州",
    "IL": "伊利诺伊州",
    "IN": "印第安纳州",
    "IA": "爱荷华州",
    "KS": "堪萨斯州",
    "KY": "肯塔基州",
    "LA": "路易斯安那州",
    "ME": "缅因州",
    "MD": "马里兰州",
    "MA": "马萨诸塞州",
    "MI": "密歇根州",
    "MN": "明尼苏达州",
    "MS": "密西西比州",
    "MO": "密苏里州",
    "MT": "蒙大拿州",
    "NE": "内布拉斯加州",
    "NV": "内华达州",
    "NH": "新罕布什尔州",
    "NJ": "新泽西州",
    "NM": "新墨西哥州",
    "NY": "纽约州",
    "NC": "北卡罗来纳州",
    "ND": "北达科他州",
    "OH": "俄亥俄州",
    "OK": "俄克拉荷马州",
    "OR": "俄勒冈州",
    "PA": "宾夕法尼亚州",
    "RI": "罗德岛州",
    "SC": "南卡罗来纳州",
    "SD": "南达科他州",
    "TN": "田纳西州",
    "TX": "德克萨斯州",
    "UT": "犹他州",
    "VT": "佛蒙特州",
    "VA": "弗吉尼亚州",
    "WA": "华盛顿州",
    "WV": "西弗吉尼亚州",
    "WI": "威斯康星州",
    "WY": "怀俄明州",
}

# 加载数据
def load_rent_data():
    return pd.read_csv(get_abs_path("data/rent_long.csv"))

# 解析查询的月份
def parse_query_month(month: str):
    month = month.strip()
    month = month.replace("年", "-").replace("月", "")
    month = month.replace("/", "-")

    dt = pd.to_datetime(month, errors="coerce")
    if pd.isna(dt):
        return None, None

    return dt.year, dt.month

# 解析查询的年份
def parse_query_year(year: str):
    year = str(year).strip()
    year = year.replace("年", "")

    if not year.isdigit():
        return None

    return int(year)

# 标准化城市名称
def normalize_city_name(city: str):
    city = city.strip()
    return city_name_mapping.get(city, city)

# 获取城市中文名称
def get_city_chinese_name(city_name: str):
    city_name = str(city_name).strip()
    return city_english_name_mapping.get(city_name, "")

# 标准化州名称
def normalize_state_name(state: str):
    state = state.strip()
    return state_name_mapping.get(state, state.upper())

# 获取州中文名称
def get_state_chinese_name(state_name: str):
    state_name = str(state_name).strip().upper()
    return state_code_name_mapping.get(state_name, state_name)
