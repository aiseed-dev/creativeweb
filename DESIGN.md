# creativeweb 静的化 DESIGN.md

## 目的

creativeweb.jp(旧 C#/ASP.NET Core サイト)をピュアな HTML/CSS/JS の完全静的サイトに
移行し、Cloudflare Pages で公開できる形にする。

方針(確認済み):

- 旧コンテンツは **URL を維持してそのまま全部残す**(SEO 維持)。ページ内容の書き換え・注意バナーの追加はしない
- 漫画コンテンツ(6シリーズ25話)も残す
- 新規コンテンツ「WordPress 等 CMS の危険性」は**漫画の新シリーズ**として追加する
  (既存「マンガでなれる？WEBデザイナー講座」と同じ会話形式)。論点は 4 つ全部:
  1. セキュリティリスク(プラグイン脆弱性・放置サイトの改ざん・マルウェア配布)
  2. 保守負担と費用(常時アップデート、PHP/DB サーバー維持、担当者不在での放置)
  3. 解決策としての静的サイト(動的要素がなければ HTML/CSS/JS で十分、Cloudflare 等で無料・堅牢)
  4. 実体験の教訓(このサイト自身の WordPress → Umbraco → ASP.NET Core → 静的、という歴史)

## 旧サイトの構造(調査結果)

- コンテンツは `App_Data/html/` に **変換済み HTML 断片**として保存済み。
  Razor はレイアウトをかぶせているだけで、動的処理は実質ゼロ
- ページ台帳は `App_Data/config/` の JSON 4 つ
  (textpage.json / blogindex.json / categorydata.json / manga.json)
- ブログ 249 記事、漫画 25 話、テキストページ約 20 セクション
- アセット約 230MB・3,900 ファイル。25MB 超のファイルなし
  → Cloudflare Pages の制限(2万ファイル、25MB/ファイル)内
- 問い合わせフォームはメール送信コードがコメントアウト済みで、現状でも送信されない
- レイアウトは 2 系統: `_BlogMaster`(サイドバー付き、ブログ/記事用)と
  `_DefaultPage`(テキストページ用)。Bootstrap 3 + ローカル CSS

## URL 設計(旧 URL を完全踏襲)

| URL | 内容 | 生成方法 |
|---|---|---|
| `/` | ホーム | textpage home/index |
| `/{part}/{name}/` | テキストページ群(about, code, umb, fc, personal-site, server, hosting, tips, learning, design, intranet, sql-server, aspnet-oss, collaboration, privacypolicy 等) | textpage.json × html |
| `/archive/{id}/` | ブログ個別記事 ×249(SEO 上最重要) | blogindex.json × html |
| `/blog/` | ブログ一覧 1 ページ目(5件/頁) | 生成 |
| `/blog/page/{n}/` | 2 ページ目以降(旧 `?p=n`。クエリー文字列は静的化不能のため path 化) | 生成 |
| `/blog/categories/` `/blog/categories/{cat}/` | カテゴリー一覧・別一覧(ページ送りも path 化) | 生成 |
| `/blog/tags/{tag}/` | タグ別一覧 | 生成 |
| `/blog/rss.xml` | Atom フィード(旧 `/blog/rss` は `_redirects` で 301) | 生成 |
| `/manga/` `/manga/{part}/{page}/` | 漫画一覧・各話 | manga.json × html |
| `/contacts/` | 連絡先ページ。フォームは廃止し連絡先リンクのみ(元々送信機能は死んでいた) | 新規テンプレ |
| `/manga/cms-risk/{page}/` | **新規漫画シリーズ**(下記) | 新規執筆 |
| `/sitemap.xml` `/robots.txt` `404.html` | サイト運用ファイル | 生成/コピー |
| Google/Bing 認証ファイル | そのままコピー | コピー |

- 廃止する動的機能: ブログ全文検索(`/blog/search`)、`/utils/requestinfo`。
  検索はタイトルのみの クライアントサイド JS 検索(生成した titles.json を引く)で代替
- リダイレクト: textpage.json の RedirectUrl 持ちページ(例: home/index1 → `/`)は
  Cloudflare Pages の `_redirects` に 301 として書き出す

## 新規漫画シリーズ `/manga/cms-risk/`(名称案:「WordPress の危険性編」)

既存の漫画フォーマットを踏襲する:
**トップ画像 1 枚+キャラクターアイコン付き会話(吹き出し HTML)**という構成。

- **既存キャラクター(mika/yoko)は新作には使わない**(著作権上の制約。
  アーカイブとしての既存話の掲載は従来どおり)
- 新シリーズ用キャラクターは **Gemini で新規生成**(開発時のみ使用、生成画像は
  git に凍結 = AI をランタイムに入れない方針と整合)
  - 登場人物 2 名: 相談者(WordPress で店のサイトを作って放置している店主)と
    解説役(Web エンジニアの先生)。表情差分 各 4 種(通常/笑顔/驚き・不安/怒り・涙目)
  - 生成プロンプトと命名規則は `content/cms-risk/CHARACTERS.md` に用意
    (生成作業はユーザー、配置先: `public/img/manga/cms-risk/`)
  - 画像が揃うまではプレースホルダーで実装を進める
- 各話のトップ画像は **SVG のタイトルカード**を新規作成
  (ベクター・システムフォント・自己ホストで方針に合致)
- 会話シナリオは `content/cms-risk/page{1..5}.txt` に「話者番号: セリフ」形式で置き、
  build.py が旧漫画と同じ吹き出し HTML に変換する(`//` で改行、`narr:` でナレーション)

全 5 話構成(各話が論点に対応):

| URL | 話 |
|---|---|
| `/manga/cms-risk/page1/` | 第1話 放置された WordPress サイトに何が起きるか(総論) |
| `/manga/cms-risk/page2/` | 第2話 プラグイン脆弱性と改ざんの実態(セキュリティ) |
| `/manga/cms-risk/page3/` | 第3話 終わらないアップデートと維持費(保守負担・費用) |
| `/manga/cms-risk/page4/` | 第4話 静的サイトという解決策(HTML/CSS/JS で十分) |
| `/manga/cms-risk/page5/` | 第5話 このサイトの 20 年 — WordPress から静的への道(実体験) |

manga.json 相当の台帳に新シリーズとして追加し、漫画一覧・各話のシリーズ切替ボタンに
自動で載る。ナビバーの漫画メニューとホーム先頭にも導線を置く。

## 生成方式

- `build.py`(Python 標準ライブラリのみ、外部依存なし)による一括生成。
  テンプレートは `str.format` ベースの HTML ファイル。ランタイムに AI・フレームワークなし
- 旧 Razor レイアウト 2 系統を静的テンプレートとして忠実に再現。ただし以下は除去:
  - Disqus コメント、Google+、AdSense、SNS シェアスクリプト
  - Google Fonts(→ システムフォントスタック)、CDN jQuery(→ ローカル配置)
  - 外部 CDN 参照は全廃、アセットは全て自己ホスト
- ディレクトリー構成:

```
creativeweb/
  DESIGN.md
  build.py            # 生成スクリプト(開発時のみ使用)
  templates/          # HTML テンプレート
  content/            # 旧 App_Data の html + config JSON(コピー、数 MB)
  content/static-web/ # 新規セクションの原稿(Markdown ではなく HTML 断片で統一)
  public/             # 生成結果 = デプロイ対象。img 等アセットは一度だけコピーして凍結
```

- 画像等アセット(230MB)は `public/` に一度コピーしたら以後 build.py は触らない
  (HTML のみ再生成)。リポジトリー内の二重持ちはしない
- `.zed/tasks.json` に「build」「preview(python -m http.server)」タスクを追加

## 検証

1. 旧サイトを `dotnet run` で起動できれば全 URL をクロールして新旧比較(起動不能なら
   config JSON から生成した URL 一覧を新サイトに対して 200 チェック)
2. リンク切れチェッカー(内部リンク全走査)を build.py に内蔵
3. ローカル http.server でブラウザー確認(ホーム・ブログ・記事・漫画・新セクション)

## デプロイ

- cf-publish で Cloudflare Pages へ(実際のデプロイ・DNS 切替はユーザー作業)
- `_redirects` / `_headers` は public/ 直下に生成

## やらないこと

- 旧記事の内容修正・リライト・注意バナー(そのまま凍結)
- 全文検索、問い合わせフォーム送信、アクセス解析等の動的機能
- 将来の CMS 追加に備えた抽象層(仕様変更時は build.py を書き直す)
