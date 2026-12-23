"""无密钥教学规划器。依赖别名与 Pydantic，仅覆盖演示问法，由 agent.py 的 understand 调用。"""
import re

from planner.context import BRAND_ALIASES, CITY_ALIASES, COUNTRY_ALIASES
from schemas import Decision, QueryPatch

RULES = r"口径|规则|去重|如何统计|怎么统计|如何计算|怎么算|重复|为什么|区别|是什么|什么意思|来源|频率|字段|算一家|可以查询什么"
UNSUPPORTED = r"销量|收入|历史|上个月|去年|新增|市场份额|覆盖率|没有哪些|哪些城市没有|关店|天气|人口|预测|除了|排除|不要|不含"
NUMBERS = "零一二三四五六七八九十"


def mentions(message: str, aliases: dict[str, str]) -> list[str]:
    """按照提问顺序查找别名，保留品牌差值的方向。"""
    found = []
    for name, canonical in aliases.items():
        pattern = rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])" if name.isascii() else re.escape(name)
        match = re.search(pattern, message)
        if match:
            found.append((match.start(), canonical))
    return list(dict.fromkeys(value for _, value in sorted(found)))


def filters(text):
    """识别市场、品牌、城市和服务类型，不猜测多国聚合。"""
    countries = mentions(text, COUNTRY_ALIASES)
    cities = mentions(text, CITY_ALIASES)
    brands = mentions(text, BRAND_ALIASES)
    if len(countries) > 1 or len(cities) > 1:
        return None
    values = {}
    if countries:
        values["country_code"] = countries[0]
    if brands:
        values["brands"] = brands
    if cities:
        values["city"] = cities[0]
    if "不限城市" in text or "所有城市" in text:
        values["city"] = None
    if "全部类型" in text or ("销售" in text and "售后" in text):
        values["outlet_type"] = None
    elif re.search("售后|维修", text):
        values["outlet_type"] = "service"
    elif "销售" in text:
        values["outlet_type"] = "sales"
    return values


def action_fields(text, previous):
    """区分普通工具和四种分析动作。"""
    text = text.replace("前两", "前二")
    top = re.search(r"(?:前|top\s*)(\d+|[一二三四五六七八九十])", text)
    if "占比" in text or "比例" in text or "占全部" in text:
        return dict(action="rate", outlet_type=None)
    if "差值" in text or "相差" in text:
        return dict(action="gap")
    if re.search("同时|共同|都有", text):
        return dict(action="both")
    if top or "最多" in text or "排名" in text:
        n = top[1] if top else "5"
        return dict(action="top", limit=int(n) if n.isdigit() else NUMBERS.index(n))
    if re.search("支持哪些|有哪些国家|覆盖范围", text):
        return dict(action="coverage")
    if re.search("明细|地址|名单|列出|有哪些", text):
        return dict(action="list", group_by_city=False)
    grouped = bool(re.search("按.*城市|城市分布|各城市", text))
    if re.search("比较|对比", text) or (grouped and previous and previous.action == "compare"):
        return dict(action="compare", group_by_city=grouped)
    if grouped or re.search("多少|数量|几家|几个|统计|总数|分布", text):
        return dict(action="count", group_by_city=grouped)
    return {}


def follow_up(text, previous, changes):
    """识别省略条件的后续问题，以及比较时补全的第二个品牌。"""
    if not previous or previous.action == "coverage":
        return False
    refine = re.search(r"^(那|只看|改|再|然后|换成|不限|所有|按|和|与|列出)|呢[？?]?$", text)
    comparison = changes.get("action", previous.action) in {"compare", "gap", "both"}
    if comparison and len(previous.brands or []) == 1 and len(changes.get("brands", [])) == 1:
        changes["brands"] = list(dict.fromkeys(previous.brands + changes["brands"]))
        return True
    return bool(refine or ("action" not in changes and changes))


def unknown_words(task):
    """若去除已知条件和常用问法后仍有未知词，先澄清，避免扩大查询范围。"""
    for word in sorted(COUNTRY_ALIASES.keys() | CITY_ALIASES.keys() | BRAND_ALIASES.keys(), key=len, reverse=True):
        task = task.replace(word, "")
    rest = re.sub(
        r"经销商|进销商|网点数(?!量)|网点|门店|数量|总数|多少|几家|几个|城市|排名|最多|统计|分布|列出|明细|地址|名单|"
        r"哪些|比较|对比|同时|共同|差值|相差|降序|排序|查询|一下|仅看|只看|改成|换成|然后|不限|全部|所有|"
        r"占全部|销售|售后|维修|能力|服务|类型|支持|覆盖范围|国家|品牌|占比|比例|拥有|具有|提供|具备|按照|"
        r"展示|分别|结果|一共|各|市|请|问|想|知道|帮|我|查|找|的|在|有|共|家|按|和|与|及|那|呢|改|再|都|看|个|多少|是|"
        r"top|前|[一二两三四五六七八九十0-9，,。.!！?？：:、\s]", "", task,
    )
    return bool(rest)


async def demo_planner(message, previous):
    """离线识别显式条件，复杂自然语言交给可选的 Qwen 模式。"""
    text = message.casefold().strip()
    if re.search(UNSUPPORTED, text):
        return Decision(intent="unsupported")
    knowledge = bool(re.search(RULES, text))
    if knowledge and not re.search("多少|几家|列出|前[一二两三四五六七八九十0-9]|最多|比较|对比", text):
        return Decision(intent="knowledge")
    task = re.split(r"[？?，,。]|并解释|并说明", text)[0] if knowledge else text
    changes = filters(task)
    if changes is None:
        return Decision(intent="unsupported")
    changes.update(action_fields(task, previous))
    if not 1 <= changes.get("limit", 1) <= 50:
        return Decision(intent="clarify", question="请输入 1 到 50 之间的排名数量。")
    if unknown_words(task):
        return Decision(intent="clarify", question="离线模式无法识别该条件，请参考示例。")
    refine = follow_up(task, previous, changes)
    if not changes or ("action" not in changes and not refine):
        return Decision(intent="clarify", question="请说明国家及要查询的网点信息。")
    return Decision(intent="refine" if refine else "new", changes=QueryPatch(**changes), knowledge=knowledge)
