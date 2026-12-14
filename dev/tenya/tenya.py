# --- てんや（価格・写真は公式の店内メニュー、栄養は公式PDF「栄養成分・アレルギー一覧表（店内用）」） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / load_pdfdata() / pdf_norm() を使う
# 栄養PDFは dev/pdfdata/parse_pdfs.py で読み取って公開した dev/pdfdata/tenya.json（PDFが更新されたらアップロードしてもらい作り直す）
# 一覧 /menu/<カテゴリ>/ の article.c-menuCard（.c-menuCard_heading・.c-price .value・img 1000px）
# PDFでの名前：天丼「X（みそ汁付き）」、セット「X天丼(小)藪そばセット(冷)/(温)」、天ぷらと藪そば「…(冷)/(温)」、定食「X（小鉢のしょうゆ除く）」
TY = "https://www.tenya.jp"
TY_CATS = ["tendon", "tendon-yabusoba-set", "tenpura-yabusoba", "teishoku", "moriawase", "single", "side", "limited"]


def ty_candidates(cat, name):
    """Webの商品名 → PDFでの名前の候補（[(表示につける温冷, 候補の名前), ...]）"""
    n = name
    if cat == "limited":
        if n.endswith("と藪そばセット"): cat = "tendon-yabusoba-set"
        elif n.endswith("天丼"): cat = "tendon"
        elif "つけそば" in n: return [("鴨", "てんや流鴨つけそば"), ("カレー", "てんや流カレーつけそば")]
    if cat == "tendon": return [("", n + "（みそ汁付き）")]
    if cat == "tendon-yabusoba-set":
        base = n.replace("と藪そばセット", "")
        return [("冷", f"{base}(1人前)藪そばセット(冷)"), ("温", f"{base}(1人前)藪そばセット(温)")]   # Webの価格は1人前の天丼のセット
    if cat == "tenpura-yabusoba": return [("冷", n + "(冷)"), ("温", n + "(温)")]
    if cat == "teishoku": return [("", n + "（小鉢のしょうゆ除く）")]
    if n == "みそ汁（単品）": return [("", "みそ汁")]
    if n == "ごはん（単品）": return [("", "ごはん（普通盛り）")]
    return [("", n)]


def ty_role(cat, name):
    if cat in ("tendon", "tendon-yabusoba-set", "tenpura-yabusoba", "teishoku") or (cat == "limited" and re.search(r"天丼|そば|定食", name)): return "メイン"
    if re.search(r"みそ汁|豚汁", name): return "汁物"
    if re.search(r"^ごはん", name): return "ごはん"
    return "サイド"      # 天ぷら単品・盛合わせ・小鉢


def ty_fetch():
    pdf = load_pdfdata("tenya")
    items, seen, miss = [], set(), []
    for cat in TY_CATS:
        soup = BeautifulSoup(get(f"{TY}/menu/{cat}/") or "", "html.parser")
        for a in soup.select("article.c-menuCard"):
            link = a.select_one("a")
            href = link.get("href", "") if link else ""
            if f"/menu/{cat}/" not in href: continue                     # ほかのページの宣伝カードは除く
            h = a.select_one(".c-menuCard_heading"); v = a.select_one(".c-price .value")
            img = a.select_one("img")
            if not h or not v: continue
            name = re.sub(r"\s+", " ", h.get_text(" ", strip=True))
            m = re.search(r"([\d,]+)", v.get_text())
            if not m or name in seen: continue
            seen.add(name)
            price = int(m.group(1).replace(",", ""))
            found = False
            for temp, cand in ty_candidates(cat, name):
                r = pdf.get(pdf_norm(cand)) or next((x for k, x in pdf.items() if k.endswith(pdf_norm(cand)) or (cat in ("single",) and pdf_norm(cand).endswith(k) and len(k) >= 2)), None)
                if not r: continue
                found = True
                role = ty_role(cat, name)
                slug = [x for x in href.split("?")[0].replace(".html", "").split("/") if x][-1] + ("-set" if "setMenu" in href else "")
                items.append({"id": f"ty-{slug}" + ({"冷": "-c", "温": "-h", "鴨": "-kamo", "カレー": "-curry"}.get(temp, "")),
                              "name": name, "displayName": name + (f"（{temp}）" if temp else ""), "size": None, "temp": temp or None,
                              "price": price + (200 if temp == "鴨" else 0), "kcal": r["kcal"], "p": r["p"], "f": r["f"], "c": r["c"], "salt": r.get("salt"), "fiber": None,
                              "cat": cat, "role": role,
                              "rice": bool(re.search(r"天丼|定食|ごはん", name)), "miso": cat in ("tendon", "teishoku") or (cat == "limited" and name.endswith("天丼")),
                              "isMiso": role == "汁物", "daypart": [], "img": img.get("src", "") if img else "", "url": href})
            if not found: miss.append(name)
    print("  栄養が見つからなかったもの:", miss)
    return items
