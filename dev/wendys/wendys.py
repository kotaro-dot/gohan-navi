# --- ウェンディーズ・ファーストキッチン（価格・写真は公式メニュー、栄養は公式PDF「栄養成分・アレルギー情報」） ---
# ノートブックの共通セルの get() / re / BeautifulSoup / requests / load_pdfdata() / pdf_norm() を使う
# メニュー /menu/?menucat=<1 バーガー・2 パスタ・6 ポテト・7 サイド・10 デザート>（EUC-JP。robots.txt はない）
#   表の行：写真の行（th の img、title が商品名、src が /menuimg/<id>-1.png）→ 次の行の同じ列に「名前¥価格」
#   ポテトは「M:¥390」「L:¥440」「箱ポテ!:¥800」と1行ずつ、ウェンディーズチリは「M:¥450L:¥550」とサイズごと
# 栄養は dev/pdfdata/wendys.json（parse_pdfs.py wendys、PDFはアップロードしてもらう）。PDFの名前とWebの名前を空白・記号を消してそろえる
# シェアボックス・パック・箱ポテ・キッズ・ドリンクは除く
from urllib.parse import urljoin
WF = "https://wendys-firstkitchen.co.jp"
WF_CATS = {1: "burger", 2: "pasta", 6: "potato", 7: "side", 10: "dessert"}
WF_ALIAS = {"プレーン塩": "フレンチフライポテト", "さつまいももちもちボール": "もちもちさつまいもボール", "ウェンディーズチリ": "ウェンディーズチリ",
            "ウェンディーズバーガーUSAダブル": "ウェンディーズバーガーUSAダブル", "ベーコネーターUSAシングル": "ベーコネーターUSAシングル",
            "チキンナゲット": "チキンナゲット5個", "チキンナゲット10個入り": "チキンナゲット10個", "フライドチキン": "フライドチキン1本"}


def wf_key(s):
    s = pdf_norm(s)
    return re.sub(r"[()（）\-－‐★☆!！&＆・]", "", s).replace("〔", "").replace("〕", "")


def wf_get(url):
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        r.encoding = "euc-jp"
        return r.text
    except Exception as e:
        print("  取得できませんでした:", url, e); return ""


def wf_role(cat, name):
    if cat in ("burger", "pasta"): return "メイン"
    if cat == "dessert": return "デザート"
    if "チリ" in name and "ポテト" not in name and "フライ" not in name: return "汁物"
    return "サイド"


def wf_fetch():
    pdf = {}
    for r in load_pdfdata("wendys", rows=True): pdf.setdefault(wf_key(r["name"]), r)
    items, seen, miss = [], set(), []
    for cat_no, cat in WF_CATS.items():
        html = wf_get(f"{WF}/menu/?menucat={cat_no}")
        soup = BeautifulSoup(html, "html.parser")
        print(f"  {cat}: {len(html)}文字・表 {len(soup.select('table'))}個・写真 {len(soup.select('img[src*=menuimg]'))}枚")
        for tb in soup.select("table"):
            rows = tb.select("tr")
            for i, tr in enumerate(rows):
                cells = [c for c in tr.find_all(["th", "td"]) if "row-space" not in (c.get("class") or [])]
                if not any(c.select_one('img[src*="menuimg"]') for c in cells) or i + 1 >= len(rows): continue
                nxt = [c for c in rows[i + 1].find_all(["th", "td"]) if "row-space" not in (c.get("class") or [])]
                for k, c in enumerate(cells):
                    im = c.select_one('img[src*="menuimg"]')
                    if not im or not im.get("title") or k >= len(nxt): continue
                    name = re.sub(r"\s+", " ", im["title"]).strip()
                    lines = [x.strip() for x in nxt[k].get_text("\n").split("\n")]
                    exp = rows[i + 2].find_all(["th", "td"]) if i + 2 < len(rows) else []
                    exp = [c for c in exp if "row-space" not in (c.get("class") or [])]
                    if k < len(exp) and "店舗限定" in exp[k].get_text(): continue
                    if name in seen or re.search(r"シェアボックス|パック|キッズ", name): continue
                    seen.add(name)
                    prices = [m.groups() for m in (re.match(r"^(?:(S|M|L|1本)[:：]?)?[¥￥]\s*([\d,]+)$", x) for x in lines) if m]   # 箱ポテ・パックは除く
                    prices = [(a or "", b) for a, b in prices]
                    if not prices: continue
                    for sz, pr in prices:
                        if sz == "" and len(prices) > 1: continue
                        key = wf_key(WF_ALIAS.get(wf_key(name), name)) + (sz if sz in ("S", "M", "L") else "")
                        r = pdf.get(key) or (pdf.get(wf_key(WF_ALIAS.get(wf_key(name), name))) if not sz or sz == "1本" else None)
                        if not r: miss.append(name + sz); continue
                        role = wf_role(cat, name)
                        items.append({"id": f"wf-{im['src'].split('/')[-1].split('-')[0]}-{sz or 'x'}", "name": name,
                                      "displayName": name + (f"（{sz}）" if sz in ("S", "M", "L") else ""), "size": sz or None,
                                      "price": int(pr.replace(",", "")), "kcal": r["kcal"], "p": r["p"], "f": r["f"], "c": r["c"],
                                      "salt": r.get("salt"), "fiber": r.get("fiber"), "cat": cat, "role": role, "daypart": [],
                                      "img": urljoin(WF, im["src"])})
    # セット（バーガー・パスタに＋料金。ドリンクは0kcalのものを選ぶ想定で、サイドの栄養だけ）
    by = {i["displayName"]: i for i in items}
    for nm, price, side in [("ポテトMセット", 480, "プレーン（塩）（M）"), ("チリMセット", 520, "ウェンディーズチリ（M）"), ("チリポテトセット", 520, "フレンチフライ チリ&チーズ")]:
        b = by.get(side)
        if not b: print("  セットの中身が見つかりません:", nm); continue
        items.append({**b, "id": "wf-set-" + nm, "name": nm, "displayName": f"{nm}（{side}＋ドリンク）", "price": price,
                      "role": "セット", "cat": "set", "size": None})
    print("  栄養が見つからなかったもの:", miss)
    return items
