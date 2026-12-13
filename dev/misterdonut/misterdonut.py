# --- ミスタードーナツ（価格・写真は公式の商品一覧、栄養は公式PDF「栄養成分一覧」） ---
# ノートブックの共通セルの get() / re / BeautifulSoup / load_pdfdata() / pdf_norm() を使う
# 栄養PDFは dev/pdfdata/parse_pdfs.py で読み取って公開した dev/pdfdata/misterdonut.json
# 一覧 /m_menu/<donut・yamucha・drink>/ の li.mod_item：.txt が名前、.price が「テイクアウト」「イートイン」の順（1つだけのものもある）、img が写真
# 価格はイートイン（店で食べる）。ドリンクはコーンスープだけ使う。ドーナツポップ・詰め合わせは除く
from urllib.parse import urljoin
MD = "https://www.misterdonut.jp"
MD_ALIAS = {"たまごチャーハンハーフ【国産米使用】": "たまごチャーハン(ハーフサイズ)【国産米使用】",
            "ふかふか焼きドーナッツプレーン[ミニサイズ]2個入り": "ふかふか焼きドーナッツプレーン(2個入り)"}


def md_role(cat, name):
    if cat == "yamucha": return "メイン"                       # 麺・チャーハン
    if cat == "drink": return "汁物"                           # コーンスープ
    if re.search(r"パイ", name) and not re.search(r"スイーツパイ", name): return "パイ"   # おかずパイ
    return "ドーナツ"                                          # ドーナツ・マフィン・スイーツパイ


def md_fetch():
    pdf = load_pdfdata("misterdonut")
    items, seen, miss = [], set(), []
    for cat in ["donut", "yamucha", "drink"]:
        soup = BeautifulSoup(get(f"{MD}/m_menu/{cat}/") or "", "html.parser")
        for li in soup.select("li.mod_item"):
            t = li.select_one(".txt"); ps = [num(p.get_text()) for p in li.select(".price")]
            ps = [p for p in ps if p]
            if not t or not ps: continue
            name = re.sub(r"\s+", " ", t.get_text(" ", strip=True))
            if name in seen or re.search(r"ドーナツポップ|個入り(?!.*ふかふか)", name) and "ふかふか" not in name: continue
            if cat == "drink" and "スープ" not in name: continue
            seen.add(name)
            key = pdf_norm(name); key = pdf_norm(MD_ALIAS.get(key, key))
            r = pdf.get(key) or next((x for k, x in pdf.items() if len(k) >= 4 and (key.endswith(k) or k.startswith(key))), None)
            if not r: miss.append(name); continue
            img = li.select_one("img"); a = li.select_one("a")
            items.append({"id": "md-" + re.sub(r"\W", "", (a.get("href", "") if a else name).split("/")[-1].replace(".html", "")),
                          "name": name, "displayName": name, "price": int(ps[-1]), "kcal": r["kcal"], "p": r["p"], "f": r["f"], "c": r["c"],
                          "salt": r.get("salt"), "fiber": None, "cat": cat, "role": md_role(cat, name), "daypart": [],
                          "img": urljoin(MD, img.get("src", "")) if img else "", "url": urljoin(MD, a.get("href", "")) if a else ""})
    print("  栄養が見つからなかったもの:", miss)
    return items
