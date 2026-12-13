# --- はなまるうどん（価格・写真は公式の商品ページ、栄養は公式PDF「メニューカロリー・アレルギー・原産地情報」） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / load_pdfdata() / pdf_norm() を使う
# 栄養PDFは dev/pdfdata/parse_pdfs.py で読み取って公開した dev/pdfdata/hanamaru.json（サイズ・カロリーつき）
# 一覧 /menu/ の「詳しくみる」→ 商品ページ /menu/<NN_N>.html：<title> の「|」の前が商品名、
#   「小580円（税込）/ 404kcal 中770円（税込）/ 686kcal …」、写真は /assets/img/menu/single/kv-item-<NN_N>.png
# 結びつけ：PDFの行のうち、カロリーが同じで名前が重なるもの（なければカロリーとサイズが同じもの）
# ページ番号の頭 01〜03＝うどん、04＝ごはんもの、05＝天ぷら・おでん・その他、06＝テイクアウト専用（使わない）
from urllib.parse import urljoin
HN = "https://www.hanamaruudon.com"


def hn_role(sec, name):
    if sec in ("01", "02", "03"): return "メイン"
    if sec == "04": return "ごはん"
    return "サイド"


def hn_fetch():
    rows = load_pdfdata("hanamaru", rows=True)
    soup = BeautifulSoup(get(f"{HN}/menu/") or "", "html.parser")
    pages = list(dict.fromkeys(re.search(r"(\d\d_\d+)\.html", a["href"]).group(1) for a in soup.select("a[href]") if re.search(r"(?:^|/)\d\d_\d+\.html$", a["href"])))
    items, miss = [], []
    for pg in pages:
        sec = pg[:2]
        if sec == "06": continue
        h = get(f"{HN}/menu/{pg}.html")
        if not h: continue
        s2 = BeautifulSoup(h, "html.parser")
        title = s2.title.get_text() if s2.title else ""
        name = re.sub(r"【[^】]*】", "", title.split("|")[0]).strip()
        if re.search(r"にこはな|お子さま|キッズ", name): continue          # お子さま向け
        for x in s2(["script", "style"]): x.decompose()
        t = re.sub(r"\s+", " ", s2.get_text(" ", strip=True))
        img = next((urljoin(HN, i.get("src", "").split("?")[0]) for i in s2.select("img") if "kv-item" in i.get("src", "")), "")
        for m in re.finditer(r"(小|中|大)?\s*([\d,]+)\s*円\s*（税込）\s*/\s*([\d.]+)\s*kcal", t):
            size, price, kcal = m.group(1), int(m.group(2).replace(",", "")), float(m.group(3))
            key = pdf_norm(name)
            cands = [r for r in rows if r["kcal"] == kcal]
            r = next((x for x in cands if x["key"] and (x["key"] in key or key in x["key"])), None) \
                or next((x for x in cands if x.get("size") == size), None) or (cands[0] if len(cands) == 1 else None)
            if not r: miss.append(f"{name}{size or ''}({kcal})"); continue
            items.append({"id": f"hn-{pg}-{size or 'x'}", "name": name, "displayName": name + (f"（{size}）" if size else ""), "size": size,
                          "price": price, "kcal": kcal, "p": r["p"], "f": r["f"], "c": r["c"], "salt": r.get("salt"), "fiber": None,
                          "cat": sec, "role": hn_role(sec, name), "rice": sec == "04", "daypart": [], "img": img, "url": f"{HN}/menu/{pg}.html"})
    print("  栄養が見つからなかったもの:", miss)
    return items
