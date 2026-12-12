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

# 新UI「Bowlet」：dev/bowlet_head.html（見た目）＋ engine.js ＋ dev/bowlet_app.js → bowlet/index.html
head = (root / "dev" / "bowlet_head.html").read_text(encoding="utf-8")
app = (root / "dev" / "bowlet_app.js").read_text(encoding="utf-8")
bowlet = (head + '<div class="toast" id="toast" role="status" aria-live="polite"></div>\n'
          + "<script>\n" + eng + "\n</script>\n<script>\n" + app + "</script>\n</body>\n</html>\n")
(root / "bowlet" / "index.html").write_text(bowlet, encoding="utf-8")
print("bowlet/index.html を作りました")
