# --- 日高屋（価格・写真・カロリー・食塩は公式の商品ページ、PFCは外部サイトの推定値） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# 公式：メニュー一覧（/hits/ja/menu/1/list/<カテゴリ>.html）→ 商品ページ（/hits/ja/menu/1/detail/<id>.html）
#   商品ページに「カロリー 826kcal」「塩分相当量 8.6g」、写真は /hits/outimages/picture/<uuid>（alt が商品名）
# PFC：公式の表示がないので、材料と量の見積もり（dev/estimate/recipes.py）と日本食品標準成分表から計算した推定値を使う
#   （サイゼリヤと同じ。共通セルの load_estimates() / est_apply()）
import unicodedata
from urllib.parse import urljoin
HD = "https://hidakaya.hiday.co.jp"
# 1 ラーメン / 2 セット / 3 定食 / 4 単品 / 5 おつまみ（6 ドリンク・7 テイクアウト・8 トッピングは使わない）
HD_CATS = {1: "ramen", 2: "set", 3: "teishoku", 4: "single", 5: "otsumami"}


def hd_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"AI推定$", "", s)
    s = re.sub(r"【[^】]*】", "", s)
    return re.sub(r"[\s・･]", "", s)


def hd_role(cat, name):
    if cat in ("ramen", "set", "teishoku"): return "メイン"
    if cat == "single":
        if re.search(r"^(半チャーハン|半ライス|ライス|ライス大盛|やきとり丼|ライスセット)", name): return "ごはん"
        if re.search(r"杏仁", name): return "デザート"
        if re.search(r"^スープ$", name): return "汁物"
        return "メイン"                      # チャーハン・天津飯・炒め物の単品など
    return "サイド"                          # おつまみ（餃子・唐揚げ・冷奴 など）


def hd_rice(cat, name):
    """ごはん（チャーハン・丼を含む）が付いているか"""
    if cat == "teishoku": return True
    if cat == "set": return bool(re.search(r"チャーハン|丼|ライス", name))
    if cat == "single": return bool(re.search(r"チャーハン|炒飯|天津飯|中華丼|丼|ライス", name))
    return False


def hd_fetch():
    est = load_estimates("hidakaya")
    print(f"  推定PFCのレシピ: {len(est)}品")
    items, seen, nopfc = [], set(), []
    for k, cat in HD_CATS.items():
        soup = BeautifulSoup(get(f"{HD}/hits/ja/menu/1/list/{k}.html") or "", "html.parser")
        links = []
        for a in soup.select('a[href*="/detail/"]'):
            t = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
            m = re.match(r"(.+?)\s*([\d,]+)\s*円", t)
            if m: links.append((m.group(1).strip(), int(m.group(2).replace(",", "")), urljoin(f"{HD}/hits/ja/menu/1/list/", a["href"])))
        print(f"  {cat}: {len(links)}品")
        for name, price, u in links:
            if u in seen: continue
            seen.add(u)
            if re.search(r"店舗限定|お子さま", name): continue       # 一部店舗だけの商品・子ども向けは除く
            h = get(u)
            if not h: continue
            s2 = BeautifulSoup(h, "html.parser")
            for x in s2(["script", "style"]): x.decompose()
            t = re.sub(r"\s+", " ", s2.get_text(" ", strip=True))
            mk = re.search(r"カロリー\s*([\d.,]+)\s*kcal", t)
            ms = re.search(r"塩分相当量\s*([\d.]+)\s*g", t)
            if not mk: continue
            kcal = num(mk.group(1))
            disp = re.sub(r"【[^】]*】", "", name).strip()
            img = ""
            for im in s2.select("img"):
                src = im.get("src") or ""
                if "/outimages/" in src and hd_norm(im.get("alt")) == hd_norm(name):
                    img = urljoin(HD, src); break
            items.append({"id": "hd-" + re.search(r"detail/([^/]+)\.html", u).group(1), "name": disp, "size": None,
                          "price": price, "kcal": kcal,
                          "salt": num(ms.group(1)) if ms else None,
                          "cat": cat, "role": hd_role(cat, disp), "rice": hd_rice(cat, disp),
                          "miso": cat == "teishoku",                    # 定食はライス・スープ付き
                          "daypart": [], "img": img, "url": u})
            est_apply(items[-1], est_get(est, disp))
            if items[-1]["p"] is None: nopfc.append(f'{disp}（{items[-1]["pfc_source"]}）')
    print("  推定PFCを付けられなかったもの（提案には使わない）:", nopfc)
    return items
