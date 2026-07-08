#!/usr/bin/env python3
"""creativeweb.jp 静的サイト生成スクリプト

content/(台帳 JSON + 変換済み HTML)と templates/ から public/ に全ページを生成する。
アセット(css/js/img/fonts 等)は public/ に凍結済みで、このスクリプトは触らない。
使い方: python3 build.py
"""
import html
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
TPL = ROOT / "templates"
PUB = ROOT / "public"
SITE = "https://creativeweb.jp"
PAGE_SIZE = 5

# ---------------------------------------------------------------- 基盤

def tpl(name):
    return (TPL / name).read_text(encoding="utf-8")


def render(template, **kw):
    for k, v in kw.items():
        template = template.replace("{{" + k + "}}", str(v))
    return template


def load_json(name):
    return json.loads((CONTENT / "config" / name).read_text(encoding="utf-8-sig"))


def content_html(*parts):
    p = CONTENT.joinpath("html", *parts)
    return p.read_text(encoding="utf-8-sig") if p.exists() else None


GENERATED = []  # 生成した URL パス(sitemap・リンク検証用)


def write_page(urlpath, text):
    """urlpath は '/'、'/blog/'、'/archive/9/' 形式。index.html を書く。
    ディスク上のディレクトリー名は非エンコード(生の日本語)で統一する"""
    urlpath = urllib.parse.unquote(urlpath)
    out = PUB / urlpath.strip("/") / "index.html" if urlpath != "/" else PUB / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    GENERATED.append(urlpath)


CSS_DEFAULT = """    <link href="/css/bootstrap-custom-1.0.2.min.css" rel="stylesheet">
    <link href="/css/WebStyle-1.0.0.min.css" rel="stylesheet">
    <link href="/fonts/font-awesome-4.3.0/css/font-awesome.min.css" rel="stylesheet">
    <link href="/css/myfont.css" rel="stylesheet">
    <link href="/css/hilite.min.css" rel="stylesheet">"""

CSS_BLOG = """    <link href="/css/bootstrap-custom-1.0.2.min.css" rel="stylesheet">
    <link href="/lib/blog/1.0/css/style2.css" rel="stylesheet">
    <link href="/fonts/font-awesome-4.3.0/css/font-awesome.min.css" rel="stylesheet">
    <link href="/css/myfont.css" rel="stylesheet">
    <link href="/css/hilite.min.css" rel="stylesheet">"""

CSS_MANGA = """    <link href="/css/comictheme.min.css" rel="stylesheet">
    <link href="/css/comicstyle-1.0.0.min.css" rel="stylesheet">
    <link href="/fonts/font-awesome-4.3.0/css/font-awesome.min.css" rel="stylesheet">
    <link href="/css/myfont.css" rel="stylesheet">"""

NAV_KEYS = ["A_MANGA", "A_LEARNING", "A_CODE", "A_UMB", "A_FC", "A_SERVER", "A_BLOG"]
MENU_TO_NAV = {
    "manga": "A_MANGA", "learning": "A_LEARNING",
    "code": "A_CODE", "aspnet-oss": "A_CODE",
    "umb": "A_UMB", "fc": "A_FC",
    "server": "A_SERVER", "personal-site": "A_SERVER", "hosting": "A_SERVER",
    "blog": "A_BLOG",
}


def navbar(menu):
    kw = {k: "" for k in NAV_KEYS}
    active = MENU_TO_NAV.get(menu)
    if active:
        kw[active] = "active "
    return render(tpl("navbar.html"), **kw)


def page(title, body, menu=None, css=CSS_DEFAULT, script="", description=""):
    return render(
        tpl("base.html"),
        TITLE=html.escape(title),
        DESCRIPTION=html.escape(description),
        CSS=css,
        NAV=navbar(menu),
        BODY=body,
        SCRIPT=script,
    )


def strip_tags(s, limit=120):
    text = re.sub(r"<[^>]+>", " ", s)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def minishare(url, title, twitter_id):
    t = html.escape(title)
    return f"""<div class="minishare">
    <a href="https://twitter.com/intent/tweet?url={SITE}/{url}&amp;via={twitter_id}&amp;text={t}" class="btn btn-circle btn-twitter" title="twitter" target="_blank"><i class="fa fa-twitter"></i></a>
    <a href="https://www.facebook.com/creativewebjp" class="btn btn-circle btn-facebook" title="facebook" target="_blank"><i class="fa fa-facebook"></i></a>
    <a href="https://getpocket.com/edit?url={SITE}/{url}&amp;title={t}" class="btn btn-circle btn-pocket" title="pocket" target="_blank"><i class="icon-pocket"></i></a>
    <a href="https://b.hatena.ne.jp/entry/{SITE}/{url}" class="btn btn-circle btn-hatebu" title="はてなブックマーク" target="_blank"><i class="icon-hatebu"></i></a>
</div>"""


def share(url, title, twitter_id):
    t = html.escape(title)
    return f"""<div class="share">
    <a href="https://twitter.com/intent/tweet?url={SITE}/{url}&amp;via={twitter_id}&amp;text={t}" class="btn btn-twitter" target="_blank"><i class="fa faright fa-twitter"></i>Twitter</a>
    <a href="https://www.facebook.com/creativewebjp" class="btn btn-facebook" target="_blank"><i class="fa faright fa-facebook"></i>Facebook</a>
    <a href="https://getpocket.com/edit?url={SITE}/{url}&amp;title={t}" class="btn btn-pocket" target="_blank"><i class="faright icon-pocket"></i>Pocket</a>
    <a href="https://b.hatena.ne.jp/entry/{SITE}/{url}" class="btn btn-hatebu" target="_blank"><i class="faright icon-hatebu"></i>はてなブックマーク</a>
</div>"""


def date_jp(iso):
    y, m, d = iso[:10].split("-")
    return f"{y}年{int(m)}月{int(d)}日"


# ---------------------------------------------------------------- 前回生成分の掃除

def clean():
    dirs = [
        "about", "aspnet-oss", "archive", "blog", "code", "collaboration",
        "contacts", "design", "fc", "hosting", "intranet", "learning", "manga",
        "personal-site", "privacypolicy", "server", "sql-server", "tips", "umb",
    ]
    for d in dirs:
        shutil.rmtree(PUB / d, ignore_errors=True)
    for f in ["index.html", "404.html", "sitemap.xml", "robots.txt", "_redirects", "_headers"]:
        (PUB / f).unlink(missing_ok=True)


# ---------------------------------------------------------------- テキストページ

HOME_PROMO = """<div class="alert alert-danger" style="margin-top:10px">
    <strong>WordPress でサイトを作りっぱなしにしていませんか?</strong>
    放置された CMS サイトは改ざん・マルウェア配布の踏み台になります。
    新連載マンガ <a href="/manga/cms-risk/page1/" class="alert-link">「WordPressの危険性編」</a> で、
    リスクの実態と「静的サイト」という解決策を解説しています。
</div>"""


def textpage_url(part, name):
    if part == "home":
        return "/" if name == "index" else f"/{name}/"
    return f"/{part}/" if name == "index" else f"/{part}/{name}/"


def build_textpages(textparts):
    redirects = []
    sidebar = tpl("sidebar_default.html")
    for tp in textparts:
        part = tp["Part"]
        for pg in tp["TextPages"]:
            name = pg["Name"]
            url = textpage_url(part, name)
            if pg.get("RedirectUrl"):
                redirects.append((url.rstrip("/") or "/", pg["RedirectUrl"]))
                continue
            body_html = content_html(part, name + ".html")
            if body_html is None:
                print(f"!! 本文なし: {part}/{name}")
                continue
            if part == "home" and name == "index":
                body_html = HOME_PROMO + body_html
            share_url = "" if url == "/" else url.strip("/") + ("" if "/" in url.strip("/") else "")
            body = render(
                tpl("textpage.html"),
                PAGE_TITLE=html.escape(pg["Title"]),
                MINISHARE=minishare(share_url, pg["Title"], "creativewebjp"),
                CONTENT=body_html,
                SHARE=share(share_url, pg["Title"], "creativewebjp"),
                SIDEBAR=sidebar,
            )
            write_page(url, page(
                pg["Title"] + " - クリエイティブWeb", body, menu=part,
                description=strip_tags(body_html)))
    # textpage.json 外の独立ページ(旧サイトでは View 直書き)
    for part, title in [("about", "このサイトについて"), ("privacypolicy", "プライバシーポリシー")]:
        body_html = content_html(part, "index.html")
        body = render(
            tpl("textpage.html"),
            PAGE_TITLE=title,
            MINISHARE=minishare(part, title, "creativewebjp"),
            CONTENT=body_html,
            SHARE=share(part, title, "creativewebjp"),
            SIDEBAR=sidebar,
        )
        write_page(f"/{part}/", page(f"{title} - クリエイティブWeb", body, description=strip_tags(body_html)))
    return redirects


# ---------------------------------------------------------------- ブログ

def blog_sidebar_parts(blogs, categories):
    cats = "\n".join(
        f'                                <li><a href="/blog/categories/{urllib.parse.quote(c)}/" title="Category: {html.escape(c)}">{html.escape(c)}</a></li>'
        for c in categories)
    recent = "\n".join(
        f"""                                <li>
                                    <div class="time"><time datetime="{b['PublishDate']}">{date_jp(b['PublishDate'])}</time></div>
                                    <a href="/archive/{b['Name']}/">{html.escape(b['Title'])}</a>
                                </li>"""
        for b in blogs[:5])
    return cats, recent


def blog_shell(main, cats, recent):
    return render(tpl("blog_shell.html"), MAIN=main, CATEGORY_LIST=cats, RECENT_POSTS=recent)


def article_html(b, body):
    footer = ""
    if b.get("Categories"):
        links = " | ".join(
            f"<a href='/blog/categories/{urllib.parse.quote(c)}/'>{html.escape(c)}</a>"
            for c in b["Categories"])
        footer = f"<span>Categories:</span> {links}<br />"
    return f"""<article>
    <a class="title" href="/archive/{b['Name']}/"><h1 class="titulo-articulo">{html.escape(b['Title'])}</h1></a>
    <small class="fecha">{date_jp(b['PublishDate'])}</small>
    <div class="texto">{body}</div>
</article>
<div class="postfooter box-inner">{footer}</div>"""


def pager_html(page_no, page_max, base):
    """base は '/blog/' や '/blog/categories/xxx/'。2ページ目以降は base + 'page/N/'"""
    def url(n):
        return base if n == 1 else f"{base}page/{n}/"
    parts = ['<div class="pagination" role="pagination">']
    if page_no > 1:
        parts.append(f'    <a class="newer-posts" href="{url(page_no - 1)}"><i class="fa fa-chevron-circle-left"></i> 前ページ</a>')
    parts.append(f'    <span class="page-number">Page {page_no} of {page_max} </span>')
    if page_no < page_max:
        parts.append(f'    <a class="older-posts" href="{url(page_no + 1)}">次ページ <i class="fa fa-chevron-circle-right"></i></a>')
    parts.append("</div>")
    return "\n".join(parts)


def build_blog_list(blogs, cats, recent, base_url, header_html, title, extra_first_page=""):
    page_max = (len(blogs) + PAGE_SIZE - 1) // PAGE_SIZE
    for n in range(1, page_max + 1):
        chunk = blogs[(n - 1) * PAGE_SIZE: n * PAGE_SIZE]
        arts = "\n".join(article_html(b, content_html("blog", f"{b['Name']}.html") or "") for b in chunk)
        main = header_html + (extra_first_page if n == 1 else "") + arts + pager_html(n, page_max, base_url)
        url = base_url if n == 1 else f"{base_url}page/{n}/"
        write_page(url, page(title, blog_shell(main, cats, recent), menu="blog", css=CSS_BLOG))


def build_blog(blogs, categories):
    cats, recent = blog_sidebar_parts(blogs, categories)

    # 一覧 (+2ページ目以降)
    build_blog_list(
        blogs, cats, recent, "/blog/",
        "<h4>Webアプリを創る</h4>\n",
        "Webアプリを創る - 😊クリエイティブWeb",
        extra_first_page=minishare("blog/", "Webアプリを創る", "creativewebjp"),
    )

    # カテゴリー別一覧
    for c in categories:
        cblogs = [b for b in blogs if c in (b.get("Categories") or [])]
        if not cblogs:
            continue
        base = f"/blog/categories/{urllib.parse.quote(c)}/"
        build_blog_list(
            cblogs, cats, recent, base,
            f'<h4><a href="/blog/">Webアプリを創る 😊クリエイティブWeb</a></h4>\n<h1>カテゴリー: {html.escape(c)}</h1>\n',
            f"カテゴリー: {c} - 😊クリエイティブWeb",
        )

    # カテゴリー目次
    toc = ['<div class="mainContent box"><div id="archive"><h1>カテゴリー</h1><ul class="no-bullets">']
    for i, c in enumerate(categories):
        cnt = sum(1 for b in blogs if c in (b.get("Categories") or []))
        toc.append(f'<li><a href="#tag-{i}">{html.escape(c)}</a> - ({cnt})</li>')
    toc.append("</ul>")
    for i, c in enumerate(categories):
        q = urllib.parse.quote(c)
        toc.append(f"""<h2><a href="/blog/categories/{q}/rss.xml" class="fa fa-rss"><span>RSS</span></a>
<a id="tag-{i}" href="/blog/categories/{q}/">{html.escape(c)}</a></h2>
<table><thead><tr><th class='date'>日付</th><th class='title'>タイトル</th></tr></thead>""")
        for b in blogs:
            if c in (b.get("Categories") or []):
                toc.append(f"<tr><td class='date'><span>{b['PublishDate'][:10]}</span></td>"
                           f"<td class='title'><a href=\"/archive/{b['Name']}/\">{html.escape(b['Title'])}</a></td></tr>")
        toc.append("</table>")
    toc.append("</div></div>")
    main = '<h4><a href="/blog/">Webアプリを創る 😊クリエイティブWeb</a></h4>\n' + "\n".join(toc)
    write_page("/blog/categories/", page(
        "ブログ一覧 - 😊クリエイティブWeb", blog_shell(main, cats, recent), menu="blog", css=CSS_BLOG))

    # 個別記事
    for b in blogs:
        body = content_html("blog", f"{b['Name']}.html") or ""
        footer = ""
        if b.get("Categories"):
            links = " | ".join(
                f"<a href='/blog/categories/{urllib.parse.quote(c)}/'>{html.escape(c)}</a>"
                for c in b["Categories"])
            footer = f"<span>Categories:</span> {links}<br />"
        main = f"""<h4><a href="/blog/">Webアプリを創る 😊クリエイティブWeb</a></h4>
<div class="mainContent">
<div class="post xfolkentry">
    <h1><span class="postheader taggedlink">{html.escape(b['Title'])}</span></h1>
    <div class="descr">{date_jp(b['PublishDate'])}</div>
    {minishare(f"archive/{b['Name']}", b['Title'], "creativewebjp")}
    <div class="postcontent">{body}</div>
    <div class="postfooter box-inner">{footer}</div>
</div>
</div>"""
        write_page(f"/archive/{b['Name']}/", page(
            b["Title"] + " - 😊クリエイティブWeb", blog_shell(main, cats, recent),
            menu="blog", css=CSS_BLOG, description=strip_tags(body)))

    # 検索(タイトルのみ、クライアントサイド)
    main = '<h4><a href="/blog/">Webアプリを創る 😊クリエイティブWeb</a></h4>\n' + tpl("search.html")
    write_page("/blog/search/", page(
        "ブログ内検索 - 😊クリエイティブWeb", blog_shell(main, cats, recent), menu="blog", css=CSS_BLOG))
    titles = [{"n": b["Name"], "t": b["Title"], "d": b["PublishDate"][:10]} for b in blogs]
    (PUB / "blog" / "titles.json").write_text(
        json.dumps(titles, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


# ---------------------------------------------------------------- RSS (Atom)

def atom(blogs, feed_url, category=None):
    def esc(s):
        return html.escape(s, quote=False)
    updated = max(b["PublishDate"] for b in blogs) + "+09:00" if blogs else "2020-01-01T00:00:00+09:00"
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom">',
           f"<id>{SITE}/</id>",
           f"<title>クリエイティブWeb{' - ' + esc(category) if category else ''}</title>",
           f"<updated>{updated}</updated>",
           f'<link rel="self" href="{feed_url}" />',
           f'<link rel="alternate" type="text/html" href="{SITE}/blog/" />',
           "<author><name>Admin</name></author>"]
    for b in blogs[:20]:
        body = content_html("blog", f"{b['Name']}.html") or ""
        pub = b["PublishDate"] + "+09:00"
        upd = (b.get("UpdateDate") or b["PublishDate"]) + "+09:00"
        out.append(f"""<entry>
<title>{esc(b['Title'])}</title>
<id>{SITE}/archive/{b['Name']}</id>
<published>{pub}</published>
<updated>{upd}</updated>
<link rel="alternate" type="text/html" href="{SITE}/archive/{b['Name']}/" />
<content type="html">{html.escape(body)}</content>
</entry>""")
    out.append("</feed>")
    return "\n".join(out)


def build_rss(blogs, categories):
    (PUB / "blog").mkdir(parents=True, exist_ok=True)
    (PUB / "blog" / "rss.xml").write_text(atom(blogs, f"{SITE}/blog/rss.xml"), encoding="utf-8")
    for c in categories:
        cblogs = [b for b in blogs if c in (b.get("Categories") or [])]
        if not cblogs:
            continue
        q = urllib.parse.quote(c)
        d = PUB / "blog" / "categories" / c
        d.mkdir(parents=True, exist_ok=True)
        (d / "rss.xml").write_text(
            atom(cblogs, f"{SITE}/blog/categories/{q}/rss.xml", category=c), encoding="utf-8")


# ---------------------------------------------------------------- 漫画

BUBBLE = """<div class="media">
<div class="media-left"><img class="media-object img-circle" src="/img/manga/cms-risk/{icon}.png" alt="{name}" /></div>
<div class="media-body">
<div class="popover right show" style="position: relative;">
<div class="arrow"></div>
<div class="popover-content">
<p>{text}</p>
</div>
</div>
</div>
</div>"""

SPEAKERS = {"takumi": "タクミ", "aoi": "アオイ先生"}


def scenario_to_html(txt, title, image):
    """content/cms-risk/ep*.txt (speakerNN: セリフ) を旧漫画と同じ panel-body HTML に変換"""
    out = [f'<div class="panel-body"><img class="img-thumbnail" src="/img/manga/cms-risk/{image}" alt="{html.escape(title)}" />',
           "<p>&nbsp;</p>", '<div class="col-md-10 col-md-offset-1">']
    for line in txt.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        speaker, _, text = line.partition(":")
        speaker = speaker.strip()
        text = text.strip().replace("//", "<br />")
        if speaker == "narr":
            out.append(f'<p class="lead">{text}</p>')
            continue
        name = SPEAKERS[re.sub(r"\d+$", "", speaker)]
        out.append(BUBBLE.format(icon=speaker, name=name, text=text))
    out.append("</div>")
    out.append("</div>")
    return "\n".join(out)


def manga_pagenation(part, pages, current):
    pos = next(i for i, p in enumerate(pages) if p["Name"] == current)
    items = []
    items.append('<li class="disabled"><a href="#">«</a></li>' if pos == 0
                 else f'<li><a href="/manga/{part}/{pages[0]["Name"]}/">«</a></li>')
    for i, p in enumerate(pages):
        items.append(f'<li class="active"><a href="#">{i + 1}</a></li>' if i == pos
                     else f'<li><a href="/manga/{part}/{p["Name"]}/">{i + 1}</a></li>')
    items.append('<li class="disabled"><a href="#">»</a></li>' if pos == len(pages) - 1
                 else f'<li><a href="/manga/{part}/{pages[-1]["Name"]}/">»</a></li>')
    return '<ul class="pagination pagination-lg">' + "".join(items) + "</ul>"


PAGETOP_SCRIPT = """    <script>
        $(function () {
            var topBtn = $('#pagetopBtn');
            topBtn.hide();
            $(window).scroll(function () {
                if ($(this).scrollTop() > 100) { topBtn.fadeIn(); } else { topBtn.fadeOut(); }
            });
            topBtn.click(function () {
                $('body,html').animate({ scrollTop: 0 }, 500);
                return false;
            });
        });
    </script>"""


def build_manga(manga):
    sidebar = tpl("sidebar_default.html")

    # 一覧
    panels = []
    for part in manga:
        pages_list = "\n".join(
            f'                                    <p><a href="/manga/{part["Name"]}/{p["Name"]}/">{html.escape(p["Title"])}'
            + (' <span class="badge badge-info">New!</span>' if p.get("New") else "") + "</a></p>"
            for p in part["MangaPages"])
        img = part["MangaPages"][0]["ImageUrl"]
        panels.append(f"""            <div class="panel panel-info">
                <div class="panel-heading"><h3 class="panel-title">{html.escape(part['Title'])}</h3></div>
                <div class="panel-body">
                    <div class="row">
                        <div class="col-sm-5">
                            <a href="/manga/{part['Name']}/{part['MangaPages'][0]['Name']}/"><img src="/img/manga/{img}" alt="{html.escape(part['Title'])}" /></a>
                            <div class="visible-xs spacer10"></div>
                        </div>
                        <div class="col-sm-7">
{pages_list}
                        </div>
                    </div>
                </div>
            </div>""")
    body = render(
        tpl("manga_index.html"),
        MINISHARE=minishare("manga/", "マンガでなれる？WEBデザイナー講座", "mangaWebDesign"),
        SERIES_PANELS="\n".join(panels),
        SHARE=share("manga/", "マンガでなれる？WEBデザイナー講座", "mangaWebDesign"),
        SIDEBAR=sidebar,
    )
    write_page("/manga/", page("マンガでなれる？WEBデザイナー講座", body, menu="manga",
                               description="現場で求められるWebデザイン制作方法とCMSのリスクを漫画で解説"))

    # 各話
    part_buttons_tpl = '<div class="btn-group" role="group">{}</div>'
    for part in manga:
        for p in part["MangaPages"]:
            if part["Name"] == "cms-risk":
                src = CONTENT / "cms-risk" / f"{p['Name']}.txt"
                content = scenario_to_html(src.read_text(encoding="utf-8"), p["Title"], p["ImageUrl"].split("/", 1)[1])
            else:
                content = content_html("manga", part["Name"], p["Name"] + ".html")
            if content is None:
                print(f"!! 漫画本文なし: {part['Name']}/{p['Name']}")
                continue
            buttons = "".join(
                f'<a href="/manga/{d["Name"]}/page1/" class="btn btn-info{" disabled" if d["Name"] == part["Name"] else ""}"> {html.escape(d["Menu"])}</a>'
                for d in manga)
            url_part = f"manga/{part['Name']}/{p['Name']}/"
            body = render(
                tpl("manga_page.html"),
                SERIES_HEADER="マンガでなれる？WEBデザイナー講座",
                MINISHARE=minishare(url_part, p["Title"], "mangaWebDesign"),
                PAGE_TITLE=html.escape(p["Title"]),
                NEW_BADGE=" <span class='badge'>New!</span>" if p.get("New") else "",
                CONTENT=content,
                PAGENATION=manga_pagenation(part["Name"], part["MangaPages"], p["Name"]),
                PART_BUTTONS=part_buttons_tpl.format(buttons),
                SHARE=share(url_part, p["Title"], "mangaWebDesign"),
                SIDEBAR=sidebar,
            )
            write_page(f"/manga/{part['Name']}/{p['Name']}/", page(
                p["Title"] + " - マンガでなれる？WEBデザイナー講座", body, menu="manga",
                css=CSS_MANGA, script=PAGETOP_SCRIPT, description=strip_tags(content)))


# ---------------------------------------------------------------- その他ページ・運用ファイル

def build_misc():
    write_page("/contacts/", page("お問い合わせ - クリエイティブWeb", tpl("contacts.html")))
    (PUB / "404.html").write_text(
        page("ページが見つかりません - クリエイティブWeb", tpl("404.html")), encoding="utf-8")


def build_ops(redirects):
    # sitemap.xml (rss や 404 は含めない)
    urls = "\n".join(
        f"<url><loc>{SITE}{urllib.parse.quote(u)}</loc></url>" for u in sorted(set(GENERATED)))
    (PUB / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>", encoding="utf-8")

    (PUB / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")

    lines = ["/blog/rss /blog/rss.xml 301",
             "/blog/categories/:cat/rss /blog/categories/:cat/rss.xml 301",
             # 旧サイトはURLが大文字小文字を区別しなかった。既知の大文字リンクを救済
             "/Manga /manga/ 301",
             "/Manga/* /manga/:splat 301",
             "/Blog /blog/ 301",
             "/Blog/* /blog/:splat 301",
             # 旧コンテンツ内の実在リンク救済(大文字違い・移動先が特定できるもの)
             "/img/i/umb/umbraco72/* /img/i/umb/Umbraco72/:splat 301",
             "/sql-server/user-instance/ /fc/user-instance/ 301"]
    for src, dst in redirects:
        lines.append(f"{src} {dst} 301")
    (PUB / "_redirects").write_text("\n".join(lines) + "\n", encoding="utf-8")

    (PUB / "_headers").write_text(
        "/img/*\n  Cache-Control: public, max-age=31536000\n"
        "/css/*\n  Cache-Control: public, max-age=604800\n"
        "/js/*\n  Cache-Control: public, max-age=604800\n"
        "/fonts/*\n  Cache-Control: public, max-age=31536000\n", encoding="utf-8")


# ---------------------------------------------------------------- 内部リンク検証

def check_links(redirects):
    redirect_srcs = {"/blog/rss"} | {src for src, _ in redirects}
    missing = {}
    for f in PUB.rglob("*.html"):
        for m in re.finditer(r'(?:href|src)="([^"]+)"', f.read_text(encoding="utf-8")):
            u = m.group(1)
            if u.startswith(SITE):
                u = u[len(SITE):]
            if not u.startswith("/") or u.startswith("//") or "'" in u:
                continue
            path = urllib.parse.unquote(u.split("#")[0].split("?")[0])
            if path.rstrip("/") in ("/Manga", "/Blog") or path.startswith(("/Manga/", "/Blog/")):
                continue  # _redirects で小文字に301
            if path.startswith("/img/i/umb/umbraco72/") or path.rstrip("/") == "/sql-server/user-instance":
                continue  # _redirects で救済
            if not path or path.rstrip("/") in redirect_srcs or path in redirect_srcs:
                continue
            p = PUB / path.lstrip("/")
            if p.is_file() or (p / "index.html").is_file() or (p.parent / (p.name + ".html")).is_file():
                continue
            missing.setdefault(path, []).append(str(f.relative_to(PUB)))
    return missing


# ---------------------------------------------------------------- main

def main():
    clean()
    textparts = load_json("textpage.json")
    blogs = [b for b in load_json("blogindex.json") if not b.get("RedirectUrl")]
    blogs.sort(key=lambda b: b["PublishDate"], reverse=True)
    categories = load_json("categorydata.json")
    manga = load_json("manga.json")

    redirects = build_textpages(textparts)
    build_blog(blogs, categories)
    build_rss(blogs, categories)
    build_manga(manga)
    build_misc()
    build_ops(redirects)

    print(f"生成ページ数: {len(GENERATED)}")
    missing = check_links(redirects)
    if missing:
        print(f"リンク切れ {len(missing)} 種(/wp/ /cms/ /cp/ 等は旧CMS時代の残骸で旧サイトでも404):")
        for path, srcs in sorted(missing.items()):
            print(f"  {path}  (参照元 {len(srcs)} 件: 例 {srcs[0]})")
    else:
        print("内部リンク切れなし")
    return 0


if __name__ == "__main__":
    sys.exit(main())
