# recipes.py × 成分表 → pfc_estimates.json（公開して、ノートブックとアプリが読む）
# 中身：{チェーン: {商品名: {"kcal","p","f","c","fiber"}}}  … 材料から計算した1食分の値（公式カロリーへの合わせ方は est_apply）
import sys, os, json
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from foods import load_table
from estimate import parse, nutrition, solve
import recipes
T = load_table(os.path.join(D, "seibun.json"))
out = {}
for chain, book in (("saizeriya", recipes.SAIZERIYA), ("hidakaya", recipes.HIDAKAYA), ("ohsho", recipes.OHSHO)):
    out[chain] = {}
    for name in book:
        t, miss = nutrition(parse(book, name), T)
        if miss: raise SystemExit(f"{chain} {name}: 成分表にない材料 {miss}")
        out[chain][name] = {k: round(v, 1) for k, v in t.items()}
# くら寿司：ネタなど「~」の材料の量を公式カロリーから逆算する（公式カロリーは公開中のデータか、取得時の控え）
kcal = {}
try:
    fd = json.load(open(os.path.join(D, "..", "..", "food_data.json"), encoding="utf-8"))
    kcal = {i["name"]: i["kcal"] for i in fd["chains"].get("kura", {}).get("items", [])}
except Exception: pass
if not kcal:
    kcal = {r[1]: r[3] for r in json.load(open(os.path.join(D, "kura_official_snapshot.json"), encoding="utf-8"))}
out["kura"], bad = {}, []
for name in recipes.KURA:
    t, s, miss = solve(recipes.KURA, name, kcal.get(name), T)
    if miss: raise SystemExit(f"kura {name}: 成分表にない材料 {miss}")
    if t is None: bad.append(f"{name}（倍率 {s:.2f}）"); continue
    out["kura"][name] = {k: round(v, 1) for k, v in t.items()}
if bad: print("くら寿司：見積もりが公式カロリーと合わないもの（使わない）:", bad)
# はま寿司：寿司は recipes_hama.py（gen_hama.py で作成）のネタを公式PDFのカロリーから逆算、サイド・デザートは HAMA_SIDE
from recipes_hama import HAMA
hk = {}
for r in json.load(open(os.path.join(D, "..", "pdfdata", "hamasushi.json"), encoding="utf-8"))["rows"]: hk.setdefault(r["name"], r["kcal"])
out["hamasushi"], bad = {}, []
for name in HAMA:
    t, s, miss = solve(HAMA, name, hk.get(name), T)
    if miss: raise SystemExit(f"hamasushi {name}: 成分表にない材料 {miss}")
    if t is None: bad.append(name); continue
    out["hamasushi"][name] = {k: round(v, 1) for k, v in t.items()}
for name in recipes.HAMA_SIDE:
    t, miss = nutrition(parse(recipes.HAMA_SIDE, name), T)
    if miss: raise SystemExit(f"hamasushi {name}: 成分表にない材料 {miss}")
    out["hamasushi"][name] = {k: round(v, 1) for k, v in t.items()}
if bad: print("はま寿司：合わないもの（使わない）:", bad)
# すかいらーく（ガスト…）：recipes_skylark.py（名前: (公式カロリー, 材料)）。「_」で始まるものは部品
import recipes_skylark as RS
for chain, parts, book in (("gusto", RS.GUSTO_PARTS, RS.GUSTO), ("bamiyan", RS.BAMIYAN_PARTS, RS.BAMIYAN), ("jonathan", RS.JONATHAN_PARTS, RS.JONATHAN), ("yumean", RS.YUMEAN_PARTS, RS.YUMEAN)):
    full = {**parts, **{k: v[1] for k, v in book.items()}}
    out[chain] = {}
    for name in book:
        t, miss = nutrition(parse(full, name), T)
        if miss: raise SystemExit(f"{chain} {name}: 成分表にない材料 {miss}")
        out[chain][name] = {k: round(v, 1) for k, v in t.items()}
dst = os.path.join(D, "..", "..", "pfc_estimates.json")
json.dump({"source": "材料と量はClaudeの推定、栄養は日本食品標準成分表（八訂）増補2023年", "chains": out}, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
print("保存:", os.path.normpath(dst), {k: len(v) for k, v in out.items()})
