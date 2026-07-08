# creativeweb

creativeweb.jp の静的サイト。旧 C#/ASP.NET Core サイトの全コンテンツ
(ブログ249記事・漫画・解説ページ群)を旧URLのまま静的化し、
新シリーズ「マンガ WordPressの危険性編」を追加したもの。

## 構成

```
build.py            生成スクリプト(Python 標準ライブラリのみ)
templates/          HTML テンプレート
content/config/     ページ台帳 JSON(textpage/blogindex/categorydata/manga)
content/html/       変換済み本文 HTML(旧 App_Data 由来)
content/cms-risk/   新シリーズのシナリオ(page1〜5.txt)と CHARACTERS.md
content/docsrc/     旧 Markdown 原稿(参照用)
public/             生成結果+アセット = デプロイ対象
```

## ビルド

```bash
python3 build.py
```

全474ページを `public/` に再生成し、内部リンクを検査する
(報告される51種のリンク切れは旧CMS時代からの残骸で対応不要)。

## プレビュー

```bash
python3 -m http.server 5091 --directory public
```

## デプロイ(Cloudflare Pages)

```bash
cf-publish public --project creativeweb
```

認証は `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` 環境変数、
または `~/.config/cloudflare/pages.env`。

## 漫画シナリオの書き方

`content/cms-risk/pageN.txt` に 1 行 1 吹き出しで書く:

```
話者番号: セリフ(// で吹き出し内改行)
narr: ナレーション行
# コメント行
```

話者番号は `takumi01`〜`takumi04` / `aoi01`〜`aoi04`
(01=通常 02=笑顔 03=驚き・不安 04=怒り・涙目)。
画像は `public/img/manga/cms-risk/` の同名 PNG が使われる
(現在はプレースホルダー。Gemini 生成手順は content/cms-risk/CHARACTERS.md)。
