"""dev/src.html と dev/engine.js から、公開用の index.html を作る。
使い方（リポジトリの一番上で）: python3 dev/build.py
"""
import pathlib
root = pathlib.Path(__file__).resolve().parent.parent
src = (root / "dev" / "src.html").read_text(encoding="utf-8")
eng = (root / "dev" / "engine.js").read_text(encoding="utf-8")
html = src.replace(".field select{text-align:left}", ".field select{text-align:left;width:60%}").replace("/*__ENGINE__*/", eng)
(root / "index.html").write_text(html, encoding="utf-8")
print("index.html を作りました")
