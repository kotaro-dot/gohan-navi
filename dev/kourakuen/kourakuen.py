# --- 幸楽苑（価格・栄養・写真とも公式のグランドメニュー） ---
# ノートブックの共通セルの get() / re / BeautifulSoup を使う
# 一覧 stores.kourakuen.co.jp/grandmenu の li.c-menuListItem（.c-menuListTitle・.c-menuListPriceNum・img＝../grandmenu/opImage.php?id=…）
#   見出し（おすすめ・醤油らーめん・…・もう一品・デザート…）は li の前の見出しから取る
# 商品ページ /grandmenu/info.html?id=… の「栄養成分表」（dl.menuDataTable：熱量・たんぱく質・脂質・炭水化物・食塩相当量、食物繊維なし）
# キッズ・お酒のセット・ドリンク・アルコール・お持ち帰り、薬味・トッピング（もう一品の130円以下。味玉だけ残す）は除く
from urllib.parse import urljoin
KR2 = "https://stores.kourakuen.co.jp/grandmenu/"
KR2_SKIP = re.compile(r"キッズ|お酒のセット|ドリンク|アルコール|お持ち帰り")


def kk_head(li):
    e = li
    while e is not None:
        p = e.find_previous_sibling()
        while p is not None:
            if p.name in ("h1", "h2", "h3", "h4") or re.search(r"title|heading", " ".join(p.get("class") or []), re.I):
                return p.get_text(strip=True)
            p = p.find_previous_sibling()
        e = e.parent
    return ""


def kk_role(head, name):
    if head == "デザート": return "デザート"
    if head == "もう一品":
        if "餃子" in name: return "餃子"
        if re.search(r"チャーハン|丼|カレー|ライス", name): return "ごはん"
        return "サイド"
    return "メイン"


def kk_fetch():
    soup = BeautifulSoup(get(KR2) or "", "html.parser")
    items, seen = [], set()
    for li in soup.select("li.c-menuListItem"):
        head = kk_head(li)
        t = li.select_one(".c-menuListTitle"); pn = li.select_one(".c-menuListPriceNum"); a = li.select_one("a")
        if not t or not pn or not a or KR2_SKIP.search(head): continue
        name = re.sub(r"\s+", " ", t.get_text(" ", strip=True)); price = int(pn.get_text().replace(",", ""))
        if name in seen or re.search(r"お子様|中華スープセット", name): continue
        if head == "もう一品" and price <= 130 and "味玉" not in name: continue
        seen.add(name)
        url = urljoin(KR2, a.get("href", ""))
        h = BeautifulSoup(get(url) or "", "html.parser")
        nut = {}
        for dl in h.select("dl.menuDataTable"):
            dt, dd = dl.select_one("dt"), dl.select_one("dd")
            if dt and dd:
                m = re.search(r"[\d,.]+", dd.get_text())
                if m: nut[dt.get_text(strip=True)] = float(m.group().replace(",", ""))
        if "熱量" not in nut: print("  栄養なし:", name); continue
        img = li.select_one("img")
        role = kk_role(head, name)
        items.append({"id": "kk-" + (re.search(r"id=(\d+)", url) or [None, name])[1], "name": name, "displayName": name, "price": price,
                      "kcal": nut.get("熱量"), "p": nut.get("たんぱく質"), "f": nut.get("脂質"), "c": nut.get("炭水化物"),
                      "salt": nut.get("食塩相当量"), "fiber": None, "cat": head, "role": role, "daypart": [],
                      "rice": role == "ごはん" or bool(re.search(r"チャーハン|丼|ライス", name)),
                      "img": urljoin(KR2, img.get("src", "")) if img else ""})
        time.sleep(0.3)
    return items
