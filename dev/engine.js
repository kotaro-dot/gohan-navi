/* ===== 食事提案エンジン（ブラウザ・Node 共通） ===== */
(function (root) {
  "use strict";

  // ---------- 目標値の計算 ----------
  // 基礎代謝基準値（kcal/kg/日）日本人の食事摂取基準
  const BMR_STD = [
    [18, 29, 23.7, 22.1], [30, 49, 22.5, 21.9], [50, 64, 21.8, 20.7],
    [65, 74, 21.6, 20.7], [75, 200, 21.5, 20.7],
  ];
  const PAL = { low: 1.5, mid: 1.75, high: 2.0 };
  const MEALS = {
    breakfast: { label: "朝食" }, lunch: { label: "昼食" }, dinner: { label: "夕食" },
    snack: { label: "間食" }, late: { label: "夜食" },
  };
  const DEFAULT_RATIO = { breakfast: 30, lunch: 40, dinner: 30 };

  function dailyTarget(p) {
    const row = BMR_STD.find(r => p.age >= r[0] && p.age <= r[1]) || BMR_STD[0];
    const bmr = (p.sex === "female" ? row[3] : row[2]) * p.weight;
    const tdee = bmr * (PAL[p.activity] || 1.75);
    let kcal = tdee;
    if (p.goal === "lose") kcal = Math.max(tdee - 500, bmr);
    if (p.goal === "gain") kcal = tdee + 300;
    // たんぱく質：体重あたり → エネルギー比 13〜25% に収める
    const pPerKg = { lose: 1.6, keep: 1.2, gain: 1.6 }[p.goal] || 1.2;
    let P = p.weight * pPerKg;
    P = Math.min(Math.max(P, kcal * 0.13 / 4), kcal * 0.25 / 4);
    const F = kcal * 0.25 / 9;                 // 脂質 25%
    const C = Math.max((kcal - P * 4 - F * 9) / 4, 0);
    // 食物繊維（日本人の食事摂取基準2025 目標量）
    const fib = p.sex === "female" ? (p.age >= 75 ? 17 : 18)
      : (p.age < 30 ? 20 : p.age < 65 ? 22 : p.age < 75 ? 21 : 20);
    return { bmr, tdee, kcal, P, F, C, fiber: fib };
  }

  function mealTarget(p, meal, ratio) {
    const d = dailyTarget(p);
    const r = Object.assign({}, DEFAULT_RATIO, ratio || {});
    let share, fatRatio = 0.25;
    if (meal === "snack") {
      const k = Math.min(200, d.kcal * 0.1);
      return { kcal: k, P: k * 0.15 / 4, F: k * 0.25 / 9, C: k * 0.6 / 4, fiber: d.fiber * 0.1, share: null, daily: d };
    }
    if (meal === "late") { share = 0.15; fatRatio = 0.2; }
    else share = (r[meal] || 33) / 100;
    const kcal = d.kcal * share;
    const P = d.P * share;
    const F = kcal * fatRatio / 9;
    const C = Math.max((kcal - P * 4 - F * 9) / 4, 0);
    return { kcal, P, F, C, fiber: d.fiber * share, share, daily: d };
  }


  // ---------- 料理の系統（和・洋・アジア）----------
  // null は何とでも合う（サラダ・ゆで卵・唐揚げ・飲み物など）。"rice" はおにぎり等で、和にもアジアにも合う
  const RX = {
    asia: /麻婆|担々|坦々|酢豚|回鍋肉|ホイコーロー|餃子|焼売|シュウマイ|しゅうまい|春巻|炒飯|チャーハン|中華|ラーメン|らーめん|ちゃんぽん|油淋鶏|エビチリ|青椒|チンジャオ|ジャージャ|肉まん|あんまん|ピザまん|中華まん|まぜそば|汁なし|冷麺|ビビンバ|チャプチェ|キムチ|チヂミ|トッポギ|ヤンニョム|ガパオ|グリーンカレー|フォー|ナシゴレン|トムヤム|タイ風|ルーロー|魯肉|台湾|参鶏湯|サムゲタン|八宝菜|天津|棒棒鶏|バンバンジー|メンマ|ザーサイ|焼きそば|焼そば|あんかけ|レバニラ|野菜炒め|スンドゥブ|ホルモン|チョレギ|春雨|ナーン|タンドリー|ビリヤニ|ルーロ|よだれ鶏|口水鶏|担担|ユーリンチー|回鍋|麻辣|豆板醤/,
    western: /パスタ|スパゲ|ペペロン|カルボ|ボロネーゼ|ミートソース|ナポリタン|グラタン|ドリア|ラザニア|ピザ|サンド|バーガー|パン|ブレッド|クロワッサン|ドーナツ|マフィン|ベーグル|ホットドッグ|ドッグ|ハンバーグ|シチュー|ポタージュ|チャウダー|ミネストローネ|コンソメ|オムライス|オムレツ|リゾット|ハヤシ|カレー|ローストチキン|ローストビーフ|ソーセージ|ウインナー|ベーコン|ハム|チーズ|コロッケ|メンチ|ポテト|エビフライ|ピラフ|デミ|クリーム|ワッフル|パンケーキ|ホットケーキ|ケーキ|プリン|シュー|タルト|スープ|ポトフ|ミートボール|マカロニ|バジル|イタリアン|シーザー|コールスロー|マッシュ|パストラミ|スコーン|クレープ|エクレア|ゼリー|フレンチ|パイ|バウム|フラン|スフレ|デニッシュ|ロールキャベツ|トマト/,
    wa: /おにぎり|おむすび|寿司|すし|いなり|手巻|御飯|ご飯|ごはん|弁当|幕の内|そば|うどん|焼魚|塩焼|煮付|煮魚|鮭|さば|サバ|鯖|ほっけ|にしん|かれい|ぶり|銀だら|西京|ししゃも|筑前煮|ひじき|きんぴら|煮物|煮しめ|煮込み|角煮|肉じゃが|だし巻|玉子焼|卵焼|厚焼|豆腐|納豆|味噌|みそ|豚汁|とん汁|けんちん|すいとん|おでん|焼き鳥|焼鳥|つくね|丼|牛皿|親子|かつ|天ぷら|天丼|とろろ|山かけ|漬|梅|おから|うの花|白和え|和え|和風|照焼|照り焼|生姜焼|しょうが焼|すき焼|茶碗蒸|だんご|団子|大福|おはぎ|まんじゅう|羊羹|わらび|和菓子|餅|赤飯|雑炊|茶漬|しらす|明太|たらこ|昆布|わかめ|切干|五目|炊込|炊き込み|れんこん|ごぼう|里芋|黒豆|金時豆|らっきょう|大根|チャンプルー|南蛮|ぽん酢|ポン酢|枝豆|ちくわ|はんぺん|こんにゃく|まぐろ|マグロ|ばくだん|刺身|ねばねば|オクラ|山芋|白滝|しらたき/,
    neutral: /サラダ(?!巻)|カット野菜|カットフルーツ|千切りキャベツ|キャベツミックス|もやし|ブロッコリー|ゆで卵|ゆでたまご|温泉たまご|味玉|煮たまご|半熟|サラダチキン|サラダ豆|野菜豆|ヨーグルト|フルーツ|バナナ|コーヒー|ラテ|ななチキ|からあげ|唐揚|揚げ鶏|フライドチキン|チキンステーキ|チキン$|フランク|ザクチキ|極みチキン|スパイスチキン/,
  };
  function genreOf(it) {
    const n = it.name || "", c = it.cat || "";
    const riceDish = it.role === "弁当" || /おにぎり|おむすび|寿司/.test(c) || /御飯|ご飯|弁当|丼/.test(n);
    if (riceDish) {
      if (RX.asia.test(n)) return "asia";
      if (/オムライス|ドリア|ハヤシ|カレー|ピラフ|ナポリタン|ハンバーグ|リゾット/.test(n)) return "western";
      if (/おにぎり|おむすび/.test(c) && !RX.western.test(n)) return "rice";
      return "wa";
    }
    if (RX.neutral.test(n)) return null;
    if (RX.asia.test(n)) return "asia";
    if (RX.western.test(n + " " + c)) return "western";
    if (RX.wa.test(n + " " + c)) return "wa";
    return null;
  }
  function genresOk(list) {
    const s = new Set(list.filter(Boolean));
    if (s.has("rice") && (s.has("wa") || s.has("asia"))) s.delete("rice");
    return s.size <= 1;
  }

  // ---------- データの下ごしらえ ----------
  // サイゼリヤは公式に1品ずつの写真がないので、公式メニューブック（book.saizeriya.co.jp）のページ画像から
  // その商品の写真の範囲（ページに対する割合 [ページ, 左, 上, 右, 下]）を切り出して表示する。画像は保存せず公式から直接読む。
  // メニューブックが新しくなる（ブック名が変わる）と読み込めなくなり、料理の線画に戻る。そのときは範囲を取り直す
  const SZ_BOOK = "https://book.saizeriya.co.jp/library/books/";
  const SZ_CROPS = {
    menu2610_j: { w: 996, h: 1820, items: {
      "生ハムとバッファローモッツァレラの盛合せ": [3, 0.05, 0.69, 0.32, 0.772],
      "小エビのカクテル": [3, 0.53, 0.835, 0.865, 0.925],
      "フォッカチオ": [6, 0.338, 0.608, 0.498, 0.683],
      "ガーリックフォッカチオ": [6, 0.03, 0.608, 0.2, 0.683],
      "シナモンフォッカチオ": [6, 0.635, 0.698, 0.795, 0.774],
      "チーズフォッカチオ": [6, 0.338, 0.698, 0.498, 0.774],
      "タラコフォッカチオ": [6, 0.03, 0.698, 0.2, 0.774],
      "コーンクリームスープ": [6, 0.03, 0.37, 0.4, 0.5],
      "生ハム": [3, 0.335, 0.727, 0.485, 0.78],
      "ライス": [12, 0.52, 0.385, 0.7, 0.43],
      "柔らかチキンのチーズ焼き": [12, 0.05, 0.39, 0.49, 0.525],
      "キャロットラぺ": [4, 0.53, 0.86, 0.88, 0.935],
      "ポップコーンシュリンプ": [4, 0.03, 0.56, 0.38, 0.64],
      "ポテトのグリル（ハッシュドポテト）": [4, 0.53, 0.555, 0.88, 0.635],
      "バッファローモッツァレラのカプレーゼ": [3, 0.53, 0.69, 0.95, 0.775],
      "蒸し鶏の香味ソース": [3, 0.05, 0.835, 0.395, 0.928],
      "チキンのサラダ": [5, 0.05, 0.54, 0.47, 0.73],
      "わかめのサラダ": [5, 0.53, 0.54, 0.95, 0.73],
      "ソーセージピザ": [7, 0.06, 0.6, 0.48, 0.73],
      "たっぷりコーンのピザ": [7, 0.53, 0.6, 0.96, 0.73],
      "小エビのタラコソース": [9, 0.05, 0.595, 0.49, 0.72],
      "半熟卵のカルボナーラ": [9, 0.815, 0.45, 0.96, 0.5],
      "きのことほうれん草のクリームスパゲッティ": [9, 0.53, 0.595, 0.96, 0.72],
      "半熟卵のぺペロンチーノ": [10, 0.325, 0.665, 0.475, 0.715],
      "ミートソースボロニア風": [10, 0.05, 0.39, 0.3, 0.51],
      "半熟卵のミートソースボロニア風": [10, 0.325, 0.455, 0.46, 0.5],
      "スープ入り塩味ボンゴレ": [10, 0.52, 0.38, 0.95, 0.505],
      "半熟卵のミラノ風ドリア": [8, 0.04, 0.41, 0.48, 0.53],
      "焼チーズ ミラノ風ドリア": [8, 0.52, 0.41, 0.95, 0.53],
      "タラコとポップコーンシュリンプのドリア": [8, 0.04, 0.6, 0.48, 0.715],
      "ポップコーンシュリンプとタラコのクリームグラタン": [8, 0.52, 0.6, 0.95, 0.715],
      "イタリアンハンバーグ": [11, 0.05, 0.39, 0.49, 0.525],
      "ミックスグリル": [11, 0.05, 0.595, 0.72, 0.73],
      "ラムのランプステーキ": [2, 0.05, 0.8, 0.45, 0.88],
      "ビーフステーキ": [2, 0.565, 0.8, 0.97, 0.88],
      "プリンとティラミスクラシコの盛合せ": [13, 0.36, 0.11, 0.64, 0.225],
      "ミルクジェラート": [13, 0.04, 0.315, 0.33, 0.43],
      "ジェラート＆シナモンフォッカチオ": [13, 0.67, 0.52, 0.96, 0.64],
      "コーヒーゼリー＆ミルクジェラート": [13, 0.36, 0.52, 0.64, 0.64],
      "チョコレートケーキ": [13, 0.67, 0.315, 0.96, 0.43],
      "チョコレートケーキ＆ミルクジェラート": [13, 0.36, 0.315, 0.64, 0.43],
      "トリフアイスクリーム": [13, 0.04, 0.52, 0.33, 0.64] } },
    lunch2610: { w: 1022, h: 1730, items: {
      "ランチ ミートソースボロニア風": [1, 0.52, 0.62, 0.97, 0.73],
      "ランチ オニオンソースのハンバーグ": [1, 0.52, 0.23, 0.97, 0.39] } },
    morning: { w: 1820, h: 1288, items: {
      "フォッカチオ(モーニング)": [1, 0.505, 0.535, 0.62, 0.63],
      "フォッカチオセット": [1, 0.52, 0.29, 0.74, 0.44],
      "焼きシナモンフォッカチオ": [1, 0.015, 0.545, 0.122, 0.632],
      "焼きシナモンフォッカチオセット": [1, 0.525, 0.095, 0.7, 0.22],
      "焼きシナモンフォッカチオコンビ": [1, 0.015, 0.2, 0.245, 0.4],
      "パンチェッタとチーズのパニーニ": [1, 0.262, 0.545, 0.368, 0.632],
      "パンチェッタとチーズのパニーニセット": [1, 0.76, 0.095, 0.985, 0.22],
      "パンチェッタとチーズのパニーニコンビ": [1, 0.265, 0.2, 0.49, 0.4],
      "朝のバッファローモッツァレラのカプレーゼ": [1, 0.262, 0.76, 0.368, 0.855] } }
  };
  // 公式サイトの朝サイゼのページ（/asasaize/）にある1品ずつの写真。取得データに写真がないときに使う
  const SZ_PHOTO = {
    "焼きシナモンフォッカチオ": "asasaize_block2_1", "焼きシナモンフォッカチオコンビ": "asasaize_block2_2",
    "焼きシナモンフォッカチオセット": "asasaize_block2-3", "パンチェッタとチーズのパニーニ": "asasaize_block3_1",
    "パンチェッタとチーズのパニーニコンビ": "asasaize_block3_2", "パンチェッタとチーズのパニーニセット": "asasaize_block3_3",
    "フォッカチオ(モーニング)": "asasaize_block4_1", "フォッカチオモーニング": "asasaize_block4_1", "フォッカチオセット": "asasaize_block4_2",
  };
  const szPhoto = name => SZ_PHOTO[name] ? `https://www.saizeriya.co.jp/files/${SZ_PHOTO[name]}.webp` : null;
  function szCrop(name) {
    for (const [book, b] of Object.entries(SZ_CROPS)) {
      const v = b.items[name];
      if (v) return { book, w: b.w, h: b.h, page: v[0], box: v.slice(1) };
    }
    return null;
  }
  // 切り出し写真をSVGで作る（ページは500px角のタイルに分かれているので、範囲にかかるタイルだけ並べる）
  // 4倍サイズ（jpg_4）のタイルを使う（2倍サイズの倍の解像度。範囲は割合なのでそのまま使える）
  // ゆで太郎：公式サイトに1品ずつの写真がないので、公式メニュー表（/menu/ の画像）から切り出す。範囲は画像に対する割合（目で見て決めた）
  // メニュー表が新しくなったら（ファイル名が変わったら）範囲を取り直す
  const YD_IMG = "https://yudetaro.jp/wp-content/uploads/2026/12/";
  const YD_CROPS = {
    "grand.webp": { w: 1200, h: 1700, items: {
      "ミニかつ丼": [0.328, 0.115, 0.443, 0.183], "ミニ海老天とじ丼": [0.549, 0.115, 0.664, 0.183], "ミニもつ炒め丼": [0.762, 0.115, 0.877, 0.183],
      "月見とろろミニ丼": [0.292, 0.205, 0.462, 0.272], "ミニのり弁（白身）": [0.541, 0.2, 0.672, 0.272], "ミニ焼鯖炙りたらこごはん": [0.764, 0.205, 0.879, 0.27],
      "ミニ野菜かきあげ丼": [0.328, 0.29, 0.446, 0.36], "ミニカツカレー": [0.52, 0.3, 0.67, 0.366], "ミニカレー": [0.767, 0.3, 0.898, 0.366],
      "かつ丼": [0.32, 0.39, 0.456, 0.455], "カツカレー": [0.533, 0.395, 0.689, 0.46], "カレーライス": [0.762, 0.395, 0.905, 0.46],
      "天そば": [0.09, 0.507, 0.23, 0.585], "鴨南蛮そば": [0.246, 0.513, 0.38, 0.585], "肉茄子そば": [0.385, 0.513, 0.52, 0.585],
      "天玉そば": [0.525, 0.513, 0.659, 0.585], "野菜かきあげそば": [0.664, 0.513, 0.798, 0.585], "かけそば": [0.803, 0.513, 0.938, 0.585],
      "天もり": [0.098, 0.625, 0.303, 0.698], "鴨せいろ": [0.328, 0.625, 0.5, 0.695], "肉茄子せいろ": [0.549, 0.625, 0.73, 0.695],
      "月見とろろそば": [0.795, 0.625, 0.946, 0.695], "薬味そば": [0.098, 0.735, 0.271, 0.795], "冷し 野菜かきあげそば": [0.352, 0.735, 0.5, 0.8],
      "もり": [0.631, 0.737, 0.779, 0.8], "ざる": [0.795, 0.737, 0.946, 0.8], "肉中華そば": [0.095, 0.83, 0.241, 0.915], "中華そば": [0.243, 0.83, 0.389, 0.915],
    } },
    "topping2-scaled.jpg": { w: 1810, h: 2560, items: {
      "大海老天": [0.118, 0.207, 0.266, 0.294], "海老天": [0.282, 0.213, 0.397, 0.294], "野菜かきあげ天": [0.438, 0.218, 0.545, 0.294],
      "ちくわ天（2ヶ）": [0.594, 0.224, 0.718, 0.294], "天ぷらの盛り合わせ": [0.75, 0.218, 0.947, 0.3], "白身フライ": [0.299, 0.376, 0.397, 0.452],
      "ハーフカツ": [0.447, 0.376, 0.545, 0.452], "コロッケ": [0.586, 0.382, 0.677, 0.452], "ご飯": [0.701, 0.497, 0.8, 0.545],
      "おひたし": [0.282, 0.64, 0.356, 0.685], "納豆（薬味ねぎ付き）": [0.586, 0.632, 0.66, 0.69], "温泉玉子": [0.315, 0.756, 0.397, 0.8],
    } },
    "../../2018/11/MB_TOP1-13.webp": { w: 1201, h: 1931, items: {   // 期間限定の告知（大海老天・開運そば）
      "大海老天そば": [0.043, 0.49, 0.309, 0.605], "冷し 大海老天そば": [0.33, 0.49, 0.628, 0.605], "大海老天丼": [0.64, 0.49, 0.957, 0.605],
      "開運そば": [0.596, 0.77, 0.984, 0.96],
    } },
    "morning.jpg": { w: 1200, h: 1700, items: {
      "朝そばおろし": [0.24, 0.33, 0.512, 0.454], "朝そばたまご": [0.6, 0.33, 0.86, 0.454], "朝ら～": [0.2, 0.523, 0.463, 0.65],
      "朝食セット（月見とろろ）": [0.151, 0.745, 0.315, 0.826], "朝食セット（焼鯖ごはん）": [0.348, 0.763, 0.463, 0.826], "朝食セット（納豆）": [0.488, 0.751, 0.627, 0.826],
      "朝食セット（野菜かきあげ丼）": [0.652, 0.76, 0.767, 0.826], "朝食セット（カレー）": [0.791, 0.763, 0.939, 0.826],
    } },
  };
  function ydCrop(name) {
    let n = name.replace(/（そば1\.5倍）$/, "").replace(/^(2枚|特)(もり|ざる).*$/, "$2").replace(/^肉茄子1\.5枚せいろ$/, "肉茄子せいろ")
      .replace(/^ハーフそば$/, "かけそば").replace(/^朝そば(おろし|たまご)・.*$/, "朝そば$1").replace(/^満腹(かつ丼|カツカレー)セット$/, "$1")
      .replace(/^満腹カレーセット$/, "カレーライス").replace(/^ミニのり弁セット （白身）$/, "ミニのり弁（白身）").replace(/^ミニ大海老天丼セット$/, "大海老天丼").replace(/^(ミニ.+|月見とろろミニ丼)セット$/, "$1");
    for (const [file, b] of Object.entries(YD_CROPS)) if (b.items[n]) return { src: new URL(file, YD_IMG).href, w: b.w, h: b.h, box: b.items[n] };
    return null;
  }
  function cropSVG(cr, onerr) {
    if (cr.src) {   // 1枚の画像（ゆで太郎のメニュー表など）から切り出す
      const [a, b, c, d] = cr.box, W = cr.w, H = cr.h;
      return clipSVG(a * W, b * H, (c - a) * W, (d - b) * H, `<image href="${cr.src}" x="0" y="0" width="${W}" height="${H}"${onerr ? ` onerror="${onerr}"` : ""}/>`);
    }
    const T = 500, W = cr.w * 2, H = cr.h * 2, cols = Math.ceil(W / T), rows = Math.ceil(H / T);
    const [a, b, c, d] = cr.box, x0 = a * W, y0 = b * H, x1 = c * W, y1 = d * H;
    const pg = String(cr.page).padStart(4, "0");
    let tiles = "";
    for (let r = Math.floor(y0 / T); r <= Math.min(rows - 1, Math.floor(y1 / T)); r++)
      for (let q = Math.floor(x0 / T); q <= Math.min(cols - 1, Math.floor(x1 / T)); q++) {
        const n = String(r * cols + q + 1).padStart(4, "0");
        // 右端・下端のタイルは500pxより小さいので、実際の大きさで置く
        const tw = Math.min(T, W - q * T), th = Math.min(T, H - r * T);
        tiles += `<image href="${SZ_BOOK}${cr.book}/book/jpg_4/${pg}/${n}.jpg" x="${q * T}" y="${r * T}" width="${tw + 1}" height="${th + 1}" preserveAspectRatio="none"${onerr ? ` onerror="${onerr}"` : ""}/>`;
      }
    return clipSVG(x0, y0, x1 - x0, y1 - y0, tiles);
  }
  // 範囲の外（メニュー表のとなりの商品・文字）は白で隠す。meet だと枠の余白に範囲の外が見えてしまうため
  let clipN = 0;
  function clipSVG(x, y, w, h, body) {
    // 写真と同じく枠の帯いっぱいに表示（slice）。横長すぎる範囲は上下に白を足して縦横比を2.2までにし、左右が切れすぎないようにする
    const cx = x.toFixed(1), cy = y.toFixed(1), cw = w.toFixed(1), chh = h.toFixed(1);
    let vh = h, vy = y;
    if (w / h > 2.2) { vh = w / 2.2; vy = y - (vh - h) / 2; }
    const id = "cp" + (++clipN), vb = `${x.toFixed(1)} ${vy.toFixed(1)} ${w.toFixed(1)} ${vh.toFixed(1)}`;
    return `<svg class="crop" viewBox="${vb}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><clipPath id="${id}"><rect x="${cx}" y="${cy}" width="${cw}" height="${chh}"/></clipPath></defs><g clip-path="url(#${id})">${body}</g></svg>`;
  }



  // 写真のない商品に、同じお店の「同じ料理」の公式写真を使う（サイズ違い・セットの部品・トッピングをのせたカレーなど）
  // 「単品」のおかずで、同じ料理の定食・セットがあるもの（松のやの単品唐揚げ＋ライスなど）。ふつうは定食を頼むので、メインにしない
  const RX_SINGLE = /単品|\(単品\)/;
  const singleCore = n => (n || "").normalize("NFKC").replace(/【[^】]*】/g, "").replace(/[(（][^)）]*[)）]/g, "")
    .replace(/単品|定食|御膳|膳|セット|ランチ|ごはん付き?|ライス付き?|[“”"'\s・]/g, "");
  function markSingleDup(items) {
    const isSingle = i => i.single || RX_SINGLE.test(i.displayName || i.name || "");
    // 同じ料理を含む定食・セット（「いくらのせサーモンレアかつ定食」「ロースかつ＆海老フライ定食」など、名前に含まれていればよい）
    const full = items.filter(i => i.role === "メイン" && !isSingle(i)).map(i => singleCore(i.displayName || i.name)).filter(Boolean);
    for (const i of items) {
      if (i.role !== "メイン" || !isSingle(i)) continue;
      const c = singleCore(i.displayName || i.name).replace(/\d+(個|枚|尾|本|貫)$/, "");
      if (c.length >= 2 && full.some(f => f.includes(c))) i.singleDup = true;
    }
  }
  function fillImages(items) {
    const withImg = items.filter(i => i.img);
    if (!withImg.length) return;
    const base = n => (n || "").normalize("NFKC")
      .replace(/[(（][^)）]*[)）]/g, "").replace(/\s+/g, "")
      .replace(/^(温|冷)小/, "").replace(/(シングル|ダブル|\d+個|\d+本|\d+枚)$/, "").replace(/^(ハーフ|たっぷり|単品)/, "");
    const byBase = new Map();
    for (const i of withImg) { const b = base(i.name); if (b && !byBase.has(b)) byBase.set(b, i.img); }
    for (const it of items) {
      if (it.img) continue;
      const b = base(it.name);
      let img = byBase.get(b);
      if (!img && /[＆&]/.test(it.name)) {                       // 「温小うどん＆とり天2個」など：後ろの部品から
        for (const part of it.name.split(/[＆&]/).reverse()) { img = byBase.get(base(part)); if (img) break; }
      }
      if (!img && b.length >= 2) {                               // 「チキンカツ」→「チキンカツカレー」など、名前＋カレー・丼・定食…の料理（短い名前の商品ほど優先）
        const hit = withImg.filter(i => { const x = base(i.name); return x.startsWith(b) && /^(カレー|丼|定食|セット|うどん|そば|バーガー)$/.test(x.slice(b.length)); })
          .sort((a, c) => a.name.length - c.name.length)[0];
        if (hit) img = hit.img;
      }
      if (img) { it.img = img; it.imgFromOther = true; }
    }
  }

  function prepare(data) {
    const chains = {};
    const C = data.chains;
    // 「画像なし」の代わりの画像は使わない
    for (const ch of Object.values(C)) {
      for (const i of ch.items || []) if (/noimage/i.test(i.img || "")) i.img = "";
      if (Array.isArray(ch.sets)) for (const s of ch.sets) if (/noimage/i.test(s.img || "")) s.img = "";
    }
    // コンビニ共通：重複をまとめ、付け合わせ・加熱が必要な生野菜を除き、料理の系統を付ける
    const COND = /福神漬|紅しょうが|ふりかけ|ドレッシング|からし|たれ$|ソース$|もやし|野菜炒めセット|炒め用|鍋用|緑黄色野菜ミックス|バンズパン|食パン/;
    // 甘いパンは食事の主食にしない（デザート扱い）
    const SWEET_BREAD = /あんぱん|粒あん|つぶあん|こしあん|あんバター|クリームパン|メロンパン|チョコ|ジャム|ホイップ|カスタード|フレンチトースト|シュガー|メープル|蒸しケーキ|デニッシュ|バナナ|いちご|苺|キャラメル|ドーナツ|ワッフル|ミルクフランス|練乳|はちみつ|蜂蜜|ケーキ|ティラミス|ハチミツ|プリン|マロン|小倉|蒸しパン|じゃりぱん|おいも|ミルクティー|紅茶|バタースコッチ|シナモン|あずき|あんこ|パイ|アップル|スイートポテト|甘納豆/;
    const conbini = (list, key) => {
      const seen = new Set();
      return list.filter(i => !seen.has(i.name) && seen.add(i.name))
        .map(i => ({ ...i, chain: key, role: COND.test(i.name) ? "除外" : (i.role === "主食" && SWEET_BREAD.test(i.name)) ? "デザート" : i.role }))
        .map(i => ({ ...i, genre: genreOf(i) }));
    };
    if (C.seven) {
      const items = conbini(C.seven.items, "seven");
      chains.seven = { key: "seven", name: C.seven.name, short: "7", color: "#e8590c", logo: "https://upload.wikimedia.org/wikipedia/commons/4/40/7-eleven_logo.svg", logoFit: { scale: 0.74, x: 0, y: 0 }, sub: C.seven.region + "の商品", items, sets: [] };
    }
    if (C.lawson) {
      const items = conbini(C.lawson.items, "lawson");
      chains.lawson = { key: "lawson", name: C.lawson.name, short: "L", color: "#0068b7",
        logo: "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/24/bf/38/24bf386d-6a4c-1580-a87b-7c7f2b52bb14/LawsonAppIcon-0-0-1x_U007epad-0-1-sRGB-85-220.png/512x512bb.png",
        logoFit: { scale: 1.0, x: 0, y: 0 }, sub: C.lawson.region + "の商品", items, sets: [] };
    }
    if (C.saizeriya) {
      // PFCは外部サイトの推定値（公式カロリーに合わせて補正済み）。推定値がない商品は提案に使わない
      const items = C.saizeriya.items.map(i => ({ ...i, chain: "saizeriya",
        // スパゲッティ・ボンゴレは公式の分類が副菜・スープでも1皿のパスタなのでメイン
        role: i.p == null ? "推定なし" : (/スパゲッティ|ボンゴレ|ペンネ|ペペロンチーノ|カルボナーラ|ソースシシリー|タラコソース$/.test(i.name) ? "メイン" : i.role),
        img: i.img || szPhoto(i.name) || undefined,
        crop: (i.img || szPhoto(i.name)) ? undefined : szCrop(i.name) || undefined,
        rice: !/ハンバーグ|ディアボラ|チキンのチーズ焼き|グリル|ステーキ/.test(i.name) }));
      chains.saizeriya = { key: "saizeriya", name: C.saizeriya.name, short: "サ", color: "#00843d",
        logo: "https://www.saizeriya.co.jp/files/saizeriya_favicon-300x300.png", logoFit: { scale: 0.86, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.mcd) {
      const SWEET = /ソフトツイスト|パイ|パンケーキ|フルーリー|サンデー|クッキー|マカロン|ドーナツ|ケーキ/;
      const items = C.mcd.items.filter(i => i.price > 0).map(i => ({ ...i, chain: "mcd",
        role: (i.role === "サイド" && SWEET.test(i.name)) ? "デザート・カフェ" : i.role }));
      const byId = Object.fromEntries(C.mcd.items.map(i => [i.id, i]));
      const sets = C.mcd.sets.filter(s => s.burger.length && (s.side.length || s.drink.length)).map(s => ({ ...s, byId }));
      chains.mcd = { key: "mcd", name: C.mcd.name, short: "M", color: "#d62300", logo: "https://www.mcdonalds.co.jp/assets/images/mcd-logo.svg", logoFit: { scale: 1.12, x: 0, y: 1.5 }, sub: "単品・セット", items, sets };
    }
    if (C.sukiya) {
      // 朝食メニューにしかない小鉢（ベーコン・牛小鉢）は朝だけ
      const items = C.sukiya.items.map(i => ({ ...i, chain: "sukiya", displayName: i.size ? `${i.name}（${i.size}）` : i.name,
        role: (i.role === "サイド" && /らーめん|うどん|そば$/.test(i.name)) ? "メイン" : i.role, rice: (i.role === "サイド" && /らーめん/.test(i.name)) ? false : i.rice,
        daypart: (i.cat === "morning" && /^(ベーコン|牛小鉢)$/.test(i.name)) ? ["朝"] : i.daypart }));
      chains.sukiya = { key: "sukiya", name: C.sukiya.name, short: "す", color: "#c92a2a", logo: "https://www.sukiya.jp/apple-touch-icon.png", logoFit: { scale: 0.86, x: 0.9, y: 0.8 }, sub: "サイズ別", items, setsByCat: C.sukiya.sets || {} };
    }
    if (C.matsuya) {
      // サイズごとに1商品。牛めしなどの栄養は店内で付くみそ汁込み（miso）
      const items = C.matsuya.items.filter(i => i.role !== "トッピング").map(i => ({ ...i, chain: "matsuya",
        displayName: i.size ? `${i.name}（${i.size}）` : i.name }));
      chains.matsuya = { key: "matsuya", name: C.matsuya.name, short: "松", color: "#1d4fa3",
        logo: "https://www.matsuyafoods.co.jp/matsuya/img/common/logo.png", logoFit: { scale: 0.86, x: 0, y: 0 },
        sub: "サイズ別", items, sets: [] };
    }
    if (C.mos) {
      const items = C.mos.items.map(i => ({ ...i, chain: "mos", displayName: i.size ? `${i.name}（${i.size}）` : i.name,
        // トーストは朝モスの単品（バーガーのサイドにはしない）
        role: /^トースト$/.test(i.name) ? "朝単品" : i.role }));
      const byId = Object.fromEntries(items.map(i => [i.id, i]));
      // セット：バーガーに「セット料金」を足すと、サイド＋ドリンクが付く。1つの商品として扱う
      const setItems = [];
      for (const st of C.mos.sets || []) {
        const side = byId[st.side]; if (!side) continue;
        for (const did of st.drinks || []) {
          const d = byId[did]; if (!d) continue;
          const parts = [side, d];
          setItems.push({ id: `mosset-${st.name}-${side.id}-${d.id}`, role: "__mosset", chain: "mos", name: st.name, displayName: st.name,
            parts: parts.map(x => x.displayName || x.name), sideId: side.id, price: st.add,
            kcal: sum(parts, "kcal"), p: sum(parts, "p"), f: sum(parts, "f"), c: sum(parts, "c"), salt: sum(parts, "salt"),
            fiber: sum(parts, "fiber"), drinkKcal: d.kcal, img: side.img || "" });
        }
      }
      chains.mos = { key: "mos", name: C.mos.name, short: "モ", color: "#c8102e",
        logo: "https://www.mos.jp/common/svg/logo.svg", logoFit: { scale: 0.8, x: 0, y: 0 },
        sub: "単品・セット", items, setItems, sets: [] };
    }
    if (C.hottomotto) {
      // ごはんの量（ミニ盛・並盛・大盛）ごとに1商品。料理の系統（和・洋・アジア）がそろうように genre を付ける
      const items = C.hottomotto.items.map(i => ({ ...i, chain: "hottomotto",
        displayName: i.size ? `${i.name}（ごはん${i.size}）` : i.name, genre: genreOf(i) }));
      chains.hottomotto = { key: "hottomotto", name: C.hottomotto.name, short: "ほ", color: "#e60012",
        logo: "https://www.hottomotto.com/include/img/hm-header/logo_header_white.png", logoBg: "#e60012",
        logoFit: { scale: 0.84, x: 0, y: 0 }, sub: (C.hottomotto.region || "東京都") + "の価格", items, sets: [] };
    }
    if (C.nakau) {
      // サイズ（小盛・並盛・大盛…、うどんは小・並・大）ごとに1商品。丼・うどんには、それぞれのセット（setCat）を付けられる
      // 同じ商品が「朝食」と「サイド」「おすすめ」など2つのカテゴリに出るので、名前とサイズでまとめる（時間帯の制限がない方を残す）
      const byKey = new Map();
      for (const i of C.nakau.items) {
        const k = i.role === "サイドセット" ? i.id : i.name + "|" + (i.size || "");
        const old = byKey.get(k);
        if (!old || ((old.daypart || []).length && !(i.daypart || []).length)) byKey.set(k, i);
      }
      // セット（はいからうどん(小)・みそ汁＆サラダなど）は写真がないので、中身の商品の写真を借りる（いちばん大きい部品を優先）
      const imgOf = {};
      for (const i of C.nakau.items) if (i.img && i.role !== "サイドセット") imgOf[i.name.replace(/\s/g, "")] = imgOf[i.name.replace(/\s/g, "")] || i.img;
      const partImg = name => {
        if (imgOf[name.replace(/\s/g, "")]) return imgOf[name.replace(/\s/g, "")];
        const parts = name.replace(/\s/g, "").replace(/\(.*?\)|（.*?）/g, m => /・/.test(m) ? "" : "").split(/[＆&]/);
        const alias = { "温小うどん": "はいからうどん", "冷小うどん": "冷やしはいからうどん", "とん汁": "具だくさんとん汁", "みそ汁": "みそ汁" };
        for (const p of parts) {
          const base = p.replace(/[（(].*$/, "");
          const k = alias[base] || base;
          if (imgOf[k]) return imgOf[k];
        }
        const m = name.match(/鶏から|とり天/);                                // 鶏からごはんセットなど
        return m ? (imgOf[m[0] === "鶏から" ? "鶏から1個" : "とり天2個"] || "") : "";
      };
      const items = [...byKey.values()].map(i => ({ ...i, chain: "nakau", displayName: i.size ? `${i.name}（${i.size}）` : i.name,
        role: i.role === "メイン" && /アイス|プリン/.test(i.name) ? "デザート" : i.role === "メイン" && /ラテ|ジュース|茶$/.test(i.name) ? "飲み物" : i.role,
        img: i.img || (i.role === "サイドセット" ? partImg(i.name) : "") }));
      chains.nakau = { key: "nakau", name: C.nakau.name, short: "な", color: "#d7000f",
        // なか卯のサイトの logo.png は親会社（ZENSHO）のロゴなので使わない。グループ公式サイトのブランド画像（赤い四角のロゴ）を拡大して四角をタイルいっぱいにする
        logo: "https://www.zensho.co.jp/jp/img/brand-thumb-04.webp", logoBg: "#b3020c", logoFit: { scale: 2.0, x: 0, y: 0 }, sub: "サイズ別", items, sets: [] };
    }
    if (C.yoshinoya) {
      // サイズごとに1商品。定食・膳・朝食はみそ汁付き（miso）なので、みそ汁・〜セットは重ねない
      // 「から揚げ（単品）」と「から揚げ単品（1個）」のように、別のページに同じ商品があるので、値段と栄養が同じものはまとめる
      const seenY = new Set();
      const items = C.yoshinoya.items.filter(i => i.role !== "トッピング")
        .map(i => (i.role === "メイン" && /から揚げ（単品）|から揚げ\(単品\)/.test(i.name)) ? { ...i, role: "サイド", rice: false } : i)
        .filter(i => { const k = [i.role, i.price, i.kcal, i.p, i.f, i.c, i.size || ""].join("|"); if (seenY.has(k)) return false; seenY.add(k); return true; })
        .map(i => ({ ...i, chain: "yoshinoya",
        displayName: i.size ? `${i.name}（${i.size}）` : i.name }));
      chains.yoshinoya = { key: "yoshinoya", name: C.yoshinoya.name, short: "吉", color: "#f08300",
        logo: "https://www.yoshinoya.com/assets/images/logo.svg", logoFit: { scale: 0.9, x: 0, y: 0 }, sub: "サイズ別", items, sets: [] };
    }
    if (C.coco) {
      // カレーはライス300g（店の標準）。トッピングはカレーにだけ1つ足せる
      // 「特定原材料を使用していないカレー」は袋入りでトッピングできないので使わない
      const items = C.coco.items.filter(i => !/特定原材料/.test(i.name))
        .map(i => ({ ...i, chain: "coco", displayName: i.name, role: i.role === "トッピング" ? "カレートッピング" : i.role }));
      chains.coco = { key: "coco", name: C.coco.name, short: "Co", color: "#f6ab00",
        logo: "https://www.ichibanya.co.jp/assets/images/common/ogp.png", logoBg: "#f4f1e9",
        logoFit: { scale: 2.1, x: 0, y: 0 }, sub: "ライス300g", items, sets: [] };
    }
    if (C.yayoiken) {
      // 定食はごはん（白米・おかわり自由）とみそ汁付き（miso）。価格は都道府県ごと
      const items = C.yayoiken.items.map(i => ({ ...i, chain: "yayoiken", displayName: i.name }));
      chains.yayoiken = { key: "yayoiken", name: C.yayoiken.name, short: "や", color: "#e60012",
        logo: "https://www.yayoiken.com/img/logo.svg", logoFit: { scale: 0.88, x: 0, y: 0 },
        sub: (C.yayoiken.region || "東京都") + "の価格", items, sets: [] };
    }
    if (C.ootoya) {
      // 定食（ご飯・味噌汁・漬物付き）と単品を別の商品にしている。価格は店舗ごと
      const items = C.ootoya.items.map(i => ({ ...i, chain: "ootoya", displayName: i.displayName || i.name }));
      chains.ootoya = { key: "ootoya", name: C.ootoya.name, short: "大", color: "#0b196e",
        // ロゴはフッターのSVG（上に「からだにうまい。」の文字）。紺の四角がタイルいっぱいになるよう拡大して中心を合わせる
        logo: "https://www.ootoya.com/img/logo-footer-ootoya.svg", logoBg: "#0b196e", logoFit: { scale: 1.6, x: 0.5, y: -6.5 },
        sub: (C.ootoya.store || "東京都の店舗") + "の価格", items, sets: [] };
    }
    if (C.matsunoya) {
      // 松屋と同じ扱い：サイズごとに1商品、定食の栄養はみそ汁込み（miso）。単品のかつにはライスを付けられる
      const items = C.matsunoya.items.filter(i => i.role !== "トッピング").map(i => ({ ...i, chain: "matsunoya",
        role: i.role === "メイン" && /ポテト|コロッケ/.test(i.name) ? "サイド" : i.role,   // 惣菜の皮付きポテトフライなどはおかずではない
        displayName: i.size ? `${i.name}（${i.size}）` : i.name }));
      chains.matsunoya = { key: "matsunoya", name: C.matsunoya.name, short: "の", color: "#b4252d",
        logo: "https://www.matsuyafoods.co.jp/matsunoya/img/common/logo.png", logoFit: { scale: 0.9, x: 0, y: 0 },
        sub: "サイズ別", items, sets: [] };
    }
    if (C.ringerhut) {
      // ちゃんぽん・皿うどんはふつうの量と「麺少なめ」を1品ずつ。ぎょうざ定食はごはん・スープ・漬物付き（miso）
      // 半チャーハンは「ごはん」扱い（ごはん付きの定食には重ねない）
      const items = C.ringerhut.items.map(i => ({ ...i, chain: "ringerhut", displayName: i.size ? `${i.name}（${i.size}）` : i.name,
        role: /^半チャーハン$|^ごはん$/.test(i.name) ? "ごはん" : i.role }));
      chains.ringerhut = { key: "ringerhut", name: C.ringerhut.name, short: "リ", color: "#e8361c",
        logo: "https://www.ringerhut.jp/common_2017/img/logo.png", logoFit: { scale: 0.9, x: 0.2, y: 0.2 },
        sub: C.ringerhut.zone === "standard" ? "標準価格" : "東京23区の価格", items, sets: [] };
    }
    if (C.hidakaya) {
      // 価格・写真・カロリー・食塩は公式。PFCは材料と量の見積もり×日本食品標準成分表の推定値（pfc_estimates.json）。推定がない商品は使わない
      // ラーメン＋半チャーハン・餃子などの「セット」もメイン1品として入っている
      // 枝豆・砂肝などお酒のつまみは夜だけ（昼の定食・ラーメンには付けない）
      const DRINK_SNACK = /枝豆|そら豆|砂肝|メンマ|ザーサイ|ネギチャーシュー|キムチャーシュー|三品盛|やきとり（|イカ揚げ|チーズ巻き|とうもろこし|ごぼう揚げ|もつ煮（小）|^ニラキムチ$|ドラゴンチキン$|^レモンタルタルチキン$|イワシフライ/;
      const items = C.hidakaya.items.map(i => ({ ...i, chain: "hidakaya", displayName: i.name, role: i.p == null ? "推定なし" : i.role,
        daypart: i.cat === "otsumami" && DRINK_SNACK.test(i.name) ? ["夜"] : (i.daypart || []) }));
      chains.hidakaya = { key: "hidakaya", name: C.hidakaya.name, short: "日", color: "#c8161d",
        // 公式の ogp.png（448×336、白地の真ん中に横長のロゴ293×48）。ロゴの中心が画像の中心から少し左上にあるので戻す
        logo: "https://hidakaya.hiday.co.jp/img/ogp.png", logoFit: { scale: 1.4, x: 0.56, y: 0.45 }, logoBg: "#ffffff",
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.kura) {
      // 価格・カロリー・写真は公式（一皿110円〜店舗・東日本）。PFCは材料からの推定（ネタの量は公式カロリーから逆算）
      // 丼セット（味噌汁付き）に汁物は重ねない。汁物は「重ねない」印（isMiso）を付ける
      const items = C.kura.items.filter(i => !/なかよしプレート|お子さま/.test(i.name)).map(i => ({ ...i, chain: "kura", displayName: i.displayName || i.name,
        role: i.p == null ? "推定なし" : i.role,
        miso: i.role === "丼" && /味噌汁付/.test(i.name), isMiso: i.role === "汁物" }));
      chains.kura = { key: "kura", name: C.kura.name, short: "く", color: "#1a1a1a",
        // 公式のSVGロゴ（656×480、絵が画像いっぱい・中心どおり）
        logo: "https://www.kurasushi.co.jp/common/images/logo.svg", logoFit: { scale: 0.86, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.marugame) {
      // 価格・写真・栄養はすべて公式（サイズ・温冷ごと）。うどん（セットは丼付き）1つ＋天ぷら・おむすび
      const items = C.marugame.items.map(i => ({ ...i, chain: "marugame", displayName: i.displayName || i.name }));
      chains.marugame = { key: "marugame", name: C.marugame.name, short: "丸", color: "#ba1830",
        // 公式の正方形SVG（512×512、赤い角丸の地に白い「丸亀製麺」）。角の透明部分を地の色で埋める
        logo: "https://www.marugame.com/icon.svg", logoFit: { scale: 1.0, x: 0, y: 0 }, logoBg: "#ba1830",
        sub: "サイズ別", items, sets: [] };
    }
    if (C.subway) {
      // 価格・写真・栄養はすべて公式。サンド（レギュラー・フットロング）かサラダ1つ＋ポテト・スープ・クッキー。モーニングのセットはドリンク付きの価格で朝だけ
      const items = C.subway.items.map(i => ({ ...i, chain: "subway", displayName: i.displayName || i.name }));
      chains.subway = { key: "subway", name: C.subway.name, short: "S", color: "#008740",
        // 公式の正方形SVG（150×150、緑の地にロゴ、中心どおり）
        logo: "https://subway.co.jp/assets/img/common/logo_simple.svg", logoFit: { scale: 1.0, x: 0, y: 0 }, logoBg: "#008740",
        sub: "レギュラー・フットロング", items, sets: [] };
    }
    if (C.kfc) {
      // 公式PDF（栄養・メニュー価格）から作った一覧。自動取得が禁止されているので写真はなし
      const items = C.kfc.items.map(i => ({ ...i, chain: "kfc", displayName: i.displayName || i.name }));
      chains.kfc = { key: "kfc", name: C.kfc.name, short: "KFC", color: "#e4002b",
        // 公式SVG（60×60、バケツの絵。絵が少し上に寄っているので下へ）
        logo: "https://www.kfc.co.jp/images/footer/kfc-logo.svg", logoFit: { scale: 0.9, x: 0, y: 0.83 },
        sub: "公式PDFの価格", items, sets: [] };
    }
    if (C.tenya) {
      // 価格・写真は公式の店内メニュー、栄養は公式PDF（店内用）。天丼・定食はみそ汁付き。藪そばは冷・温を別の商品
      // つけそばの写真は鴨・カレーが並んだ告知の画像（ほぼ正方形、下半分は文字）なので、それぞれの写真の部分だけ切り出す。
      // 一覧のカードの価格は「990円」だけなので、鴨つけそば（1,190円）は200円足す（取得し直したデータは tenya.py で直っている）
      const TY_LIMITED = [
        [/冬幸天丼と藪そば|海鮮づくし天丼と藪そば|ご馳走天丼と藪そば/, [0.0, 0.3, 1.0, 1.0]],
        [/冬幸天丼$/, [0.34, 0.3, 1.0, 0.86]],
        [/海鮮づくし天丼$/, [0.24, 0.4, 0.98, 0.88]],
        [/ご馳走天丼$/, [0.3, 0.3, 1.0, 0.86]],
      ];
      const TY_TSUKE = { "鴨": [0.505, 0.095, 0.995, 0.63], "カレー": [0.005, 0.095, 0.495, 0.63] };
      const items = C.tenya.items.map(i => {
        // 期間限定の天丼・セットの写真は告知の画像（左上に商品名・価格の文字）なので、料理の部分だけ切り出す（目で見て決めた範囲）
        const lim = TY_LIMITED.find(([rx]) => rx.test(i.name));
        if (lim && i.img) return { ...i, chain: "tenya", displayName: i.displayName || i.name, crop: { src: i.img, w: 1000, h: 1000, box: lim[1] }, img: undefined };
        const t = /つけそば/.test(i.name) && TY_TSUKE[i.temp];
        if (!t) return { ...i, chain: "tenya", displayName: i.displayName || i.name };
        return { ...i, chain: "tenya", displayName: i.displayName || i.name, price: i.temp === "鴨" && i.price < 1190 ? i.price + 200 : i.price,
          crop: { src: i.img, w: 1000, h: 1000, box: t }, img: undefined };
      });
      chains.tenya = { key: "tenya", name: C.tenya.name, short: "て", color: "#1d2f6f",
        // 公式SVG（300×85、紋＋「てんや」の文字）
        logo: "https://www.tenya.jp/assets/img/common/logo_tenya.svg", logoFit: { scale: 0.92, x: 0, y: 0 },
        sub: "公式PDFの栄養", items, sets: [] };
    }
    if (C.hanamaru) {
      // 価格・写真は公式の商品ページ、栄養は公式PDF（サイズごと）。うどん1杯＋天ぷら・おにぎり・ミニ丼
      const items = C.hanamaru.items.map(i => ({ ...i, chain: "hanamaru", displayName: i.displayName || i.name }));
      chains.hanamaru = { key: "hanamaru", name: C.hanamaru.name, short: "は", color: "#eb5c01",
        // 公式SVG（412×507、花の絵の下に「はなまるうどん」の縦長ロゴ）
        logo: "https://www.hanamaruudon.com/assets/img/shared/f-logo.svg", logoFit: { scale: 0.88, x: 0, y: 0 }, logoBg: "#ffffff",
        sub: "サイズ別", items, sets: [] };
    }
    if (C.misterdonut) {
      // 価格（イートイン）・写真は公式の商品一覧、栄養は公式PDF。飲茶（麺・チャーハン）・おかずパイ・ドーナツ・コーンスープ
      const items = C.misterdonut.items.map(i => ({ ...i, chain: "misterdonut", displayName: i.displayName || i.name }));
      chains.misterdonut = { key: "misterdonut", name: C.misterdonut.name, short: "ミ", color: "#e8382e",
        // 公式PNG（260×160、絵と「Mister Donut」の文字が画像いっぱい）
        logo: "https://www.misterdonut.jp/common_2022/images/logo.png", logoFit: { scale: 0.9, x: 0, y: 0 },
        sub: "イートイン価格", items, sets: [] };
    }
    if (C.ohsho) {
      // 価格は店舗ごと（調布店のメニューの控え）、カロリーは公式PDF、PFCは材料からの推定
      const items = C.ohsho.items.map(i => ({ ...i, chain: "ohsho", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.role }));
      chains.ohsho = { key: "ohsho", name: C.ohsho.name, short: "王", color: "#d7000f",
        // 公式PNG（923×192、横長の「大阪王将」ロゴ）
        logo: "https://www.osaka-ohsho.com/assets/images/common/logo.png", logoFit: { scale: 0.92, x: 0, y: 0 },
        sub: "PFCは推定値・調布店の価格", pfcEstimated: true, items, sets: [] };
    }
    if (C.hamasushi) {
      // 価格・写真は公式のメニューページ、カロリーは公式PDF、PFCは材料からの推定（くら寿司と同じ作り方）
      const items = C.hamasushi.items.map(i => ({ ...i, chain: "hamasushi", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.role }));
      chains.hamasushi = { key: "hamasushi", name: C.hamasushi.name, short: "は", color: "#0c2340",
        // 公式サイトに大きいロゴがないので、OGP画像（1200×630、真ん中に約240pxの紺の四角いロゴ）を拡大して四角をタイルいっぱいに
        logo: "https://www.hama-sushi.co.jp/assets/common/img/og_images_hs.png", logoFit: { scale: 4.5, x: 0, y: 0 }, logoBg: "#0c2340",
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.gusto) {
      // 価格・カロリー・食塩・写真は公式の商品ページが読む公開JSON、PFCは材料からの推定。ハンバーグ・ステーキ・グリルはライスなし（ライス・セットを足す）
      const items = C.gusto.items.map(i => ({ ...i, chain: "gusto", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.role }));
      chains.gusto = { key: "gusto", name: C.gusto.name, short: "ガ", color: "#d7000f",
        // 公式SVG（150×150の正方形）
        logo: "https://www.skylark.co.jp/site_resource/gusto/images/logo.svg", logoFit: { scale: 0.92, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.bamiyan) {
      // ガストと同じ公開JSON、PFCは材料からの推定。中華のおかず（ごはんなし）とラーメンには「ごはん・半チャーハン・餃子」などのセットを足す
      const items = C.bamiyan.items.map(i => ({ ...i, chain: "bamiyan", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.role }));
      chains.bamiyan = { key: "bamiyan", name: C.bamiyan.name, short: "バ", color: "#e60012",
        // 公式SVG（ガストと同じ場所。公開ページで要確認）
        logo: "https://www.skylark.co.jp/site_resource/bamiyan/images/logo.svg", logoFit: { scale: 0.86, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.jonathan) {
      // ガストと同じ公開JSON、PFCは材料からの推定。ライス・和食セットは公式カロリーがないのでカロリーも推定
      const items = C.jonathan.items.map(i => ({ ...i, chain: "jonathan", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.role }));
      chains.jonathan = { key: "jonathan", name: C.jonathan.name, short: "ジ", color: "#e60033",
        // 公式SVG（赤い楕円のロゴ）
        logo: "https://www.skylark.co.jp/site_resource/jonathan/images/logo.svg", logoFit: { scale: 0.95, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.yumean) {
      // ガストと同じ公開JSON、PFCは材料からの推定。和食・そば・うどん・鍋
      const items = C.yumean.items.map(i => ({ ...i, chain: "yumean", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.role }));
      chains.yumean = { key: "yumean", name: C.yumean.name, short: "夢", color: "#a52a2a",
        // 公式SVG（「夢庵」の文字）
        logo: "https://www.skylark.co.jp/site_resource/yumean/images/logo.svg", logoFit: { scale: 0.92, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.choushi) {
      // カロリーは公式PDF、価格は公式のグランドメニューの画像（目で読んだ）、PFCは材料からの推定（はま寿司と同じ作り方）。1皿が高めのグルメ回転寿司
      const items = C.choushi.items.map(i => ({ ...i, chain: "choushi", displayName: i.displayName || i.name }));
      chains.choushi = { key: "choushi", name: C.choushi.name, short: "銚", color: "#1b2a5c",
        // 公式サイトのフッターのロゴ（flogo.png 368×152、背景透明。これより大きいものがない）
        logo: "https://www.choushimaru.co.jp/wp/wp-content/themes/choushimaru/img/flogo.png", logoFit: { scale: 0.92, x: 0, y: 0 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.freshness) {
      // 価格・写真は公式のメニュー一覧、栄養は公式PDF。セットは「バーガー＋570円（ポテトR・れんこんフライ・コールスロー＋ドリンクT）」
      const items = C.freshness.items.map(i => ({ ...i, chain: "freshness", displayName: i.displayName || i.name }));
      chains.freshness = { key: "freshness", name: C.freshness.name, short: "F", color: "#00613a",
        // 公式の icon.png（512×512、白地に緑の「FRESHNESS BURGER」）
        logo: "https://www.freshnessburger.co.jp/images/icon.png", logoFit: { scale: 1.0, x: 0, y: 0 },
        sub: "セットはドリンクTつき", items, sets: [] };
    }
    if (C.starbucks) {
      // フードだけ（ドリンクはまだ）。栄養は公式の栄養成分JSON、価格は公式メニューの店内価格
      const items = C.starbucks.items.map(i => ({ ...i, chain: "starbucks", displayName: i.displayName || i.name }));
      chains.starbucks = { key: "starbucks", name: C.starbucks.name, short: "ス", color: "#006241",
        // 公式SVG（ヘッダーのサイレンのロゴ）
        logo: "https://www.starbucks.co.jp/common/images/header/logo.svg", logoFit: { scale: 0.86, x: 0, y: 0 },
        sub: "フードのみ・店内価格", items, sets: [] };
    }
    if (C.tullys) {
      // フード・スイーツ（ドリンクはまだ）。栄養は公式の栄養成分ページのJSON、価格は商品ページ
      const items = C.tullys.items.map(i => ({ ...i, chain: "tullys", displayName: i.displayName || i.name }));
      chains.tullys = { key: "tullys", name: C.tullys.name, short: "T", color: "#14332f",
        // 公式SVG（ヘッダーのロゴ、縦長55×64）
        logo: "https://www.tullys.co.jp/assets/images/common/header/logo.svg", logoFit: { scale: 0.8, x: 0, y: 0 },
        sub: "フードのみ", items, sets: [] };
    }
    if (C.kourakuen) {
      // 価格・栄養・写真とも公式のグランドメニュー。らーめん＋餃子・ご飯もの
      const items = C.kourakuen.items.map(i => ({ ...i, chain: "kourakuen", displayName: i.displayName || i.name, role: /^味玉$/.test(i.name) ? "トッピング" : i.role }));   // 味玉はらーめんに足すものだけ
      chains.kourakuen = { key: "kourakuen", name: C.kourakuen.name, short: "幸", color: "#e60012",
        // 公式SVG（180×59の横長ロゴ）
        logo: "https://www.kourakuen.co.jp/images/logo.svg", logoFit: { scale: 0.9, x: 0, y: 0 },
        sub: "公式の栄養成分", items, sets: [] };
    }
    if (C.wendys) {
      // 価格・写真は公式メニュー、栄養は公式PDF。セットは「バーガー・パスタ＋ポテトM／チリM／チリポテト＋ドリンク」
      const items = C.wendys.items.map(i => ({ ...i, chain: "wendys", displayName: i.displayName || i.name }));
      chains.wendys = { key: "wendys", name: C.wendys.name, short: "W", color: "#db002e",
        // 公式サイトのロゴ（logo_wfk.png 170×132、赤い四角に白文字。これより大きいものがない）。赤い背景で四角をタイルいっぱいに
        logo: "https://wendys-firstkitchen.co.jp/common/img/logo_wfk.png", logoFit: { scale: 1.1, x: 0, y: -4 }, logoBg: "#db002e",
        sub: "セットはドリンクつき", items, sets: [] };
    }
    if (C.yude) {
      // 価格・カロリーは公式PDF（店内価格）、PFCは材料からの推定。写真は公式にないので料理の線画
      const items = C.yude.items.map(i => ({ ...i, chain: "yude", displayName: i.displayName || i.name, role: i.p == null ? "推定なし" : i.name === "ご飯" ? "白ごはん" : i.role, crop: i.img ? undefined : ydCrop(i.name) || undefined }));   // ご飯だけの間食は出さない
      chains.yude = { key: "yude", name: C.yude.name, short: "ゆ", color: "#1d2a6e",
        // 公式サイトのフッターのロゴ（337×391、背景透明。キャラクター＋「江戸切りそば ゆで太郎」）
        logo: "https://yudetaro.jp/wp-content/themes/yudetaro/img/footer/footer_logo.png", logoFit: { scale: 0.92, x: 0, y: -2 },
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.yamaoka) {
      // カロリーは公式PDF（スープまで全部）、PFCは材料からの推定。ラーメン1杯＋ギョーザ・ごはんもの・トッピング
      const items = C.yamaoka.items.map(i => ({ ...i, chain: "yamaoka", displayName: i.displayName || i.name }));
      chains.yamaoka = { key: "yamaoka", name: C.yamaoka.name, short: "山", color: "#dc4013",
        // 公式SVG（ヘッダーのロゴ 202×43、白抜き）をサイトのヘッダーと同じ朱色の地に
        logo: "https://www.yamaokaya.com/images/common/logo_02.svg", logoFit: { scale: 0.9, x: 0, y: -3 }, logoBg: "#dc4013",
        sub: "PFCは推定値", pfcEstimated: true, items, sets: [] };
    }
    if (C.doutor) {
      // ミラノサンド・ドック・ホットサンドなどのフードとデザート。モーニング・セットはドリンク（S）込みの価格で、朝だけ
      const items = C.doutor.items.map(i => ({ ...i, chain: "doutor", role: i.role === "主食" ? "メイン" : i.role, displayName: i.withDrink ? `${i.name}（ドリンク付き）` : i.name }));
      chains.doutor = { key: "doutor", name: C.doutor.name, short: "ド", color: "#1a1a1a",
        // 公式の ogp.png（1200×630）の真ん中に540×140のロゴ。拡大して見やすく
        logo: "https://www.doutor.co.jp/dcs/common/images/ogp.png", logoFit: { scale: 1.9, x: 0, y: 0 }, sub: "フード", items, sets: [] };
    }
    if (C.excelsior) {
      // ドトールと同じ作り。パニーニ・エクセごはん・パスタ・スーププレート・モーニングセット（ドリンク込み、朝だけ）・ケーキ
      const items = C.excelsior.items.map(i => ({ ...i, chain: "excelsior", role: i.cat === "soup" ? "汁物" : i.role, displayName: i.withDrink ? `${i.name}（ドリンク付き）` : i.name }));
      chains.excelsior = { key: "excelsior", name: C.excelsior.name, short: "E", color: "#00553f",
        // 公式の ogp.png（1200×630、白地の真ん中に540×163のロゴ）を拡大
        logo: "https://www.doutor.co.jp/exc/common/images/ogp.png", logoFit: { scale: 1.8, x: 0, y: 0 }, sub: "フード", items, sets: [] };
    }
    if (C.mycurry) {
      // 松屋フーズのカレー専門店。栄養は商品ページの並盛だけ（ほかのサイズは使わない）
      const items = C.mycurry.items.map(i => ({ ...i, chain: "mycurry", displayName: i.displayName || i.name }));
      chains.mycurry = { key: "mycurry", name: C.mycurry.name, short: "カ", color: "#5a3a1e",
        // 公式サイトのロゴ（logo.png 312×156、鍋の絵と「マイカリー食堂」の文字）
        logo: "https://www.matsuyafoods.co.jp/mycurry/img/common/logo.png", logoFit: { scale: 0.95, x: 0, y: 7 }, sub: "並盛のみ", items, sets: [] };
    }
    if (C.joyfull) {
      // 価格は関東の店のメニュー表（税込）、栄養は公式PDF。ハンバーグ・グリルはライスなしで、和食セット・洋食セット・サラダセットを付ける
      const items = C.joyfull.items.map(i => ({ ...i, chain: "joyfull", displayName: (i.displayName || i.name) + (i.withDrink ? "（ドリンクバー付き）" : ""),
        isMiso: i.role === "汁物" || /和食セット/.test(i.name), miso: i.miso || /和食セット/.test(i.name) }));
      chains.joyfull = { key: "joyfull", name: C.joyfull.name, short: "J", color: "#481800",
        // 公式サイトの白抜きSVG（320×72、マークと「Joyfull」）を、ロゴの文字の色（こげ茶）の地に置く。色つきのロゴはマークが切れたPNGしかない
        logo: "https://files.joyfull.co.jp/assets/front/img/joyfull-logo-white.svg", logoFit: { scale: 0.86, x: 0, y: 0 }, logoBg: "#481800",
        sub: "関東の店の価格", items, sets: [] };
    }
    if (C.veloce) {
      // サンドイッチ・焼きたてドッグ・パスタ・リゾット・カレー・スイーツ。モーニングは単品の価格（ドリンクなし）で朝だけ
      const items = C.veloce.items.map(i => ({ ...i, chain: "veloce", displayName: i.displayName || i.name, role: /ピーナッツ|ジャム/.test(i.name) ? "デザート" : i.role }));   // 甘いサンドはおやつ
      chains.veloce = { key: "veloce", name: C.veloce.name, short: "V", color: "#a6192e",
        // 公式SVG（ヘッダーのロゴ 240×64）
        logo: "https://c-united.co.jp/veloce/assets/images/common/logo.svg", logoFit: { scale: 0.9, x: 0, y: 0 },
        sub: "フードのみ", items, sets: [] };
    }
    for (const c of Object.values(chains)) if (c.key !== "saizeriya") fillImages(c.items);
    for (const c of Object.values(chains)) markSingleDup(c.items);
    // 名前の途中の改行（なか卯の「鶏そぼろ\nまぜのっけ…」など）は消す
    for (const c of Object.values(chains)) for (const i of c.items) {
      if (/\n/.test(i.name || "")) i.name = i.name.replace(/\s*\n\s*/g, "");
      if (/\n/.test(i.displayName || "")) i.displayName = i.displayName.replace(/\s*\n\s*/g, "");
    }
    return chains;
  }

  // ---------- 時間帯で使える商品か ----------
  function availableAt(item, chain, meal) {
    const dp = item.daypart || [];
    // 朝はやっていない・朝向きでないお店（ココイチ・リンガーハット）
    if (meal === "breakfast" && (chain === "coco" || chain === "ringerhut")) return false;
    // 山岡家の朝は朝ラーメンだけ。ジョイフル・ジョナサン・マックの朝は朝のメニュー（と朝に頼めるサイド）だけ
    if (meal === "breakfast" && chain === "yamaoka" && item.role === "メイン" && !dp.includes("朝")) return false;
    if (meal === "breakfast" && (chain === "joyfull" || chain === "jonathan") && item.role === "メイン" && !dp.includes("朝") && !/モーニング|朝食|朝定食/.test(item.name || "")) return false;
    if (meal === "breakfast" && chain === "mcd" && !dp.some(d => d.includes("朝") || d.includes("24時間"))) return false;
    // コンビニの家族向けの袋（3個以上入り）は1人の1食には出さない。朝にラーメン・焼そば・パスタなどの麺は出さない
    if ((chain === "seven" || chain === "lawson") && /[3-9３-９]\s*(個|本|枚)入/.test(item.name || "")) return false;
    if (meal === "breakfast" && (chain === "seven" || chain === "lawson") && item.role === "麺・一品") return false;
    // 名前に「ランチ」とあるものは昼だけ（ほっともっとの得弁ランチなど）
    if (/ランチ/.test(item.name || "") && meal !== "lunch") return false;
    // 朝ごはんに揚げ物の単品（から揚げ・とり天・フライ）は足さない（朝定食のアジフライなどメインは別）
    if (meal === "breakfast" && item.role !== "メイン" && item.role !== "セット" && !dp.includes("朝") && chain !== "mcd" && chain !== "mos" && chain !== "subway" && chain !== "kfc" &&
      /から揚|唐揚|からあげ|とり天|鶏から|フライ|ポテト(?!サラダ)|竜田|かつ|カツ|コロッケ|チヂミ|餃子|ぎょうざ|ギョーザ|チキンステーキ|ナゲット/.test(item.name || "")) return false;
    if (chain === "mcd") {
      if (!dp.length || dp.some(d => d.includes("24時間"))) return true;
      if (meal === "breakfast") return dp.some(d => d.includes("朝"));
      if (meal === "lunch") return dp.some(d => d.includes("レギュラー") || d.includes("ひる"));
      if (meal === "dinner") return dp.some(d => d.includes("レギュラー") || d.includes("夜"));
      if (meal === "late") return dp.some(d => d.includes("夜"));
      return dp.some(d => d.includes("レギュラー") || d.includes("夜"));
    }
    if (chain === "saizeriya") {
      if (dp.includes("朝")) return meal === "breakfast";
      if (dp.includes("昼")) return meal === "lunch";
      return meal !== "breakfast";
    }
    if (chain === "ootoya" && meal === "breakfast") return false;   // 朝の営業はない
    if (chain === "matsuya" || chain === "matsunoya" || chain === "mos" || chain === "nakau" || chain === "yoshinoya" || chain === "yayoiken" || chain === "ootoya" || chain === "doutor" || chain === "excelsior" || chain === "subway" || chain === "joyfull" || chain === "veloce") {
      if (chain === "veloce" && item.after11 && meal === "breakfast") return false;   // 11時から
      if (dp.includes("朝")) return meal === "breakfast";
      if (dp.includes("昼")) return meal === "lunch";
      if (dp.includes("夕")) return meal === "dinner" || meal === "late" || meal === "snack";   // 15時から販売など
      return true;
    }
    if (chain === "marugame") return meal !== "breakfast";
    if (chain === "ohsho") return meal !== "breakfast";
    if (chain === "mycurry") return meal !== "breakfast";
    if (chain === "freshness") return meal !== "breakfast";
    if (chain === "kourakuen") return meal !== "breakfast";
    if (chain === "yamaoka") return (item.daypart || []).includes("朝") ? meal === "breakfast" : true;   // 朝ラーメンは朝5〜11時
    if (chain === "wendys") return meal !== "breakfast";
    if (chain === "tenya" || chain === "hanamaru") return meal !== "breakfast";   // 朝の営業はほぼない
    if (chain === "misterdonut") return meal !== "breakfast" || item.role !== "メイン";   // 朝は飲茶なし
    if (chain === "kfc") return meal !== "breakfast";        // 朝の営業はない   // 朝の営業はほぼない
    if (chain === "hamasushi") return meal !== "breakfast";
    if (chain === "choushi") return meal !== "breakfast";
    if (chain === "bamiyan") return (dp.includes("昼") ? meal === "lunch" : true) && meal !== "breakfast";
    if (chain === "yumean") return (dp.includes("昼") ? meal === "lunch" : true) && meal !== "breakfast";
    if (chain === "gusto" || chain === "jonathan") {   // 朝（OPEN〜10:30）のメニュー、平日ランチ（ライス付き）、それ以外は10:30から
      if (dp.includes("朝")) return meal === "breakfast";
      if (dp.includes("昼")) return meal === "lunch";
      return meal !== "breakfast";
    }
    if (chain === "kura") {
      if (meal === "breakfast") return false;   // 朝は営業していない
      if (dp.includes("昼")) return meal === "lunch";
      return true;
    }
    if (chain === "hidakaya") return meal !== "breakfast" && !dp.includes("夜");   // 朝の営業はない。お酒のつまみは食事の提案に出さない
    if (chain === "sukiya") {
      if (dp.includes("朝")) return meal === "breakfast";
      if (dp.includes("夜")) return meal === "dinner" || meal === "late";
      return true;
    }
    // ほかのお店も「朝だけ」「昼だけ」の印は守る（ゆで太郎の朝そばなど）
    if (dp.includes("朝") && !dp.includes("昼") && !dp.includes("夜")) return meal === "breakfast";
    if (dp.includes("昼") && !dp.includes("朝") && !dp.includes("夜")) return meal === "lunch";
    return true;
  }

  // ---------- 組み合わせの「型」 ----------
  // 各スロット：{roles, min, max, filter?}
  function templates(chainKey, meal, opt) {
    const dessert = opt.allowDessert ? [{ roles: ["デザート", "デザート・カフェ"], min: 0, max: 1 }] : [];
    if (meal === "snack") {
      if (chainKey === "seven" || chainKey === "lawson") return [[{ roles: ["主食", "主菜", "副菜", "デザート", "汁物"], min: 1, max: 2 }]];
      if (chainKey === "mcd") return [[{ roles: ["サイド", "デザート・カフェ", "バーガー"], min: 1, max: 2 }]];
      if (chainKey === "saizeriya") return [[{ roles: ["副菜", "汁物", "デザート", "主食"], min: 1, max: 2 }]];
      if (chainKey === "matsuya" || chainKey === "matsunoya") return [[{ roles: ["サイド", "汁物", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "ringerhut") return [[{ roles: ["サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "doutor") return [[{ roles: ["メイン", "デザート"], min: 1, max: 1 }]];
      if (chainKey === "excelsior") return [[{ roles: ["メイン", "デザート", "汁物"], min: 1, max: 1 }]];
      if (chainKey === "mycurry") return [[{ roles: ["サイド", "汁物"], min: 1, max: 2 }]];
      if (chainKey === "joyfull") return [[{ roles: ["サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "veloce") return [[{ roles: ["メイン", "デザート"], min: 1, max: 1 }]];
      if (chainKey === "kfc") return [[{ roles: ["チキン", "サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "subway") return [[{ roles: ["サイド", "デザート", "汁物"], min: 1, max: 2 }]];
      if (chainKey === "marugame") return [[{ roles: ["サイド", "ごはん"], min: 1, max: 2 }]];
      if (chainKey === "hanamaru") return [[{ roles: ["サイド", "ごはん"], min: 1, max: 2 }]];
      if (chainKey === "tenya") return [[{ roles: ["サイド"], min: 1, max: 2 }]];
      if (chainKey === "misterdonut") return [[{ roles: ["ドーナツ", "パイ"], min: 1, max: 2 }]];
      if (chainKey === "ohsho") return [[{ roles: ["餃子", "サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "freshness") return [[{ roles: ["サイド", "汁物"], min: 1, max: 2 }], [{ roles: ["バーガー"], min: 1, max: 1 }]];
      if (chainKey === "starbucks") return [[{ roles: ["スイーツ", "メイン"], min: 1, max: 1 }]];
      if (chainKey === "tullys") return [[{ roles: ["スイーツ", "メイン"], min: 1, max: 1 }]];
      if (chainKey === "kourakuen") return [[{ roles: ["餃子", "サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "yamaoka") return [[{ roles: ["餃子", "ごはん"], min: 1, max: 1 }]];
      if (chainKey === "wendys") return [[{ roles: ["サイド", "汁物", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "yude") return [[{ roles: ["トッピング", "ごはん"], min: 1, max: 2 }]];
      if (chainKey === "kura") return [[{ roles: ["寿司", "サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "hamasushi") return [[{ roles: ["寿司", "サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "choushi") return [[{ roles: ["寿司", "サイド"], min: 1, max: 2 }]];
      if (chainKey === "gusto") return [[{ roles: ["サイド", "デザート", "ごはん"], min: 1, max: 2 }]];
      if (chainKey === "jonathan" || chainKey === "yumean") return [[{ roles: ["サイド", "デザート", "ごはん"], min: 1, max: 2 }]];
      if (chainKey === "bamiyan") return [[{ roles: ["サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "hidakaya") return [[{ roles: ["サイド", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "mos") return [[{ roles: ["サイド", "汁物", "デザート", "バーガー"], min: 1, max: 2 }]];
      if (chainKey === "hottomotto") return [[{ roles: ["サイド", "汁物", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "nakau" || chainKey === "yoshinoya" || chainKey === "yayoiken" || chainKey === "ootoya") return [[{ roles: ["サイド", "汁物", "デザート"], min: 1, max: 2 }]];
      if (chainKey === "coco") return [[{ roles: ["サイド", "デザート", "飲み物"], min: 1, max: 2 }]];
      return [[{ roles: ["サイド", "汁物", "飲み物"], min: 1, max: 2 }]];
    }
    if (chainKey === "seven" || chainKey === "lawson") return [
      [{ roles: ["弁当", "麺・一品"], min: 1, max: 1 }, { roles: ["主菜"], min: 0, max: 1 }, { roles: ["副菜"], min: 0, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
      [{ roles: ["主食"], min: 1, max: 2, sameGroup: true }, { roles: ["主菜"], min: 0, max: 1 }, { roles: ["副菜"], min: 0, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "mcd") return [
      // バーガーは1個まで（倍バーガーなど量の多いメニューで調整する）
      [{ roles: ["__set"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, ...dessert],
      ...(opt.flexible ? [[{ roles: ["バーガー"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert]] : []),
    ];
    if (chainKey === "saizeriya") return [
      // 料理1品＋サラダ・前菜・スープ。肉料理にはライスかフォッカチオを付けられる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["副菜"], min: 0, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["主食"], min: 0, max: 1, needNoRice: true }, ...dessert],
    ];
    if (chainKey === "matsuya" || chainKey === "matsunoya") return [
      // メイン1つ＋（生野菜生玉子セットなどのサイドセット）か（汁物・サイド）。単品・皿にはライスを付けられる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイドセット"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert],
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "mos") return [
      // マックと同じく、バーガー1つ＋セット（サイド＋ドリンク）が基本。スープやもう1品のサイドも付けられる
      [{ roles: ["バーガー"], min: 1, max: 1 }, { roles: ["__mosset"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
      ...(opt.flexible ? [[{ roles: ["バーガー"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert]] : []),
    ];
    if (chainKey === "nakau") return [
      // 丼・うどん1つ＋（はいからうどん・みそ汁＆サラダなどのセット）か（汁物・サイド）
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイドセット"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, ...dessert],
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "yoshinoya") return [
      // 丼・定食・皿1つ＋（お新香セットなどのみそ汁付きセット）か（汁物・サイド）。皿にはご飯を付けられる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイドセット"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }],
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }],
    ];
    if (chainKey === "coco") return [
      // カレー（麺）1つ＋トッピング1つまで＋サラダ・サイド
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["カレートッピング"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "nakau") return [
      // 丼・うどん1つ＋（はいからうどん・みそ汁＆サラダなどのセット）か（汁物・サイド）
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイドセット"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, ...dessert],
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "yoshinoya") return [
      // 丼・定食・皿1つ＋（お新香セットなどのみそ汁付きセット）か（汁物・サイド）。皿にはご飯を付けられる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイドセット"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }],
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }],
    ];
    if (chainKey === "coco") return [
      // カレー（麺）1つ＋トッピング1つまで＋サラダ・サイド
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["カレートッピング"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["飲み物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "yayoiken" || chainKey === "ootoya") return [
      // 定食（ごはん・みそ汁付き）か単品・丼1つ＋小鉢・おかず。単品にはご飯・汁物を付けられる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, ...dessert],
    ];
    if (chainKey === "ringerhut") return [
      // ちゃんぽん・皿うどん・ぎょうざ定食1つ＋ぎょうざ・半チャーハンなど
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, ...dessert],
    ];
    if (chainKey === "hidakaya") return [
      // ラーメン・セット・定食・炒飯・炒め物の単品1つ＋餃子・おつまみ。ごはんのないもの（ラーメン・炒め物の単品）にはライス・半チャーハンを足せる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, ...dessert],
    ];
    if (chainKey === "hamasushi") return [
      // 寿司3〜7皿＋汁物（みそ汁・茶碗蒸し）・サイド・麺・デザート
      [{ roles: ["寿司"], min: 3, max: 7 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["麺"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "bamiyan") return [
      // チャーハン・ラーメン・おかず1つ＋（ごはんのないメインに）ごはん・半チャーハン・餃子などのセット＋点心・逸品＋デザート
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["白ごはん", "セット"], min: 0, max: 1, needNoRice: true }, { roles: ["サイド"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "jonathan" || chainKey === "yumean") return [
      // メイン1つ＋（ごはんのないメインに）ライス・小丼・セット＋小さなおかず・サラダ・天ぷら＋汁物＋デザート
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["白ごはん", "ごはん", "セット"], min: 0, max: 1, needNoRice: true }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "gusto") return [
      // メイン1つ＋（ライスなしのメインに）ライス・パン・ミニ丼・セット＋小さなおかず・サラダ＋スープ＋デザート
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["白ごはん", "ごはん", "セット"], min: 0, max: 1, needNoRice: true }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "choushi") return [
      // 1皿が高いので寿司2〜6皿＋茶碗蒸し・一品・麺
      [{ roles: ["寿司"], min: 2, max: 6 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["麺"], min: 0, max: 1 }],
    ];
    if (chainKey === "kura") return [
      // 寿司3〜7皿＋汁物・サイド・麺（らーめん・うどん）・デザート
      [{ roles: ["寿司"], min: 3, max: 7 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["麺"], min: 0, max: 1 }, ...dessert],
      // 平日ランチの丼（昼だけ）＋寿司を少し
      [{ roles: ["丼"], min: 1, max: 1 }, { roles: ["寿司"], min: 0, max: 2 }, ...dessert],
    ];
    if (chainKey === "marugame") return [
      // うどん1杯＋天ぷら0〜2＋おむすび・いなり・白ごはん（丼付きのセットには付けない）
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }],
    ];
    if (chainKey === "hanamaru") return [
      // うどん1杯＋天ぷら0〜2＋おにぎり・いなり・ライス・ミニ丼・カレー
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1 }],
    ];
    if (chainKey === "tullys") return [
      // サンド・ホットドッグ・パスタ1つ＋サラダ・スイーツ
      [{ roles: ["メイン"], min: 1, max: 2 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["スイーツ"], min: 0, max: 1 }],
    ];
    if (chainKey === "yamaoka") return [
      // ラーメン・つけ麺1杯＋ギョーザ・ごはんもの（ライス・丼・チャーハン）＋トッピング
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["餃子"], min: 0, max: 1 }, { roles: ["ごはん", "白ごはん"], min: 0, max: 1 }, { roles: ["トッピング"], min: 0, max: 1 }],
    ];
    if (chainKey === "kourakuen") return [
      // らーめん（またはセット）1杯＋餃子・ご飯もの・小皿・デザート
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["餃子"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["トッピング"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "wendys") return [
      // バーガー・パスタ1つ＋セット（ポテトM・チリM・チリポテト＋ドリンク）か単品のサイド・チリ＋デザート
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["セット"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "yude") return [
      // そば・セット1つ＋ミニ丼・ご飯（ご飯つきのセットには付けない）＋天ぷら・小鉢
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["ごはん", "白ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["トッピング"], min: 0, max: 2 }],
    ];
    if (chainKey === "starbucks") return [
      // サンドイッチなど1〜2つ＋スイーツ0〜1
      [{ roles: ["メイン"], min: 1, max: 2 }, { roles: ["スイーツ"], min: 0, max: 1 }],
    ];
    if (chainKey === "freshness") return [
      // バーガー1つ＋セット（サイド＋ドリンク）か単品のサイド＋スープ
      [{ roles: ["バーガー"], min: 1, max: 1 }, { roles: ["セット"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }],
    ];
    if (chainKey === "ohsho") return [
      // 炒飯・天津飯・ラーメンなど1つ＋餃子・春巻きなど
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["餃子"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, ...dessert],
      // おかず（炒め物・揚げ物）＋ごはん（定食のように）＋餃子
      [{ roles: ["おかず"], min: 1, max: 1 }, { roles: ["ごはん"], min: 1, max: 1 }, { roles: ["餃子"], min: 0, max: 1 }, ...dessert],
      // 餃子定食のように：餃子1〜2皿＋ごはん
      [{ roles: ["餃子"], min: 1, max: 2 }, { roles: ["ごはん"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }],
    ];
    if (chainKey === "misterdonut") return [
      // 飲茶（麺・チャーハン）1つ＋おかずパイ・ドーナツ・コーンスープ
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["パイ"], min: 0, max: 1 }, { roles: ["ドーナツ"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }],
      // おかずパイ1〜2つ＋ドーナツ0〜2＋コーンスープ（朝はこちら）
      [{ roles: ["パイ"], min: 1, max: 2 }, { roles: ["ドーナツ"], min: 0, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }],
    ];
    if (chainKey === "tenya") return [
      // 天丼・定食・天ぷらと藪そば1つ＋天ぷらの追加・小鉢＋汁物（みそ汁付きには付けない）・ごはん（天丼・定食には付けない）
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }],
    ];
    if (chainKey === "subway") return [
      // サンド（またはサラダ）1つ＋ポテト・スープ・クッキー
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "kfc") return [
      // バーガーセット（ポテトS・ドリンク付き）＋チキン0〜1
      [{ roles: ["バーガーセット"], min: 1, max: 1 }, { roles: ["チキン"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, ...dessert],
      // バーガー単品＋チキン・サイド
      [{ roles: ["バーガー"], min: 1, max: 1 }, { roles: ["チキン"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, ...dessert],
      // チキン1〜3本＋ビスケット・ポテトなど
      [{ roles: ["チキン"], min: 1, max: 3 }, { roles: ["サイド"], min: 0, max: 2 }, ...dessert],
    ];
    if (chainKey === "doutor") return [
      // サンド・ドック・トースト1〜2つ＋デザート
      [{ roles: ["メイン"], min: 1, max: 2 }, ...dessert],
    ];
    if (chainKey === "excelsior") return [
      // パニーニ・パスタ・エクセごはん1〜2つ＋スープ＋ケーキ
      [{ roles: ["メイン"], min: 1, max: 2 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "joyfull") return [
      // 定食・丼・パスタ・ハンバーグなど1つ＋セット（ライス・パンのないものだけ）＋サラダ・唐揚げなど＋汁物（みそ汁付きには付けない）
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["セット", "ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, ...dessert],
    ];
    if (chainKey === "veloce") return [
      // サンドイッチ・ドッグ・パスタ・リゾット1〜2つ＋スイーツ
      [{ roles: ["メイン"], min: 1, max: 2 }, ...dessert],
    ];
    if (chainKey === "mycurry") return [
      // カレー1皿＋トッピング0〜1＋サラダ・コーンスープ
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["トッピング"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }],
    ];
    if (chainKey === "hottomotto") return [
      // お弁当（ごはん付き）かおかずのみ＋白ごはん。カップスープ・サイドを足せる
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, ...dessert],
    ];
    // すき家
    return [
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["__sukiset"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 1 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["飲み物"], min: 0, max: 1 }],
      [{ roles: ["メイン"], min: 1, max: 1 }, { roles: ["汁物"], min: 0, max: 1 }, { roles: ["サイド"], min: 0, max: 2 }, { roles: ["ごはん"], min: 0, max: 1, needNoRice: true }, { roles: ["飲み物"], min: 0, max: 1 }],
    ];
  }

  // 主食の「同じ系統」判定（おにぎり＋パンを防ぐ）
  function stapleGroup(it) {
    const c = it.cat || "";
    if (/おにぎり|おむすび|寿司/.test(c)) return "rice";
    if (/パン|サンド|ドーナツ/.test(c)) return "bread";
    if (/中華まん/.test(c)) return "bun";
    return c;
  }

  // マックのセットを「1つの商品」に展開
  function expandMcdSets(chain, meal, o) {
    const out = [];
    for (const s of chain.sets) {
      if (!availableAt(s, "mcd", meal)) continue;
      const get = id => s.byId["mcd-" + id];
      const sides = s.side.length ? s.side : [null];
      const drinks = s.drink.length ? dedupe(s.drink, d => d.id) : [null];
      for (const b of s.burger) {
        const bi = get(b.id); if (!bi) continue;
        for (const sd of sides) {
          const si = sd ? get(sd.id) : null; if (sd && !si) continue;
          if (si && !o.allowDessert && /パイ|パンケーキ|ソフト/.test(si.name)) continue;
          // 標準＝ポテトM（朝マックはハッシュポテト）。ポテトの「+50円」はLサイズ変更の料金なので無料扱い
          const isStdSide = !!(si && (/^マックフライポテト/.test(si.name) || /ハッシュポテト/.test(si.name)) && !/シャカシャカ/.test(sd.name));
          const sideAdd = sd ? (isStdSide ? 0 : sd.add) : 0;
          if (!o.flexible && !isStdSide) continue;
          for (const dr of drinks) {
            const di = dr ? get(dr.id) : null; if (dr && !di) continue;
            if (di && !o.okDrink(di)) continue;
            const parts = [bi, si, di].filter(Boolean);
            const price = s.price + sideAdd + (dr ? drinkAdd(dr.name) : 0);
            out.push({
              id: `${s.id}|${b.id}|${sd ? sd.id : ""}|${dr ? dr.id : ""}`, role: "__set", chain: "mcd",
              name: s.name, displayName: s.name, parts: parts.map(x => x.name), price,
              kcal: sum(parts, "kcal"), p: sum(parts, "p"), f: sum(parts, "f"), c: sum(parts, "c"), salt: sum(parts, "salt"),
              drinkKcal: di ? di.kcal : 0, drinkId: dr ? dr.id : null,
              img: s.img || bi.img || "",
            });
          }
        }
      }
    }
    return out;
  }

  // セットで選ぶと追加料金がかかるドリンク（公式サイトの注記より）
  function drinkAdd(name) {
    if (/フラッペ|スムージー/.test(name)) return 200;
    if (/マックフロート/.test(name)) return 70;
    if (/黒烏龍茶|カフェラテ|キャラメルラテ/.test(name)) return 50;
    return 0;
  }

  function dedupe(arr, key) { const s = new Set(); return arr.filter(x => !s.has(key(x)) && s.add(key(x))); }
  function sum(arr, k) { return arr.reduce((a, x) => a + (x[k] || 0), 0); }

  // ---------- 評価（小さいほど良い） ----------
  function score(t, target, goal) {
    const dk = Math.abs(t.kcal - target.kcal) / target.kcal;
    const pUnder = Math.max(0, target.P - t.p) / target.P;
    const pOver = Math.max(0, t.p - target.P * 1.4) / target.P;
    const df = Math.abs(t.f - target.F) / Math.max(target.F, 1);
    const fOver = Math.max(0, t.f - target.F) / Math.max(target.F, 1);
    const dc = Math.abs(t.c - target.C) / Math.max(target.C, 1);
    const kOver = Math.max(0, t.kcal - target.kcal) / target.kcal;
    const w = target.pfcWeight == null ? 1 : target.pfcWeight;   // 推定PFCのお店は重みを軽く
    let s = 1.6 * dk + w * (1.3 * pUnder + 0.3 * pOver + 0.6 * df + 0.4 * dc);
    if (t.fiber !== null && t.fiber !== undefined && target.fiber) s += 0.6 * Math.max(0, target.fiber - t.fiber) / target.fiber;
    if (goal === "lose") s += 0.8 * kOver + 0.4 * fOver;
    if (goal === "gain") s += 0.5 * Math.max(0, target.kcal - t.kcal) / target.kcal;
    return s;
  }

  // ---------- バランスのスコア（0〜100点・画面に出す用）----------
  // カロリー・P・F・C・食物繊維に持ち点を配り、目標からずれた分だけ減点する。
  // 配点は目的で変える。データがない項目（食物繊維など）は除いて、残りの項目で100点に換算する。予算は入れない
  const SCORE_W = {
    keep: { kcal: 30, P: 25, F: 20, C: 15, fiber: 10 },
    lose: { kcal: 35, P: 25, F: 20, C: 10, fiber: 10 },
    gain: { kcal: 35, P: 25, F: 15, C: 15, fiber: 10 },
  };
  const clamp01 = x => Math.max(0, Math.min(1, x));
  const slack = d => Math.max(0, Math.abs(d) - 0.05);     // ±5%以内は満点
  function balanceScore(t, target, goal) {
    const g = SCORE_W[goal] ? goal : "keep", W = SCORE_W[g];
    const rel = (v, T) => (v - T) / Math.max(T, 1e-6);    // 目標に対するずれ（+なら多い）
    const parts = [];
    // カロリー：±40%で0点。減量は多すぎ、増量は少なすぎを厳しく（±25%で0点）
    const dk = rel(t.kcal, target.kcal);
    const kHard = (g === "lose" && dk > 0) || (g === "gain" && dk < 0);
    parts.push({ key: "kcal", label: "カロリー", max: W.kcal, keep: clamp01(1 - slack(dk) / (kHard ? 0.25 : 0.4)), diff: dk });
    // たんぱく質：目標以上なら満点。足りない分は60%不足で0点。目標の1.6倍を超えたら少しずつ減点
    const dp = rel(t.p, target.P);
    parts.push({ key: "P", label: "たんぱく質", max: W.P, keep: dp < 0 ? clamp01(1 + dp / 0.6) : clamp01(1 - Math.max(0, dp - 0.6) / 1.5), diff: dp });
    // 脂質：±60%で0点（減量で多すぎは±40%）
    const df = rel(t.f, target.F);
    parts.push({ key: "F", label: "脂質", max: W.F, keep: clamp01(1 - slack(df) / (g === "lose" && df > 0 ? 0.4 : 0.6)), diff: df });
    // 炭水化物：±60%で0点
    const dc = rel(t.c, target.C);
    parts.push({ key: "C", label: "炭水化物", max: W.C, keep: clamp01(1 - slack(dc) / 0.6), diff: dc });
    // 食物繊維：目標以上なら満点、0gで0点。データがない組み合わせは項目ごと外す
    if (t.fiber != null && target.fiber) {
      const dfi = rel(t.fiber, target.fiber);
      parts.push({ key: "fiber", label: "食物繊維", max: W.fiber, keep: clamp01(1 + Math.min(0, dfi)), diff: dfi, short: Math.max(0, target.fiber - t.fiber) });
    }
    const total = parts.reduce((a, x) => a + x.max, 0);
    for (const x of parts) { x.max = x.max * 100 / total; x.got = x.max * x.keep; }
    const score = Math.round(parts.reduce((a, x) => a + x.got, 0));
    for (const x of parts) { x.max = Math.round(x.max); x.got = Math.round(x.got); }
    return { score, parts };
  }

  // 最終的な並び：画面に出すスコア（高いほど良い）を主にして、細かい差は従来の評価で決める（小さいほど良い）
  function rankScore(t, target, goal) {
    return (100 - balanceScore(t, target, goal).score) / 20 + 0.1 * score(t, target, goal);
  }

  // ---------- 提案 ----------
  function suggest(chain, opts) {
    const { meal, budget, profile, ratio, pinned = [], allowDessert = false, caloricDrinks = false, flexible = false, topN = 5 } = opts;
    const mainFilter = opts.mainFilter || null;               // 気分で絞る：主役の候補を絞る関数
    const excludeMains = new Set(opts.excludeMains || []);   // ほかの案：もう出した主役を除く
    const okDrink = d => caloricDrinks || d.kcal <= 15;
    const target = { ...mealTarget(profile, meal, ratio), pfcWeight: chain.pfcEstimated ? 0.5 : 1 };
    const limit = opts.limit != null ? opts.limit : budget * 1.1;   // 指定がなければ1割までの超過はOK
    const tpls = templates(chain.key, meal, { allowDessert, flexible });

    // 使える商品
    const avail = chain.items.filter(i => i.role !== "除外" && i.role !== "トッピング" && i.role !== "推定なし" && !isCondiment(i) && availableAt(i, chain.key, meal)
      && (i.role !== "飲み物" || okDrink(i)));
    const byRole = {};
    for (const it of avail) (byRole[it.role] = byRole[it.role] || []).push(it);
    if (chain.key === "mcd") byRole.__set = expandMcdSets(chain, meal, { okDrink, allowDessert, flexible });
    if (chain.key === "mos") byRole.__mosset = (chain.setItems || []).filter(s => okDrink({ kcal: s.drinkKcal }));
    if (chain.key === "sukiya") {
      byRole.__sukiset = [];
      for (const [cat, list] of Object.entries(chain.setsByCat || {}))
        for (const s of list) byRole.__sukiset.push({ id: `sukiset-${cat}-${s.name}`, role: "__sukiset", chain: "sukiya", setCat: cat,
          name: s.name, displayName: s.name, price: s.add, kcal: s.kcal, p: s.p, f: s.f, c: s.c, salt: s.salt });
    }

    const pinnedItems = pinned.map(id => chain.items.find(i => i.id === id)).filter(Boolean);
    const pinnedCost = sum(pinnedItems, "price");
    const pinnedRoles = pinnedItems.map(i => i.role);
    const pinnedHasDrink = pinnedItems.some(i => i.role === "飲み物");

    const results = [];
    for (const tpl of tpls) {
      // ピン留めした商品の役割はスロットから1つ減らす
      const slots = tpl.map(s => ({ ...s }));
      for (const r of pinnedRoles) {
        const sl = slots.find(s => s.roles.includes(r) && s.max > 0);
        if (sl) { sl.max -= 1; sl.min = Math.max(0, sl.min - 1); }
      }
      // ピン留めでメイン枠が埋まったら、主役なしでもOK
      let beam = [{ items: pinnedItems.slice(), price: pinnedCost, n: 0 }];
      const steps = [];
      slots.forEach((sl, si) => { for (let k = 0; k < sl.max; k++) steps.push({ ...sl, sid: si, k, min: k < sl.min ? 1 : 0, max: 1 }); });
      for (const slot of steps) {
        let cands = [];
        for (const r of slot.roles) cands = cands.concat(byRole[r] || []);
        if (mainFilter && slot.sid === 0) cands = cands.filter(mainFilter);
        if (pinnedHasDrink && chain.key === "mcd" && slot.roles.includes("__set")) {
          // ドリンクを固定したら、セットのドリンクは0kcalのものに限定
          cands = cands.filter(c => c.drinkKcal <= 15);
        }
        const next = [];
        for (const st of beam) {
          // 同じスロットで前のステップを飛ばしたなら、このステップも飛ばす（重複防止）
          const last = st.slotLast && st.slotLast[slot.sid];
          if (slot.k > 0 && last === undefined) { if (slot.min === 0) next.push(st); continue; }
          if (slot.min === 0) next.push(st);
          expand(st, slot, cands, next, limit);
        }
        beam = prune(next, target, profile.goal, 350);
        if (!beam.length) break;
      }
      for (const st of beam) {
        if (!st.items.length) continue;
        if (!naturalOk(st.items, chain.key)) continue;
        const tot = totals(st.items);
        if (tot.price > limit) continue;
        const overBudget = Math.max(0, tot.price - budget) / budget;   // 予算内を少し優先
        results.push({ items: st.items, ...tot, score: rankScore(tot, target, profile.goal) + 0.015 * st.items.length + 0.6 * overBudget });
      }
    }
    // 多様性：主役（最初の非ピン商品）が同じ案は1つまで
    results.sort((a, b) => a.score - b.score);
    const out = [], usedMain = new Set(), usedKey = new Set();
    for (const r of results) {
      const key = r.items.map(i => i.id).sort().join(",");
      if (usedKey.has(key)) continue;
      const main = (r.items.find(i => !pinned.includes(i.id)) || r.items[0]);
      const mk = main.role === "__set" ? main.name : (main.name || main.id);
      if (usedMain.has(mk) || excludeMains.has(mk)) continue;
      usedKey.add(key); usedMain.add(mk);
      r.mainKey = mk;
      out.push(r);
      if (out.length >= topN) break;
    }
    // セットが基本のお店（マック・モス）で予算内にセットの組み合わせがないときは、単品の組み合わせで出し直す
    if (!out.length && !flexible && (chain.key === "mcd" || chain.key === "mos")) {
      const r = suggest(chain, { ...opts, flexible: true });
      return { ...r, flexibleFallback: true };
    }
    return { target, results: out };
  }

  // 「同じ種類」の判定：サイズ違い（S/M/L）や、ナゲット・チキン系のサイドは1つまで
  // ---------- 組み合わせの自然さ ----------
  // 薬味・追加料金の品・ルーだけの商品は1品として出さない
  const RX_CONDIMENT = /^(刻み|トッピング用)|ふりかけ|刻み(青|白)?ねぎ|ホイップクリーム|エクストラショット|シロップ|ルーのみ|^カレールー$|^\+/;
  // ごはんのお供：白いごはん（定食・朝食・ご飯単品）があるときだけ付ける。丼・麺・カレーや、ごはんのない間食には付けない
  const RX_RICE_FRIEND = /^(納豆|とろろ|国産とろろ|国産大和芋のとろろ|とろろオクラ|明太子|大戸屋節|大戸屋節と黄身のごはんがけセット|しそひじき|なめ茸|なめ茸おろし|角切山椒昆布|ウマだしねば|牛しぐれ煮|長野の味 なめ茸|鶏そぼろ|かつお節オクラ|のり|焼のり|ふりかけ|ふりかけ|旨だれキムチ納豆|まぐろユッケ|【だし茶漬用】ほぐし鮭小鉢|鮭フレーク|お新香|浅漬けお新香|おしんこ|京風つけもの|漬物|塩辛|広島菜|鮭|焼鮭|しゃけ|さば|焼のり|味付のり)$/;
  // 卵：白いごはんか、丼・牛めし（のせて食べる）があるときだけ
  const RX_EGG = /^(生玉子|生たまご|目玉焼き|たまご|玉子|卵|こだわり卵|きみだま|やみつき玉子|半熟玉子|半熟たまご|おんたま|温たま|こだわり温たま|ねぎ玉子|ネギたま|ねぎたま|温泉卵|温泉玉子)$/;
  const coreName = n => (n || "").normalize("NFKC")
    .replace(/[(（][^)）]*[)）]/g, "").replace(/単品|ネギ付|\d+(個|本|枚|コ)入り?|\d+(個|本|枚|コ)/g, "")
    .replace(/^(ミニ|プラス|特製|国産|追加|半熟)/, "").replace(/セット$/, "").replace(/\s/g, "");
  const isCondiment = i => RX_CONDIMENT.test((i.name || "").normalize("NFKC").trim());
  const hasPlainRice = items => items.some(i => i.role === "ごはん" || i.role === "主食" || i.role === "白ごはん" ||
    (i.role === "メイン" && i.rice !== false && (/定食|朝食|御膳|膳$|弁当/.test(i.name || "") ||
      (i.miso && !/丼|めし|重$|カレー|らーめん|うどん|そば/.test(i.name || "")))) ||
    (i.parts || []).some(p => /^(ライス|ごはん|ご飯)/.test(p)));
  const hasDon = items => items.some(i => i.role === "メイン" && /丼|めし|重$/.test(i.name || ""));
  function dupOk(items, c) {
    if (c.role === "飲み物" || c.role === "ごはん") return true;
    // 寿司：巻物（手巻を含む）は1本まで、軍艦はにぎりの皿数まで（にぎり中心の自然な頼み方に）
    if ((c.chain === "kura" || c.chain === "hamasushi" || c.chain === "choushi") && c.role === "寿司") {
      const sushi = items.filter(i => i.role === "寿司"), maki = i => /巻|鉄火|ロール/.test(i.name || "");
      if (maki(c) && sushi.some(maki)) return false;
      if (c.cat === "gunkan" && !maki(c) && sushi.filter(i => i.cat === "gunkan" && !maki(i)).length >= Math.max(1, sushi.filter(i => i.cat !== "gunkan").length)) return false;
    }
    const cn = (c.name || "").normalize("NFKC").replace(/\s/g, ""), cc = coreName(c.name);
    return !items.some(i => {
      if (i.role === "飲み物" || i.role === "ごはん") return false;
      const ci = coreName(i.name);
      return (ci.length >= 2 && cn.includes(ci)) || (cc.length >= 2 && (i.name || "").normalize("NFKC").replace(/\s/g, "").includes(cc));
    });
  }
  // 主食の種類。主食どうしの組み合わせの自然さを見るのに使う
  //   rice＝ごはんもの（定食・丼・カレー…）、wrice＝洋風のごはん（ドリア・ピラフ・オムライス・リゾット）、noodle＝そば・うどん・ラーメン、
  //   pasta、pizza、bread＝サンド・バーガー・ドッグなど主役のパン、sbread＝付け合わせのパン（フォッカチオ・ブールパン・トースト単品…）
  const RX_NOODLE = /そば|蕎麦|うどん|ラーメン|らーめん|中華そば|タンメン|たんめん|麺|ちゃんぽん|皿うどん|焼そば|焼きそば|ビーフン|チャーシューメン|ワンタンメン|つけ汁/;
  const RX_PASTA = /パスタ|スパゲ|ペンネ|ミートソース|カルボナーラ|ボロネーゼ|ボロニア|ペペロンチーノ|ナポリタン|ラザニア|ペスカトーレ|アラビアータ|プッタネスカ|ボンゴレ|明太クリーム|出汁醤油|たらこ$/;
  const RX_PIZZA = /ピザ|マルゲリータ|ピッツァ/;
  const RX_WRICE = /ドリア|ピラフ|オムライス|リゾット|グラタン/;
  const RX_SBREAD = /(?<!フレンチ)トースト$|フォッカチオ|ブールパン|^パン$|^ライス・?パン|米粉入りパン|フランスパン|^トースト|トースト（単品）|ガーリックトースト|ビスケット|^ナン$|ハーフ.*パン|ソフトフランス(パン)?$|ブレッド/;
  const RX_BREAD = /パン(?!ケーキ|ナコッタ)|トースト|サンド|バーガー|ドッグ|ドック|ベーグル|クロワッサン|マフィン|デニッシュ|パニーニ|ミラノ|ラップ|トルティーヤ|スコーン|パイ(?!ナップル)/;
  const RX_RICEDISH = /ライス|ごはん|ご飯|御飯|ゴハン|めし|飯|丼|重$|重（|重\(|チャーハン|炒飯|カレー|ガパオ|ビビンバ|ビンバ|おにぎり|おむすび|いなり|寿司|雑炊|茶漬け|天津|定食|膳|朝食|弁当/;
  function stapleKind(i) {
    if (!i || /デザート|スイーツ|ドーナツ|飲み物|トッピング|カレートッピング|寿司/.test(i.role || "")) return null;
    const n = (i.name || "").normalize("NFKC");
    if (RX_SBREAD.test(n)) return "sbread";
    if (i.role === "セット") return /パン|ブール/.test(n) ? "sbread" : /和食セット|洋食セット|ごはん|ご飯|御飯|ライス|チャーハン|炒飯|丼/.test(n) ? "rice" : null;
    if (i.role === "白ごはん" || i.role === "ごはん") return RX_BREAD.test(n) ? "sbread" : RX_NOODLE.test(n) ? "noodle" : RX_WRICE.test(n) ? "wrice" : "rice";
    if (RX_PASTA.test(n)) return "pasta";
    if (RX_PIZZA.test(n)) return "pizza";
    if (RX_WRICE.test(n)) return "wrice";
    const cat = String(i.cat || "");
    if (/^(pasta|パスタ)$/i.test(cat)) return "pasta";
    if (/^(sandwich|panini|hotdog|サンド|パン|bread|bakery|hamburger|バーガー)$/i.test(cat)) return "bread";
    if (RX_NOODLE.test(n) && !/セット|ごはん付|ご飯付|ライス付|丼|定食|膳/.test(n)) return "noodle";
    if (RX_RICEDISH.test(n)) return "rice";
    if (RX_BREAD.test(n)) return "bread";
    if (i.role === "メイン" && i.rice) return "rice";
    return null;
  }
  // 麺といっしょにするごはんは小さいもの（半チャーハン・ミニ丼・ライス・おにぎり…）だけ。並の丼・カレーと麺を両方は頼みにくい
  const smallRice = i => i.role === "白ごはん" || i.role === "セット" || /半|ミニ|小|おにぎり|おむすび|いなり|ハーフ|^(ライス|ごはん|ご飯|御飯)/.test((i.name || "").normalize("NFKC"));
  const STAPLE_OK = new Set(["noodle+rice", "pasta+sbread", "pizza+sbread", "pasta+pizza", "sbread+wrice"]);
  const CAFE_BURGER = new Set(["mcd", "mos", "kfc", "freshness", "wendys", "subway", "doutor", "excelsior", "veloce", "starbucks", "tullys"]);
  function stapleOk(items, chainKey) {
    const st = items.map(i => [i, stapleKind(i)]).filter(x => x[1]);
    const ks = st.map(x => x[1]);
    if (ks.length <= 1) return true;
    if (chainKey === "seven" || chainKey === "lawson") return ks.length <= 3;   // コンビニはおにぎり2つ・おにぎり＋パンもよくある
    if (CAFE_BURGER.has(chainKey)) {   // カフェ・バーガーはパン2つ（バーガー2つ・サンド2つ）まではよくある。パンとパスタ・ごはんは重ねない
      if (ks.length > 2) return false;
      if (ks.includes("bread") && ks.includes("sbread")) return false;   // サンド＋ただのトーストは頼まない
      return ks.every(k => k === "bread" || k === "sbread") || STAPLE_OK.has([...ks].sort().join("+"));
    }
    if (ks.length > 2) return false;
    const pair = [...ks].sort().join("+");
    if (!STAPLE_OK.has(pair)) return false;
    if (pair === "noodle+rice") { const r = st.find(x => x[1] === "rice")[0]; if (!smallRice(r)) return false; }
    return true;
  }
  const FRY_OK = new Set(["mcd", "mos", "kfc", "freshness", "wendys", "subway", "kura", "hamasushi", "choushi", "tenya", "hanamaru", "marugame", "yude", "seven", "lawson", "coco", "mycurry", "misterdonut"]);
  function naturalOk(items, chainKey) {
    if (items.some(i => i.singleDup && i.role === "メイン")) return false;   // 同じ料理の定食があるのに単品＋ライスにはしない
    if (items.some(isCondiment)) return false;
    if (!/^(kura|hamasushi|choushi)$/.test(chainKey || "") && !stapleOk(items, chainKey)) return false;
    // ラーメンは主役。ほかのメイン（丼・定食）の付け合わせにしない。汁物も重ねない
    const ramen = items.filter(i => /らーめん|ラーメン|中華そば|タンメン|チャーシューメン|ニラ南蛮/.test(i.name || ""));
    if (ramen.length > 1) return false;
    if (ramen.length && items.some(i => !ramen.includes(i) && (i.role === "メイン" || i.role === "汁物" || i.isMiso))) return false;
    // 味噌汁・豚汁はパン・パスタ・ピザなどの洋食に付けない
    if (items.some(i => i.role === "汁物" && /味噌汁|みそ汁|豚汁/.test(i.name || "")) && items.some(i => /サンド|トースト|パン|ピザ|パスタ|ドリア|ホットドッグ/.test(i.name || ""))) return false;
    // 汁物は1つまで。そば・うどん・ラーメンなどの麺に汁物は重ねない（定食・膳・セットは別）
    // みそ汁付きの定食・朝食・牛めし（miso）に、さらに汁物は足さない
    if (items.some(i => i.miso || (i.role === "メイン" && /定食|朝食|膳$|御膳/.test(i.name || "") && !/単品/.test(i.name || ""))) && items.some(i => !i.miso && (i.role === "汁物" || i.isMiso))) return false;
    // ごはん付きでないおかず（ハンバーグなど）に、主食を2つ（ライス＋小さいうどん など）は付けない
    if (items.some(i => i.role === "メイン" && !stapleKind(i)) && items.filter(i => stapleKind(i) && i.role !== "セット").length >= 2) return false;
    // カレーのトッピングに、カレーにもう入っている具を重ねない（エビにこみカレー＋ハーフエビにこみ など）
    for (const t of items) if (t.role === "カレートッピング" || (t.role !== "メイン" && (chainKey === "coco" || chainKey === "mycurry"))) {
      const core = plainName(t).replace(/^ハーフ|[（(].*$/g, "");
      if (core.length >= 2 && items.some(m => m !== t && m.role === "メイン" && (m.name || "").includes(core))) return false;
    }
    // 揚げ物のメイン（から揚弁当・かつ丼・チキン南蛮など）に、さらに揚げ物の単品は足さない（揚げ物を足すのが普通のお店は除く）
    const FRY = /(?<!天津)天(?!津|丼の具)|から揚|唐揚|からあげ|フライ(?!パン)|かつ|カツ|南蛮|竜田|コロッケ|メンチ|チキンステーキ/;
    if (!FRY_OK.has(chainKey) && items.some(i => i.role === "メイン" && FRY.test(i.name || "")) && items.some(i => i.role !== "メイン" && i.role !== "セット" && FRY.test(i.name || "") && !/ポテト/.test(i.name || ""))) return false;
    // 半ラーメン・ミニラーメンはチャーハン・丼などに添えるもの。ライスだけと組み合わせて1食にはしない
    const halfNoodle = items.find(i => i.role === "メイン" && /^(半|ミニ|ハーフ)/.test((i.name || "").normalize("NFKC")) && stapleKind(i) === "noodle");
    if (halfNoodle && !items.some(i => i !== halfNoodle && (stapleKind(i) === "rice" || stapleKind(i) === "wrice") && i.role !== "白ごはん" && !/^(半)?ライス|^ごはん|^ご飯/.test((i.name || "").normalize("NFKC")))) return false;
    if (items.filter(i => i.role === "汁物" || i.isMiso).length > 1) return false;
    // カレーに味噌汁・しじみ汁・とん汁は付けない（カレー屋のスープ・サラダは別）
    if (items.some(i => i.role === "メイン" && /カレー/.test(i.name || "") && !/うどん|そば|南蛮|定食/.test(i.name || "")) && items.some(i => i.role !== "メイン" && /汁|みそ|味噌/.test(i.name || ""))) return false;
    if (items.some(i => i.role === "メイン" && RX_NOODLE.test(i.name || "") && !/定食|膳|セット|ランチ|丼|焼そば|焼きそば|パスタ|皿うどん/.test(i.name || "")) && items.some(i => i.role === "汁物")) return false;
    // メインと同じものをもう1つ足さない（納豆定食＋納豆、キムチ牛めし＋キムチ、目玉焼き朝食＋目玉焼き など）
    const named = items.filter(i => i.role !== "飲み物" && i.role !== "ごはん");
    for (const a of named) for (const b of named) {
      if (a === b) continue;
      const cb = coreName(b.name);
      if (cb.length >= 2 && (a.name || "").normalize("NFKC").replace(/\s/g, "").includes(cb)) return false;
    }
    // コンビニ：弁当・丼・麺など1品で食事になるものに、もう1つ大きいおかず（レバニラ・ハンバーグなど200kcal超）は重ねない
    if ((chainKey === "seven" || chainKey === "lawson") && items.some(i => i.role === "弁当") && items.some(i => i.role === "主菜" && ((i.kcal || 0) > 130 || !/たまご|玉子|卵|サラダチキン|豆腐|納豆|ツナ|サラダ/.test(i.name || "")))) return false;
    if ((chainKey === "seven" || chainKey === "lawson") && items.some(i => i.role === "麺・一品") && items.some(i => i.role === "主菜" && (i.kcal || 0) > 200)) return false;
    if (chainKey === "seven" || chainKey === "lawson") {
      // 漬物（らっきょう・たくあん・キムチ）はごはんもの（弁当・おにぎり）があるときだけ。お酒のつまみ（砂肝など）は出さない
      if (items.some(i => /らっきょう|たくあん|沢庵|漬|キムチ/.test(i.name || "") && i.role !== "主食" && i.role !== "弁当") && !items.some(i => (i.role === "弁当" || i.role === "主食") && stapleKind(i) === "rice")) return false;
      if (items.some(i => /砂肝|おつまみ/.test(i.name || ""))) return false;
      // 麺・パスタとパン（ナーン・菓子パン）は同じ1食にしない
      const kk = items.map(i => stapleKind(i) || (/ナーン|ナン$/.test(i.name || "") ? "bread" : ""));
      if (kk.some(k => k === "noodle" || k === "pasta") && kk.some(k => k === "bread" || k === "sbread")) return false;
      if (items.some(i => /らっきょう|福神漬/.test(i.name || "")) && !items.some(i => /カレー/.test(i.name || "") && i.role !== "副菜")) return false;
      // 同じ料理（ハンバーグ・唐揚げ・カツ など）を2品に重ねない
      const KK = /ハンバーグ|唐揚|から揚|からあげ|カツ|かつ|コロッケ|焼鮭|鮭|焼肉|生姜焼/g, seenK = new Set();
      for (const i of items) for (const k of new Set((i.name || "").match(KK) || [])) { const kk = k.replace(/唐揚|からあげ/, "から揚").replace("かつ", "カツ").replace("焼鮭", "鮭"); if (seenK.has(kk)) return false; seenK.add(kk); }
    }
    if (chainKey === "seven" || chainKey === "lawson") return true;
    const plainName = i => (i.name || "").normalize("NFKC").replace(/[(（].*$/, "").replace(/^(単品|追加)\s*/, "").replace(/[“”"'「」]|^炙り|\s/g, "").replace(/^炙り/, "");
    // 寿司屋の「納豆」「たまご」は寿司なので、ごはんのお供・卵の決まりは使わない
    const sushi = chainKey === "kura" || chainKey === "hamasushi" || chainKey === "choushi";
    const friends = sushi ? [] : items.filter(i => i.role !== "メイン" && (RX_RICE_FRIEND.test(coreName(i.name)) || RX_RICE_FRIEND.test(plainName(i))));
    const eggs = sushi ? [] : items.filter(i => i.role !== "メイン" && (RX_EGG.test(plainName(i)) || RX_EGG.test(coreName(i.name))));
    // 汁物のある麺（らーめん・うどん）に味噌汁は重ねない
    if (sushi && items.some(i => i.role === "麺") && items.some(i => i.role === "汁物")) return false;
    if (friends.length > 1 || eggs.length > 1) return false;
    // 麺が主役のときは、ごはんを足していても納豆・卵などのごはんのお供は付けない（うどん屋の卵は別）
    const noodleMain = items.some(i => i.role === "メイン" && stapleKind(i) === "noodle");
    if (noodleMain && (friends.length || (eggs.length && chainKey !== "hanamaru" && chainKey !== "marugame"))) return false;
    // お酒のつまみ（枝豆・砂肝・そら豆・「おつまみ〜」）は食事の提案には出さない（寿司屋の枝豆は別）
    if (!sushi && items.some(i => i.role !== "メイン" && /^(枝豆|えだまめ|そら豆)$|砂肝|おつまみ/.test((i.name || "").normalize("NFKC")))) return false;
    // ファミレス・定食屋で「ライスなし」のおかず（ハンバーグ・グリル・中華のおかず）は、ライス・パン・セットなしでは出さない
    if (items.some(i => i.role === "メイン" && i.rice === false && !stapleKind(i) && !/サラダ|スープ|鍋/.test(i.name || "")) && !items.some(i => i.role !== "メイン" && (stapleKind(i) || i.role === "セット"))) return false;
    // 卵入りのメイン（とろたま・月見・玉子かけ・目玉焼き など）に卵は足さない
    if (eggs.length && items.some(i => i.role === "メイン" && /玉|たま|卵|月見|エッグ|親子|かつ丼|カツ丼|かつ煮|天津|オムライス|とじ|すき焼|すきやき/.test(i.name || ""))) return false;
    // 同じ具（キムチ・とろろ・納豆・チーズ・明太・鮭・から揚げ・ソーセージ など）が2つの品に入らない
    const KEY = /小エビ|玉子|たまご|卵|月見|たまかけ|温玉|おんたま|ドッグ|ドック|白身フライ|白身魚フライ|キムチ|とろろ|納豆|海老フライ|えびフライ|エビフライ|カキフライ|牡蠣フライ|かきフライ|ハンバーグ|コロッケ|とんかつ|ひれかつ|チーズ|明太|鮭|しゃけ|から揚|唐揚|ソーセージ|ウインナー|ベーコン|目玉焼き|ハムエッグ|餃子|ぎょうざ|チャーハン|炒飯|ドラゴンチキン|タルタルチキン|ちくわ|かき揚げ/g;
    const seenKey = new Set();
    for (const i of items) {
      if (i.role === "飲み物") continue;
      const ks = new Set(((i.name || "") + " " + (i.parts || []).join(" ") + (/のり弁|のりタル/.test(i.name || "") ? " 白身フライ ちくわ" : "")).match(KEY) || []);
      for (const k of ks) { const kk = k.replace("唐揚", "から揚").replace("しゃけ", "鮭").replace("ぎょうざ", "餃子").replace("炒飯", "チャーハン").replace(/^(玉子|たまご|月見|たまかけ|温玉|おんたま)$/, "卵").replace("ドック", "ドッグ").replace("白身魚フライ", "白身フライ"); if (seenKey.has(kk)) return false; seenKey.add(kk); }
    }
    const plain = hasPlainRice(items);
    // ソーセージ・ベーコンの小皿は朝食・定食（白いごはん）かパンのときだけ（丼に足さない）
    if (!sushi && items.some(i => i.role !== "メイン" && /^(ソーセージ|ベーコン|ウインナー|トッピングソーセージ)/.test(plainName(i))) && !plain && !items.some(i => /朝食|朝定食|モーニング/.test(i.name || "") || stapleKind(i) === "bread" || stapleKind(i) === "sbread")) return false;
    // キムチ・お新香はごはんもの（白いごはん・丼）があるときだけ
    if (!sushi && items.some(i => i.role !== "メイン" && /キムチ|お新香|おしんこ|漬物|つけもの/.test(i.name || "") && !/セット|チゲ|鍋|丼|定食/.test(i.name || "")) && !items.some(i => stapleKind(i) === "rice")) return false;
    if (friends.length && !plain) return false;
    // ジョイフルのキムチ（単品）も白いごはんのお供
    if (chainKey === "joyfull" && items.some(i => i.role !== "メイン" && plainName(i) === "キムチ") && !plain) return false;
    // うどん屋の卵（生たまご・半熟たまご）はうどんに乗せるもの：うどんがあるときだけ
    if (eggs.length && (chainKey === "hanamaru" || chainKey === "marugame")) return items.some(i => i.role === "メイン");
    if (eggs.length && !plain && !hasDon(items)) return false;
    return true;
  }

  function kindKeys(c) {
    const names = c.parts ? c.parts : [c.name || ""];
    const keys = [];
    for (const n of names) {
      keys.push("n:" + n.replace(/[(（](S|M|L|ジャンボ)[)）]$/, "").replace(/^倍/, ""));
      if (c.chain === "mcd" && /ナゲット|チキン(?!.*(バーガー|マフィン|フィレオ|マック$))|ももチキン/.test(n) && !/バーガー|マフィン|マックチキン|フィレオ/.test(n)) keys.push("meatside");
      if (c.chain === "mcd" && /ポテト/.test(n)) keys.push("potato");
      if (c.chain === "mos" && /ポテト|オニポテ|オニオンフライ/.test(n)) keys.push("potato");   // モス：ポテト類は1つまで
      if (c.chain === "mos" && /モスチキン|ナゲット/.test(n)) keys.push("meatside");
    }
    return keys;
  }

  function expand(st, slot, cands, next, limit) {
    const usedKeys = new Set(st.items.flatMap(kindKeys));
    const last = st.slotLast ? st.slotLast[slot.sid] : undefined;   // 同じスロットで直前に選んだ候補の番号
    const main = st.items.find(i => i.role === "メイン");
    const hasRiceMain = st.items.some(i => i.role === "メイン" && i.rice !== false);
    for (let ci = (last === undefined ? 0 : last + 1); ci < cands.length; ci++) {
      const c = cands[ci];
      if (st.price + c.price > limit) continue;
      if (st.items.includes(c)) continue;
      // 主食を2つ選ぶときは同じ系統どうし（おにぎり＋パンは不可）。中華まんは1つまで
      if (slot.sameGroup && last !== undefined && (stapleGroup(cands[last]) !== stapleGroup(c) || stapleGroup(c) === "bun")) continue;
      if (c.setCat && (!main || main.cat !== c.setCat)) continue;
      if (kindKeys(c).some(k => usedKeys.has(k))) continue;
      if (st.items.length && !dupOk(st.items, c)) continue;
      if (c.genre !== undefined && !genresOk(st.items.map(x => x.genre).concat([c.genre]))) continue;
      if (slot.needNoRice && hasRiceMain) continue;
      if (c.isMiso && st.items.some(i => i.miso || i.isMiso)) continue;      // みそ汁付きのメイン・セットに汁物は重ねない（吉野家・松屋）                 // 松屋：みそ汁付きのメインにみそ汁は足さない
      if (c.role === "サイド" && st.items.some(i => i.sideId === c.id)) continue;   // モス：セットのサイドと同じものは足さない
      const slotLast = Object.assign({}, st.slotLast); slotLast[slot.sid] = ci;
      next.push({ items: st.items.concat([c]), price: st.price + c.price, n: st.n + 1, slotLast });
    }
  }

  function totals(items) {
    // 食物繊維はセブンのみ。表示のない一部商品は0gとして数える
    return { price: sum(items, "price"), kcal: sum(items, "kcal"), p: sum(items, "p"), f: sum(items, "f"), c: sum(items, "c"), salt: sum(items, "salt"),
      fiber: items.some(i => typeof i.fiber === "number") ? sum(items, "fiber") : null };
  }

  function prune(states, target, goal, width) {
    // 途中段階：目標を大きく超えたものを強く減点、足りない分は軽く
    const scored = states.map(st => {
      const t = totals(st.items);
      const over = Math.max(0, t.kcal - target.kcal * 1.15) / target.kcal;
      const under = Math.max(0, target.kcal - t.kcal) / target.kcal;
      const pUnder = Math.max(0, target.P - t.p) / target.P;
      return { st, s: score(t, target, goal) * 0.5 + 2 * over + 0.3 * under + 0.3 * pUnder };
    });
    scored.sort((a, b) => a.s - b.s);
    // 同じ商品集合は1つに
    const seen = new Set(), out = [];
    for (const x of scored) {
      const k = x.st.items.map(i => i.id).sort().join(",");
      if (seen.has(k)) continue;
      seen.add(k); out.push(x.st);
      if (out.length >= width) break;
    }
    return out;
  }

  // ---------- 組み合わせの評価（suggest と同じ式。小さいほど良い） ----------
  function evaluate(items, target, goal, budget) {
    const t = totals(items);
    return rankScore(t, target, goal) + 0.015 * items.length + 0.6 * Math.max(0, t.price - budget) / budget;
  }

  // ---------- 1品だけ差し替えの候補 ----------
  // items の k 番目と入れ替えられる商品を、評価の良い順に返す（今の商品を先頭に含む）
  function swapCandidates(chain, items, k, opts) {
    const { meal, budget, profile, ratio, limit = budget * 1.1, caloricDrinks = false, max = 8 } = opts;
    const target = { ...mealTarget(profile, meal, ratio), pfcWeight: chain.pfcEstimated ? 0.5 : 1 };
    const cur = items[k], others = items.filter((_, j) => j !== k);
    const okDrink = d => caloricDrinks || d.kcal <= 15;
    let pool;
    if (cur.role === "__set") pool = expandMcdSets(chain, meal, { okDrink, allowDessert: false, flexible: false });
    else if (cur.role === "__mosset") pool = (chain.setItems || []).filter(s => okDrink({ kcal: s.drinkKcal }));
    else if (cur.role === "__sukiset") pool = (chain.setsByCat && chain.setsByCat[cur.setCat] || []).map(s => ({ id: `sukiset-${cur.setCat}-${s.name}`, role: "__sukiset", chain: "sukiya", setCat: cur.setCat,
      name: s.name, displayName: s.name, price: s.add, kcal: s.kcal, p: s.p, f: s.f, c: s.c, salt: s.salt }));
    else pool = chain.items.filter(i => i.role === cur.role && availableAt(i, chain.key, meal) && (i.role !== "飲み物" || okDrink(i))
      && (chain.key !== "sukiya" || i.cat === cur.cat));
    const usedIds = new Set(others.map(i => i.id));
    const othersPrice = sum(others, "price");
    const conbini = chain.key === "seven" || chain.key === "lawson";
    const otherKinds = new Set(others.flatMap(kindKeys));            // ポテト2つ・同じ商品2つなどを防ぐ
    const list = pool.filter(c => c.id === cur.id || (!usedIds.has(c.id) && othersPrice + c.price <= limit
      && ((!conbini && c.genre === undefined) || genresOk([...others, c].map(i => i.genre)))
      && !(c.isMiso && others.some(i => i.miso || i.isMiso)) && !(c.miso && others.some(i => i.isMiso))
      && !(c.role === "サイド" && others.some(i => i.sideId === c.id)) && !(c.sideId && others.some(i => i.id === c.sideId))
      && !kindKeys(c).some(k => otherKinds.has(k))
      && !(c.setCat && !others.some(i => i.role === "メイン" && i.cat === c.setCat))                      // セット・トッピングは合うメインのときだけ
      && !(c.role === "メイン" && others.some(i => i.setCat && i.setCat !== c.cat))));
    const rows = dedupe(list.filter(c => c.id === cur.id || naturalOk(items.map((x, j) => j === k ? c : x), chain.key)), c => c.id).map(c => {
      const next = items.map((x, j) => j === k ? c : x);
      return { item: c, items: next, ...totals(next), score: evaluate(next, target, profile.goal, budget) };
    });
    // マックのセットは「セット名＋バーガー」ごとに一番良い1つだけ（飲み物違いを並べない）
    const keyOf = c => c.role === "__set" ? c.name + "|" + (c.parts || [])[0] : c.role === "__mosset" ? c.name + "|" + c.sideId : c.id;
    const now = rows.find(r => r.item.id === cur.id);
    const seenK = new Set([keyOf(cur)]);
    const rest = rows.filter(r => r.item.id !== cur.id).sort((a, b) => a.score - b.score)
      .filter(r => { const kk = keyOf(r.item); if (seenK.has(kk)) return false; seenK.add(kk); return true; }).slice(0, max);
    return { target, current: now || { item: cur, items, ...totals(items), score: evaluate(items, target, profile.goal, budget) }, candidates: rest };
  }

  const API = { dailyTarget, mealTarget, prepare, suggest, MEALS, DEFAULT_RATIO, availableAt, evaluate, totals, swapCandidates, cropSVG, balanceScore };
  if (typeof module !== "undefined") module.exports = API; else root.MealEngine = API;
})(typeof window !== "undefined" ? window : globalThis);
