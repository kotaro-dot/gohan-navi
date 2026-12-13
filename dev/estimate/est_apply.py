# 推定PFC（pfc_estimates.json の1品分）を公式カロリーに合わせて商品に付ける（ノートブックにも同じコード）
# ・材料からのカロリーが公式より少ないとき：足りない分は調理の油と考えて脂質に足す（P・Cはそのまま）
# ・多いとき：P・F・C を同じ割合で縮める
# ・差が35%を超えるときは見積もりが外れているとみなして使わない（提案に出さない）
def est_apply(item, e, tol=0.35):
    k = item.get("kcal")
    if not e or not k:
        item.update(p=None, f=None, c=None, pfc_source="推定なし"); return item
    diff = (e["kcal"] - k) / k
    if abs(diff) > tol:
        item.update(p=None, f=None, c=None, pfc_source="推定と公式カロリーが合わない"); return item
    if e["kcal"] < k:
        p, c = e["p"], e["c"]
        f = e["f"] + (k - e["kcal"]) / 9
    else:
        s = k / e["kcal"]; p, f, c = e["p"] * s, e["f"] * s, e["c"] * s
    item.update(p=round(p, 1), f=round(f, 1), c=round(c, 1), fiber=round(e["fiber"], 1),
                pfc_source="材料から推定", pfc_est=True)
    return item
