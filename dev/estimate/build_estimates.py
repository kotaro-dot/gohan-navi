# recipes.py × 成分表 → pfc_estimates.json（公開して、ノートブックとアプリが読む）
# 中身：{チェーン: {商品名: {"kcal","p","f","c","fiber"}}}  … 材料から計算した1食分の値（公式カロリーへの合わせ方は est_apply）
import sys, os, json
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from foods import load_table
from estimate import parse, nutrition
import recipes
T = load_table(os.path.join(D, "seibun.json"))
out = {}
for chain, book in (("saizeriya", recipes.SAIZERIYA), ("hidakaya", recipes.HIDAKAYA)):
    out[chain] = {}
    for name in book:
        t, miss = nutrition(parse(book, name), T)
        if miss: raise SystemExit(f"{chain} {name}: 成分表にない材料 {miss}")
        out[chain][name] = {k: round(v, 1) for k, v in t.items()}
dst = os.path.join(D, "..", "..", "pfc_estimates.json")
json.dump({"source": "材料と量はClaudeの推定、栄養は日本食品標準成分表（八訂）増補2023年", "chains": out}, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
print("保存:", os.path.normpath(dst), {k: len(v) for k, v in out.items()})
