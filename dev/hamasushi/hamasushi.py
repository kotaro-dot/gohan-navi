# --- はま寿司（価格・写真は公式のメニューページ、カロリーは公式PDF「アレルゲン一覧表(店内)」、PFCは材料からの推定） ---
# ノートブックの共通セルの get() / re / BeautifulSoup / load_pdfdata() / pdf_norm() / load_estimates() / est_get() / est_apply() を使う
# /menu/ の .men-products-item：.men-products-item__text が「名前<br>(2行目)<br>110円（税込121円）」、写真は img の data-src
#   写真のフォルダ（fair・nigiri・gunkan・side・dessert・local・takeout）で種類がわかる。local（地域限定）・takeout（持ち帰り）は使わない
# カロリーは dev/pdfdata/hamasushi.json（PDFから読んだ一覧）。名前の前の「(北海道以外)」などは、関東で出るほうを選ぶ
# 価格は通常店（都市型店舗は別の価格表）
from urllib.parse import urljoin
HM = "https://www.hama-sushi.co.jp"
HM_SKIP = re.compile(r"ビール|ハイボール|日本酒|焼酎|サワー|梅酒|オールフリー|吟醸|コーラ|カルピス|ファンタ|スプライト|烏龍茶|Qoo|ジュース|コーヒー（|ラテ|フロート|追加トッピング|お子様|キッズ|〆シャリ")


HM_ALIAS = {"直火焼き牛カルビ": "牛カルビ", "直火焼き牛カルビマヨ": "牛カルビマヨ", "三色だんごこしあん入り": "三色だんご"}


def hm_key(s):
    k = re.sub(r"[()（）※]", "", pdf_norm(s))
    return HM_ALIAS.get(k, k)


def hm_pdf_index():
    """PDFの行 → 名前（地域の前置きを除いた形）ごとに、関東で出るほうを1つ選ぶ"""
    idx = {}
    for r in load_pdfdata("hamasushi", rows=True):
        m = re.match(r"^\(([^)]*)\)(.*)$", pdf_norm(r["name"]))
        region, base = (m.group(1), m.group(2)) if m else ("", pdf_norm(r["name"]))
        ok = (not region) or ("以外" in region and not re.search(r"関東|東北", region)) or re.search(r"関東|一部店舗", region)
        if not ok: continue
        cat = r.get("cat", "").strip("（）()")
        if cat in ("ドリンク", "アルコール", "卓上調味料", "はまっこセット", "はまカフェ"): continue
        idx.setdefault(hm_key(base), r)
    return idx


def hm_role(folder, cat, name):
    if folder in ("nigiri", "gunkan") or cat in ("にぎり", "軍艦", "つつみ", "細巻き", "すし"): return "寿司"
    if folder == "dessert" or cat == "デザート": return "デザート"
    if re.search(r"うどん|そば|ラーメン|担々麺", name): return "麺"
    if re.search(r"みそ汁|とん汁$|茶碗蒸し", name): return "汁物"
    return "サイド"


def hm_fetch():
    idx, est = hm_pdf_index(), load_estimates("hamasushi")
    soup = BeautifulSoup(get(f"{HM}/menu/") or "", "html.parser")
    items, seen, miss = [], set(), []
    for it in soup.select(".men-products-item"):
        tx = it.select_one(".men-products-item__text"); img = it.select_one("img")
        src = (img.get("data-src") or img.get("src") or "") if img else ""
        folder = (re.search(r"/menu/img/([^/]+)/", src) or [None, ""])[1]
        if not tx or folder in ("local", "takeout"): continue
        text = tx.get_text("\n", strip=True)
        mp = re.search(r"税込([\d,]+)円", text)
        if not mp: continue
        name = re.sub(r"\s+", " ", " ".join(l for l in text.split("\n") if not re.search(r"\d+円", l))).strip()
        if not name or HM_SKIP.search(name) or name in seen: continue
        seen.add(name)
        r = idx.get(hm_key(name)) or next((v for k, v in idx.items() if len(k) >= 4 and k.startswith(hm_key(name))), None)
        if not r: miss.append(name); continue
        role = hm_role(folder, r.get("cat", "").strip("（）()"), name)
        cat = "gunkan" if (role == "寿司" and (folder == "gunkan" or "軍艦" in r.get("cat", ""))) else folder
        item = {"id": "hm-" + re.sub(r"\W", "", src.split("/")[-1].split(".")[0]), "name": name, "displayName": name,
                "price": int(mp.group(1).replace(",", "")), "kcal": r["kcal"], "salt": None, "role": role, "cat": cat,
                "daypart": [], "img": urljoin(HM, src)}
        est_apply(item, est_get(est, r["name"]))
        items.append(item)
    print("  PDFにないもの:", miss)
    print("  推定PFCなし:", [i["name"] for i in items if i.get("p") is None])
    return items
