# --- エクセルシオール カフェ（ドトールと同じ作り。価格・写真はメニューの商品ページ、栄養は公式の「アレルギー情報・栄養成分情報検索サイト」） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# 栄養サイト（allergy.doutor.co.jp）は robots.txt で自動取得を許可している（Allow: /）
# フード・ケーキのみ（パニーニ・エクセごはん・パスタ・スープ・モーニング・ケーキ）。モーニングセットの価格はドリンク込み、栄養はフードだけ（ブレンドコーヒーならほぼ0kcal）
import unicodedata
from urllib.parse import urljoin
DT = "https://www.doutor.co.jp"
EX_AL = "https://allergy.doutor.co.jp/allergy_check/excelsior_caffe"
EX_CATS = ["panini", "rice", "pasta", "soup", "morning", "sweets"]
EX_ALIAS = {}


def ex_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"【[^】]*】", "", s)
    s = re.sub(r"[\s・]", "", s).replace("〜", "~").replace("～", "~")
    s = s.replace("店舗限定", "")
    return EX_ALIAS.get(s, s)


def ex_nutrition():
    """栄養サイトのフード（2-2-）・デザート（2-3-）の全商品 → {正規化した名前: 栄養}"""
    idx = {}
    for cat in ["2-2-", "2-3-"]:
        html = get(f"{EX_AL}/search/?menu_category={cat}")
        soup = BeautifulSoup(html or "", "html.parser")
        links = list(dict.fromkeys(a["href"] for a in soup.select("a[href]") if "/item/detail/" in a["href"]))
        for u in links:
            h = get(urljoin(EX_AL + "/", u))
            if not h: continue
            s2 = BeautifulSoup(h, "html.parser")
            t = re.sub(r"\s+", " ", s2.get_text(" ", strip=True))
            m = re.search(r"エネルギー\s*([\d.]+)\s*kcal\s*たんぱく質\s*([\d.]+)\s*g\s*脂質\s*([\d.]+)\s*g\s*炭水化物\s*([\d.]+)\s*g\s*食塩相当量\s*([\d.]+)", t)
            h1 = s2.select_one("h1, h2, .item-name, .ttl")
            if not m or not h1: continue
            v = [float(x) for x in m.groups()]
            idx[ex_norm(h1.get_text(" ", strip=True))] = {"kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4]}
    return idx


def ex_role(cat, name):
    if cat == "sweets": return "デザート"
    if cat == "soup": return "汁物"      # スープ単品の価格・栄養（スーププレートのパンは入っていない）
    return "メイン"


def ex_fetch():
    idx = ex_nutrition()
    print(f"  栄養サイト: {len(idx)}品")
    items, seen, miss = [], set(), []
    for cat in EX_CATS:
        html = get(f"{DT}/exc/menu/list/{cat}.html")
        soup = BeautifulSoup(html or "", "html.parser")
        links = list(dict.fromkeys(urljoin(f"{DT}/exc/menu/list/", a["href"]) for a in soup.select("a[href]") if re.search(r"menu/detail/\d+\.html", a["href"])))
        print(f"  {cat}: {len(links)}品")
        for u in links:
            if u in seen: continue
            seen.add(u)
            h = get(u)
            if not h: continue
            s2 = BeautifulSoup(h, "html.parser")
            nm = s2.select_one("span.pnam-jp")
            name = nm.get_text(" ", strip=True) if nm else ""
            m = re.search(r"¥\s*([\d,]+)", s2.get_text(" ", strip=True))
            og = s2.select_one('meta[property="og:image"]')
            if not name or not m: continue
            v = idx.get(ex_norm(name))
            if not v: miss.append(name); continue
            disp = re.sub(r"【[^】]*】", "", name).strip()
            role = ex_role(cat, name)
            items.append({"id": "ex-" + re.search(r"(\d+)\.html", u).group(1), "name": disp, "size": None,
                          "price": int(m.group(1).replace(",", "")), **v, "fiber": None,
                          "cat": cat, "role": role, "img": og["content"] if og else "", "url": u,
                          "rice": False, "daypart": ["朝"] if cat == "morning" else [],
                          "withDrink": cat == "morning"})            # モーニング・セットはドリンク付きの価格
    print("  栄養が見つからなかったもの:", miss)
    return items
