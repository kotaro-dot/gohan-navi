# レシピ（recipes.py）→ 材料の合計 → 成分表の栄養で P/F/C/kcal/食物繊維 を計算する
# 使い方：python3 dev/estimate/estimate.py <成分表のxlsx>   （xlsx を省くと仮の値 APPROX で計算：レシピの見直し用）
import re, sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from recipes import SAIZERIYA, HIDAKAYA

def parse(book, name, seen=()):
    """レシピを材料ごとのg数に展開する（@参照・倍率・マイナスのg数に対応）"""
    if name in seen: raise ValueError("循環: " + name)
    out = {}
    for part in [p.strip() for p in book[name].split(",") if p.strip()]:
        if part.startswith("~"): part = part[1:]
        if part.startswith("@"):
            m = re.match(r"@(.+?)(?:\*([\d.]+))?$", part)
            sub = parse(book, m.group(1), seen + (name,))
            k = float(m.group(2) or 1)
            for f, g in sub.items(): out[f] = out.get(f, 0) + g * k
        else:
            m = re.match(r"(.+?)\s+(-?[\d.]+)$", part)
            if not m: raise ValueError(f"{name}: 読めない「{part}」")
            out[m.group(1)] = out.get(m.group(1), 0) + float(m.group(2))
    return out

def parse_adj(book, name):
    """「~材料 g」を逆算用（公式カロリーに合わせて量を変える）に分けて返す → (固定の材料, 逆算する材料)"""
    fixed, adj = {}, {}
    for part in [p.strip() for p in book[name].split(",") if p.strip()]:
        if part.startswith("~"):
            m = re.match(r"~(.+?)\s+(-?[\d.]+)$", part)
            adj[m.group(1)] = adj.get(m.group(1), 0) + float(m.group(2))
        else:
            for f, g in parse({"_": part}, "_", ()).items() if not part.startswith("@") else parse({"_": part, **book}, "_", ()).items():
                fixed[f] = fixed.get(f, 0) + g
    return fixed, adj

def solve(book, name, kcal, table, lo=0.4, hi=2.5):
    """逆算する材料の量を、合計が公式カロリーになるように決める。倍率が lo〜hi を外れたら決めない（見積もりの見直しが必要）"""
    fixed, adj = parse_adj(book, name)
    tf, m1 = nutrition(fixed, table); ta, m2 = nutrition(adj, table)
    if m1 or m2: return None, None, m1 + m2
    s = 1.0
    if adj and ta["kcal"] > 0 and kcal:
        s = (kcal - tf["kcal"]) / ta["kcal"]
        if not (lo <= s <= hi): return None, s, []
    return {k: tf[k] + ta[k] * s for k in tf}, s, []

def nutrition(ings, table):
    t = {"kcal": 0, "p": 0, "f": 0, "c": 0, "fiber": 0}
    missing = []
    for f, g in ings.items():
        v = table.get(f)
        if v is None: missing.append(f); continue
        for k in t: t[k] += (v.get(k) or 0) * g / 100
    return t, missing

def ratio(t):
    e = t["p"] * 4 + t["f"] * 9 + t["c"] * 4
    return (t["p"] * 4 / e, t["f"] * 9 / e, t["c"] * 4 / e) if e else None

def apply(items, book, table, tol=0.35):
    """商品（公式カロリーあり）に推定PFCを付ける。材料からのカロリーが公式と tol 以上ずれたら付けない"""
    report = []
    for it in items:
        name = it["name"]
        if name not in book:
            it["p"] = it["f"] = it["c"] = None; it["pfc_source"] = "レシピなし"; report.append((name, "レシピなし")); continue
        t, miss = nutrition(parse(book, name), table)
        if miss:
            it["p"] = it["f"] = it["c"] = None; it["pfc_source"] = "材料不明"; report.append((name, "材料不明 " + ",".join(miss))); continue
        r, k = ratio(t), it["kcal"]
        diff = (t["kcal"] - k) / k if k else 0
        if abs(diff) > tol:
            it["p"] = it["f"] = it["c"] = None; it["pfc_source"] = "カロリー不一致"
        else:
            it["p"], it["f"], it["c"] = round(k * r[0] / 4, 1), round(k * r[1] / 9, 1), round(k * r[2] / 4, 1)
            it["fiber"] = round(t["fiber"] * k / t["kcal"], 1) if t["kcal"] else None
            it["pfc_source"] = "材料から推定"
        it["pfc_est"] = True
        report.append((name, f"{t['kcal']:.0f}/{k:.0f}kcal ({diff:+.0%}) P{r[0]:.0%} F{r[1]:.0%} C{r[2]:.0%}"))
    return report
