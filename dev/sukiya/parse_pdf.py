"""すき家 栄養成分PDF → 行データ（カテゴリ・メニュー名・サイズ・栄養）"""
import re, sys, json
import pdfplumber

HEADER = {"カテゴリー", "メニュー", "サイズ", "メニューカロリー"}
NUM = re.compile(r"^-?\d+(\.\d+)?$")
SIZE_ORDER = ["ごはん少なめ", "ミニ", "S", "並盛", "M", "中盛", "大盛", "L", "特盛", "メガ",
              "２倍盛", "３倍盛", "４倍盛", "５倍盛", "２個", "６個",
              "ごはんミニ肉２倍", "ごはん並肉２倍", "ごはん大盛肉２倍"]
def rank(s): return SIZE_ORDER.index(s) if s in SIZE_ORDER else 99


def parse_page(p, pno):
    hl = [r for r in p.rects if (r["bottom"] - r["top"]) < 2.5 and (r["x1"] - r["x0"]) > 300]
    menu_b = sorted({round(r["top"], 1) for r in hl if r["x0"] <= 101})
    cat_b = sorted({round(r["top"], 1) for r in hl if r["x0"] <= 53})
    ws = [w for w in p.extract_words() if w["text"] not in HEADER]

    def interval(bounds, y):
        return (max([b for b in bounds if b <= y], default=160.0),
                min([b for b in bounds if b > y], default=p.height))

    # 1) 数値5つの行を集める
    buckets = {}
    for w in ws:
        if w["x0"] > 262 and NUM.match(w["text"]):
            buckets.setdefault(round(w["top"]), []).append(w)
    merged = []
    for k in sorted(buckets):
        if merged and k - merged[-1][0] <= 2:
            merged[-1][1].extend(buckets[k])
        else:
            merged.append([k, list(buckets[k])])
    rows = []
    for top, cells in merged:
        if len(cells) != 5:
            continue
        cells.sort(key=lambda w: w["x0"])
        size = "".join(w["text"] for w in ws if 211 <= w["x0"] < 262 and abs(w["top"] - top) <= 3).strip()
        rows.append({"top": top, "size": size, "v": [float(c["text"]) for c in cells]})

    # 2) 同じ商品のサイズ違いを「ひとまとまり（run）」にする
    runs = []
    for r in rows:
        r["grp"] = interval(menu_b, r["top"] + 4)
        if (runs and r["size"] and runs[-1][-1]["size"] and runs[-1][-1]["grp"] == r["grp"]
                and rank(r["size"]) > rank(runs[-1][-1]["size"]) and r["top"] - runs[-1][-1]["top"] < 14):
            runs[-1].append(r)
        else:
            runs.append([r])

    # 3) 商品名の行（名前列のテキスト）
    name_ws = sorted([w for w in ws if 100 <= w["x0"] < 211], key=lambda w: (w["top"], w["x0"]))
    lines = []
    for w in name_ws:
        if lines and abs(w["top"] - lines[-1]["top"]) <= 2:
            lines[-1]["ws"].append(w)
        else:
            lines.append({"top": w["top"], "ws": [w]})
    for L in lines:
        L["text"] = "".join(w["text"] for w in L["ws"])
        L["mid"] = L["top"] + 5

    out = []
    for run in runs:
        lo, hi = run[0]["grp"]
        cand = [L for L in lines if lo <= L["mid"] < hi]
        runs_in_grp = sum(1 for rr in runs if rr[0]["grp"] == (lo, hi))
        if runs_in_grp == 1:
            name = "".join(L["text"] for L in cand)          # 区切り線で囲まれた1商品（折り返しも連結）
        else:
            c = (run[0]["top"] + run[-1]["top"]) / 2 + 4      # 区切り線のない連続行：一番近い名前
            name = min(cand, key=lambda L: abs(L["mid"] - c))["text"] if cand else ""
        clo, chi = interval(cat_b, run[0]["top"] + 4)
        cat = "".join(w["text"] for w in sorted([w for w in ws if w["x0"] < 99 and clo <= (w["top"] + w["bottom"]) / 2 < chi],
                                               key=lambda w: w["top"]))
        for r in run:
            v = r["v"]
            out.append({"page": pno, "cat": cat, "name": name.strip(), "size": r["size"],
                        "kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4]})
    return out


def parse(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pno, p in enumerate(pdf.pages, 1):
            out += parse_page(p, pno)
    # カテゴリが空の行は後ろ（同じページ）→前から補う
    for i, r in enumerate(out):
        if not r["cat"]:
            for j in list(range(i + 1, len(out))) + list(range(i - 1, -1, -1)):
                if out[j]["cat"] and (j < i or out[j]["page"] == r["page"]):
                    r["cat"] = out[j]["cat"]; break
    return out


if __name__ == "__main__":
    rows = parse(sys.argv[1])
    json.dump(rows, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
    print(len(rows))
