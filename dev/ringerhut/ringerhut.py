# --- リンガーハット（栄養は公式の「アレルギー・栄養価情報」の表、価格・写真は商品ページ） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# 価格は RH_ZONE = "special"（東京23区などの「特別価格」）か "standard"（標準価格）。ふつうの量と「麺少なめ」を1品ずつ
import unicodedata
from urllib.parse import urljoin
RH = "https://www.ringerhut.jp"
RH_CATS = ["champon", "saraudon", "seafood", "yasai", "gyoza_teishoku", "side", "seasonal"]
RH_MAIN = {"champon", "saraudon", "seafood", "yasai", "gyoza_teishoku", "seasonal"}
# 商品ページの名前 → 栄養の表の名前
RH_ALIAS = {"鶏白湯ちゃんぽん": "鶏白湯長崎ちゃんぽん", "海鮮ちゃんぽん<海老スープ>": "海鮮ちゃんぽん海老スープ",
            "食べるミルクセーキ(プレーン)": "ミルクセーキ(小)", "杏仁豆腐(ブルーベリー)": "杏仁豆腐",
            "食べるミルクセーキ(ブルーベリー)": "ミルクセーキ(小)+ブルーベリートッピング10gあたり"}


def rh_norm(s):
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", s or "")).replace("＜", "<").replace("＞", ">")


def rh_table():
    html = get(f"{RH}/quality/allergy-nutrition_value/")
    soup = BeautifulSoup(html or "", "html.parser")
    idx = {}
    for tr in soup.select("tr"):
        td = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])][:6]
        if len(td) < 6 or num(td[1]) is None: continue
        v = [num(x) for x in td[1:6]]
        if any(x is None for x in v): continue
        idx.setdefault(rh_norm(td[0]), {"kcal": v[0], "salt": v[1], "p": v[2], "f": v[3], "c": v[4]})   # 列はエネルギー・食塩・たんぱく質・脂質・炭水化物
    return idx


def rh_nut(idx, name):
    n = RH_ALIAS.get(rh_norm(name), rh_norm(name))
    parts = n.split("+")
    vs = [idx.get(p) for p in parts]
    if any(v is None for v in vs): return None
    return {k: round(sum(v[k] for v in vs), 1) for k in ("kcal", "p", "f", "c", "salt")}


def rh_gyoza_name(name):
    """「ぎょうざ 7個定食（ごはん）」→ 表の「ぎょうざ7個定食」（にんにくなし。にんにくありは一部店舗のみなので使わない）"""
    n = rh_norm(name)
    m = re.match(r"^ぎょうざ(\d+)個定食\((ごはん|半チャーハン)\)$", n)
    if m: return f"ぎょうざ{m.group(1)}個定食" + ("(半チャーハン)" if m.group(2) == "半チャーハン" else "")
    return n


def rh_page(url):
    html = get(url)
    if not html: return None
    soup = BeautifulSoup(html, "html.parser")
    art = soup.select_one("article") or soup
    h = art.select_one("h1, h2.menu-ttl, .ttl") or soup.select_one("h1, h2.menu-ttl, .ttl")
    name = h.get_text(" ", strip=True) if h else ""
    t = re.sub(r"\s+", " ", art.get_text(" ", strip=True))
    img = next((urljoin(url, i.get("data-src") or i.get("src")) for i in art.select("img") if "mainimage" in (i.get("data-src") or i.get("src") or "")), "")
    return {"name": name, "text": t, "img": img}


def rh_price(t):
    """店内の価格（特別価格があり RH_ZONE が special ならそちら）と、麺少なめ・スモールの値引き"""
    i = t.find("店内")
    if i < 0: return None, None
    seg = t[i:]
    m = re.search(r"標準価格\s*(特別価格|都心価格)?\s*([\d,]+)\s*円(?:\s*([\d,]+)\s*円)?", seg)
    if not m: return None, None
    std, alt = int(m.group(2).replace(",", "")), (int(m.group(3).replace(",", "")) if m.group(3) else None)
    price = alt if (alt and m.group(1) == "特別価格" and RH_ZONE == "special") else std
    s = re.search(r"(麺少なめ|スモール)(?:\s*[（(][^）)]*[）)])?\s*[\d,]+\s*kcal\s*[－\-−]\s*(\d+)\s*円", seg)
    return price, (s.group(1), int(s.group(2))) if s else None


def rh_role(cat, name):
    n = rh_norm(name)
    if cat in RH_MAIN: return "メイン"
    if re.search(r"^(半チャーハン|ごはん)$", n): return "ごはん"
    if re.search(r"ミルクセーキ|杏仁", n): return "デザート"
    return "サイド"


def rh_fetch():
    idx = rh_table()
    print(f"  栄養の表: {len(idx)}行")
    items, seen, miss = [], set(), []
    for cat in RH_CATS:
        html = get(f"{RH}/menu/{cat}/")
        if not html: continue
        art = BeautifulSoup(html, "html.parser").select_one("article")
        links = []
        for a in (art.select("a[href]") if art else []):
            u = urljoin(f"{RH}/menu/{cat}/", a["href"]).split("#")[0]
            if re.match(rf"{RH}/menu/[^/]+/[^/]+/$", u) and u not in links: links.append(u)
        print(f"  {cat}: {len(links)}品")
        for u in links:
            if u in seen: continue
            seen.add(u)
            pg = rh_page(u)
            if not pg or not pg["name"]: continue
            t = pg["text"]
            # 一部の店だけの商品（〜店のみで販売・都心価格・地域限定）と、1ページに2商品あるもの（かき2個/3個・しゅうまい1個/2個）は使わない
            if re.search(r"のみで販売|のみでの販売", t[:max(0, t.find("店内"))]) or "都心価格" in t or t.count("店内") > 1: continue
            price, small = rh_price(t)
            if not price: miss.append(pg["name"] + "（価格）"); continue
            base = rh_gyoza_name(pg["name"]) if "ぎょうざ" in pg["name"] else pg["name"]
            v = rh_nut(idx, base)
            if not v: miss.append(pg["name"]); continue
            role = rh_role(cat, pg["name"])
            slug = u.rstrip("/").split("/")[-1]
            common = {"name": pg["name"], "img": pg["img"], "url": u, "role": role, "fiber": None, "daypart": [],
                      "cat": cat if role == "メイン" else "side",
                      "rice": cat == "gyoza_teishoku", "miso": cat == "gyoza_teishoku"}   # ぎょうざ定食はごはん（または半チャーハン）・スープ・漬物付き
            items.append({**common, "id": f"rh-{slug}", "size": None, "price": price, **v})
            if small:
                vs = rh_nut(idx, base + " 麺少なめ")
                if vs: items.append({**common, "id": f"rh-{slug}-s", "size": small[0], "price": price - small[1], **vs})
    print("  栄養・価格が見つからなかったもの:", miss)
    return items
