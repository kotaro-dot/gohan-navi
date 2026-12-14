# --- タリーズコーヒー（フード・スイーツ。栄養は公式「栄養成分情報」ページが読む公開のJSON、価格・写真は公式の商品ページ） ---
# ノートブックの共通セルの get() / re / json / BeautifulSoup を使う
# 栄養：api.tullys.co.jp/api/calories/food（公式 /menu/allergy/ のページが読み込む。キー不要）
#   items[]：item_category・names.display・nutritionInfo（energy・protein・fat・carbohydrate・salt_equivalent、食物繊維なし）
# 価格・写真：一覧 /menu/food/ ・ /menu/sweets/ の li a（p が名前、img が写真）→ 商品ページの「￥410（税込）」（店内飲食・持ち帰り同じ）
# 店舗限定（プライムファイブ・&TEA・病院・空港・〜限定）とパッケージ菓子・トッピングは除く
import unicodedata as _ud2, html as _html
from urllib.parse import urljoin
TL = "https://www.tullys.co.jp"
TL_NUT = "https://api.tullys.co.jp/api/calories/food"


def tl_key(s):
    s = _ud2.normalize("NFKC", _html.unescape(s or ""))
    return re.sub(r"[\s～〜~・()（）]", "", s)


def tl_role(cat, name):
    if re.search(r"サラダ", name) and "サンド" not in name: return "サイド"
    if re.search(r"サンドイッチ|ホットミール|パスタ|その他フード", cat): return "メイン"
    return "スイーツ"


def tl_fetch():
    try:
        nut = json.loads(get(TL_NUT) or "{}").get("items", [])
    except Exception as e:
        print("  栄養のJSONを読めませんでした:", e); return []
    idx = {}
    for it in nut:
        nm = it.get("names", {}).get("display", "")
        if re.search(r"限定|トッピング|パッケージ", nm + it.get("item_category", "")): continue
        idx.setdefault(tl_key(nm), it)
    items, seen, miss = [], set(), []
    for cat in ["food", "sweets"]:
        soup = BeautifulSoup(get(f"{TL}/menu/{cat}/") or "", "html.parser")
        for a in soup.select(f'li a[href*="/menu/{cat}/"]'):
            p = a.select_one("p"); href = a.get("href", "")
            if not p or not href.endswith(".html") or href in seen: continue
            seen.add(href)
            name = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
            it = idx.get(tl_key(name))
            if not it: miss.append(name); continue
            if re.search(r"パッケージ", it.get("item_category", "")): continue
            h = BeautifulSoup(get(urljoin(TL, href)) or "", "html.parser")
            m = re.search(r"[￥¥]\s*([\d,]+)\s*（税込）", h.get_text(" ", strip=True))
            if not m: miss.append(name + "（価格なし）"); continue
            n = it.get("nutritionInfo", {})
            fl = lambda k: float(n[k]) if re.fullmatch(r"[\d.]+", str(n.get(k, ""))) else None
            img = a.select_one("img")
            og = h.select_one('meta[property="og:image"]')
            items.append({"id": "tl-" + it.get("item_code", href), "name": name, "displayName": name,
                          "price": int(m.group(1).replace(",", "")), "kcal": fl("energy"), "p": fl("protein"), "f": fl("fat"),
                          "c": fl("carbohydrate"), "salt": fl("salt_equivalent"), "fiber": None,
                          "cat": it.get("item_category", "").split("／")[0], "role": tl_role(it.get("item_category", ""), name),
                          "daypart": [], "img": urljoin(TL, img.get("src", "")) if img else (og.get("content") if og else "")})
            time.sleep(0.3)
    print("  栄養が見つからなかったもの:", miss)
    return [i for i in items if i["kcal"] is not None]
