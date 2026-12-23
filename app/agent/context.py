"""查询条件的归一化与继承。使用 QueryPatch，由路由校验和离线识别调用。"""
from app.schemas import QueryPatch

COUNTRY_ALIASES = {
    "德国": "DE", "germany": "DE", "de": "DE",
    "法国": "FR", "france": "FR", "fr": "FR",
    "英国": "GB", "uk": "GB", "gb": "GB",
    "意大利": "IT", "italy": "IT", "it": "IT", "西班牙": "ES", "es": "ES", "spain": "ES", "中国": "CN", "美国": "US", "日本": "JP",
}
BRAND_ALIASES = {
    "比亚迪": "BYD", "byd": "BYD", "名爵": "MG", "mg": "MG",
    "丰田": "TOYOTA", "toyota": "TOYOTA", "大众": "VW", "特斯拉": "TESLA",
}
CITY_ALIASES = {
    **{city: city for city in ("罗马", "米兰", "都灵", "威尼斯", "佛罗伦萨", "那不勒斯", "博洛尼亚", "热那亚")},
    "柏林": "柏林", "berlin": "柏林", "汉堡": "汉堡", "hamburg": "汉堡",
    "慕尼黑": "慕尼黑", "munich": "慕尼黑", "巴黎": "巴黎", "paris": "巴黎",
    "里昂": "里昂", "lyon": "里昂", "伦敦": "伦敦", "马德里": "马德里", "瓦伦西亚": "瓦伦西亚", "巴塞罗那": "巴塞罗那",
}



def merge_context(decision, previous):
    """只合并本轮出现的字段，跨国清空城市，切换动作时丢弃旧分组。"""
    base = previous.model_dump(exclude_unset=True) if previous and decision.intent == "refine" else {}
    updates = decision.changes.model_dump(exclude_unset=True)
    if code := updates.get("country_code"):
        updates["country_code"] = COUNTRY_ALIASES.get(code.casefold(), code.upper())
    if city := updates.get("city"):
        updates["city"] = CITY_ALIASES.get(city.casefold(), city)
    if updates.get("brands"):
        brands = [BRAND_ALIASES.get(b.strip().casefold(), b.strip().upper()) for b in updates["brands"]]
        updates["brands"] = list(dict.fromkeys(filter(None, brands)))
    if "country_code" in updates and updates["country_code"] != base.get("country_code"):
        base.pop("city", None)
    if updates.get("action") and updates["action"] != base.get("action"):
        base.pop("group_by_city", None)
        base.pop("limit", None)
    if updates.get("action") == "rate":
        updates["outlet_type"] = None
    return QueryPatch.model_validate(base | updates)
