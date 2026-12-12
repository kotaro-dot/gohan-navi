# --- やよい軒（価格・写真・栄養〔食物繊維まで〕は商品ページ。ほっともっとと同じ会社で、作りも近い） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# メニューと価格は都道府県ごと。YK_PREF は都道府県の番号（13 = 東京都）。定食はごはん（白米）おかわり自由・みそ汁付き
import unicodedata
YK = "https://www.yayoiken.com"
YK_SKIP_SEC = re.compile(r"アルコール|お子様|アレルギー")
YK_SKIP = re.compile(r"テイクアウト|おかずのみ|お子様|タルタルソース|ビール|ハイボール|サワー")
YK_NUT = {"熱量": "kcal", "蛋白質": "p", "たんぱく質": "p", "脂質": "f", "炭水化物": "c", "食物繊維": "fiber", "食塩相当量": "salt"}


def yk_list():
    """メニュー一覧 → [(見出し, 商品ページURL, 一覧の名前)]"""
    html = get(f"{YK}/menu_list/index/{YK_PREF}")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    out, seen, sec = [], set(), ""
    for el in soup.find_all(["h2", "h3", "a"]):
        if el.name in ("h2", "h3"):
            sec = el.get_text(" ", strip=True); continue
        h = el.get("href") or ""
        if "/menu_list/view/" not in h: continue
        u = h if h.startswith("http") else YK + h
        if u in seen or YK_SKIP_SEC.search(sec): continue
        seen.add(u)
        out.append((sec, u, el.get_text(" ", strip=True)))
    return out


def yk_parse(html, url, sec):
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    name = unicodedata.normalize("NFKC", h1.get_text(" ", strip=True)) if h1 else ""
    if not name or YK_SKIP.search(name): return None
    pr = soup.select_one(".c-page-sub__menu-detail-price-num")
    price = int(num(pr.get_text(strip=True))) if pr and num(pr.get_text(strip=True)) else None
    if not price: return None
    nut = soup.select_one("#nutrition .c-tab__cont > li") or soup.select_one("#nutrition")
    if not nut: return None
    v = {}
    for dl in nut.select("dl"):
        dt, dd = dl.find("dt"), dl.find("dd")
        if not dt or not dd: continue
        lab = re.sub(r"[（(].*", "", unicodedata.normalize("NFKC", dt.get_text("", strip=True)))
        if lab in YK_NUT and num(dd.get_text(strip=True)) is not None: v[YK_NUT[lab]] = num(dd.get_text(strip=True))
    if not all(k in v for k in ("kcal", "p", "f", "c")): return None
    mid = re.search(r"/(\d+)/?$", url).group(1)
    return {"id": f"yk-{mid}", "name": name, "size": None, "price": price,
            "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "salt": v.get("salt"), "fiber": v.get("fiber"),
            "img": f"{YK}/files/menu_img/{mid}.jpg", "url": url, "sec": sec}


def yk_role(it):
    n = it["name"]
    if re.search(r"朝食$", n): return "メイン"
    if re.search(r"定食|御膳|丼|ちゃんぽん", n): return "メイン"
    if re.search(r"みそ汁|豚汁|貝汁|汁$", n): return "汁物"
    return "サイド"


def yk_fetch():
    items = []
    lst = yk_list()
    print(f"  一覧: {len(lst)}品")
    for sec, u, _ in lst:
        html = get(u)
        if not html: continue
        it = yk_parse(html, u, sec)
        if not it: continue
        role = yk_role(it)
        teishoku = role == "メイン" and re.search(r"定食|御膳|朝食", it["name"]) is not None
        it.update({"role": role, "cat": "morning" if it["name"].endswith("朝食") else ("main" if role == "メイン" else "side"),
                   "rice": role == "メイン" and not re.search(r"ちゃんぽん\(単品\)", it["name"]),
                   "miso": teishoku, "isMiso": role == "汁物",
                   "daypart": ["朝"] if it["name"].endswith("朝食") else []})
        it.pop("sec", None)
        items.append(it)
    return items
