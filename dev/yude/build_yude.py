# ゆで太郎：公式PDF「カロリー・アレルゲン・テイクアウト価格」（yudetaro.jp/wp-content/uploads/2026/12/yude_calorie261201.pdf、
#   アップロードしてもらったもの）に店内価格・熱量（温・冷）がある → dev/pdfdata/yude.json（parse_pdfs.py yude）
#   PFCは推定（recipes.py の YUDE、そば・ご飯の量を公式カロリーから逆算）。写真は公式サイトに1品ずつのものがない（メニュー表の画像だけ）
# 使い方：python3 dev/yude/build_yude.py → dev/pdfdata/yude_items.json（food_data.json の yude に直接入れる）
import sys, os, json, re
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(D, "..", "estimate"))
from foods import load_table
from estimate import solve
import recipes


def clean(n):
    if re.match(r"^\S\s", n): n = re.sub(r"^(?:\S\s+){1,2}(?=\S{2,})", "", n)     # 頭の分類の字（「ミ ニ 丼」など縦書きの見出し）
    n = re.sub(r"^単品\s+", "", n)
    return re.sub(r"^中華そば\s+(?=肉中華そば)", "", n)


def kcal(r):
    t = list(r["tail"])
    if len(t) >= 2 and t[0] and t[0] % 10 == 0 and r["price"] + 10 <= t[0] <= r["price"] + 80: t = t[1:]   # テイクアウト価格
    v = [x for x in t if x]
    return v[0] if v else None                                                                  # 温があれば温


def role(n):
    if n.startswith("朝"): return "メイン"
    if re.search(r"セット|そば|もり|ざる|せいろ", n) and "大盛" not in n: return "メイン"
    if re.search(r"^(かつ丼|カレーライス|カツカレー|大海老天丼)$", n): return "メイン"
    if re.search(r"丼|ごはん|のり弁|カレー|^ご飯$", n): return "ごはん"
    return "トッピング"


def build():
    T = load_table(os.path.join(D, "..", "estimate", "seibun.json"))
    rows = json.load(open(os.path.join(D, "..", "pdfdata", "yude.json"), encoding="utf-8"))["rows"]
    items, seen = [], set()
    for r in rows:
        n = clean(r["name"])
        if n in seen or n not in recipes.YUDE: continue
        seen.add(n)
        k = kcal(r)
        t, sc, miss = solve(recipes.YUDE, n, k, T)
        if miss: raise SystemExit(f"{n}: {miss}")
        it = {"id": f"yd-{len(items)}", "name": n.replace(" (３倍）", "（３倍）").replace(" おそば1.5倍", "（そば1.5倍）"),
              "price": r["price"], "kcal": k, "salt": None, "role": role(n), "cat": role(n),
              "daypart": ["朝"] if n.startswith("朝") else [], "img": "",
              "rice": bool(re.search(r"丼|ごはん|ご飯|カレー|のり弁|朝食セット", n))}
        it["displayName"] = it["name"]
        if t is None: it.update(p=None, f=None, c=None, pfc_source="推定と公式カロリーが合わない")
        else: it.update(p=round(t["p"], 1), f=round(t["f"], 1), c=round(t["c"], 1), fiber=round(t["fiber"], 1), pfc_source="材料から推定", pfc_est=True)
        items.append(it)
    return items


if __name__ == "__main__":
    items = build()
    json.dump(items, open(os.path.join(D, "..", "pdfdata", "yude_items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(items), "件", sum(1 for i in items if i["p"] is None), "件は推定なし")
