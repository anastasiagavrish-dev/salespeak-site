"""Подробный кейс – рассказ по этапам с врезками и картинками (как кейсы на старом сайте).

Кейс собирается этим шаблоном, если в его записи CASE_FULL (content.py) есть поле body:
  h1, sub      – заголовок и лид
  tiles        – цифры в шапке [(цифра, пояснение)]
  facts        – факты о проекте [(название, текст)]: клиент, сроки, этапы, моя роль, результат
  body         – текст кейса в разметке статей блога (см. blog.py), картинки – ![подпись](cases/<кейс>/<файл>)
Картинки лежат в src/cases/<кейс>/ и при сборке копируются в assets/img/cases/<кейс>/.

Подключение в gen.py, в case_page сразу после строки f = CASE_FULL[c["slug"]]:
    if "body" in f:
        from case_story import case_story_page; return case_story_page(c, f, path, globals())
g – глобальные имена gen.py (layout, u, a, E и другие), чтобы страница выглядела как остальные страницы сайта.
"""
import os
import shutil

from blog import render_post


def copy_case_images(g):
    """src/cases/ → assets/img/cases/ в папке сборки (до того как ссылки на картинки получат метку версии)."""
    src = os.path.join(g["ROOT"], "src", "cases")
    if os.path.isdir(src):
        shutil.copytree(src, os.path.join(g["OUT"], "assets", "img", "cases"), dirs_exist_ok=True)


def case_story_page(c, f, path, g):
    E, u, a, SVC, CASES, SITE = g["E"], g["u"], g["a"], g["SVC"], g["CASES"], g["SITE"]
    copy_case_images(g)
    crumbs, cld = g["breadcrumbs"]([("cases/", "Кейсы"), (path, c["title"])])
    tiles = "".join(f'<li><b>{E(x)}</b><span>{E(y)}</span></li>' for x, y in f["tiles"])
    facts = "".join(f"<div><dt>{E(k)}</dt><dd>{g['rich'](v)}</dd></div>" for k, v in f["facts"])
    text, side_toc = render_post(f["body"], u, lambda p: a("img/" + p))
    svc_links = "".join(f'<a href="{u("uslugi/" + t + "/")}">{E(SVC[t]["name"])}</a>' for t in c["tags"])
    cta = f.get("cta")
    if cta:
        recog = f'<section class="recog"><div class="wrap recog-in"><h2>{E(cta["title"])}</h2><p>{E(cta["text"])}</p><a class="btn" href="#offer">{E(cta["button"])}</a></div></section>'
        facts_html = "".join(f"<li><b>{E(k)}</b> {E(v)}</li>" for k, v in cta["offer_facts"])
        offer = f"""<section class="offer" id="offer"><div class="wrap offer-in">
<div class="offer-text"><p class="label">{E(cta["offer_label"])}</p><h2>{E(cta["offer_title"])}</h2>
<ul class="offer-facts">{facts_html}</ul>
<p class="offer-msgr">Удобнее в мессенджере? Пишите в <a href="{g['TG']}">Telegram</a> или <a href="{g['WA']}">WhatsApp</a>.</p></div>
{g['lead_form']().replace('>Хочу разбор переписок<', '>' + E(cta['button']) + '<')}</div></section>"""
    else:
        recog = '<section class="recog"><div class="wrap recog-in"><h2>Узнали свою ситуацию?</h2><p>Пришлите 4–6 переписок вашего отдела продаж – покажу, где теряются сделки.</p><a class="btn" href="#offer">Хочу разбор переписок</a></div></section>'
        offer = g['offer_block']()
    similar = pick_similar(c, CASES)
    sim = "".join(g["case_card"](x) for x in similar)
    body = f"""{crumbs}<article><header class="page-hero case-hero"><div class="wrap"><p class="eyebrow">Кейс · {E(c['niche'])}</p><h1>{E(f['h1'])}</h1><p class="lead">{E(f['sub'])}</p>
<ul class="tiles">{tiles}</ul></div></header>
<div class="post-sec"><div class="wrap post-layout"><div class="post-body"><dl class="case-facts">{facts}</dl>{text}
<p class="anon">Имена и название компании не указаны по причине конфиденциальности.</p></div><aside>{side_toc}</aside></div></div></article>
{recog}
<section class="also"><div class="wrap"><p class="label">Услуги из этого кейса</p><nav class="chips">{svc_links}</nav></div></section>
<section class="cases"><div class="wrap"><div class="sec-head"><p class="label">Еще кейсы</p><h2>Похожие истории</h2></div><div class="case-grid case-grid-2">{sim}</div></div></section>
{offer}"""
    ld = [cld, {"@context": "https://schema.org", "@type": "Article", "headline": f["h1"], "description": f["sub"],
                "author": {"@type": "Person", "@id": SITE + "/#person"}, "inLanguage": "ru", "mainEntityOfPage": SITE + "/" + path}]
    g["layout"](path, f["h1"], f["sub"][:160], body, ld)


def pick_similar(c, cases, n=2):
    """Два кейса для блока «Еще кейсы»: сначала подробные с общими услугами, потом следующие по списку после текущего – так у разных кейсов разные соседи."""
    full = [x for x in cases if x.get("full")]
    i = next((k for k, x in enumerate(full) if x["slug"] == c["slug"]), -1)
    ring = full[i + 1:] + full[:max(i, 0)] if i >= 0 else full
    ring = [x for x in ring if x["slug"] != c["slug"]]
    tagged = [x for x in ring if set(x["tags"]) & set(c["tags"])]
    out = tagged[:n]
    for x in ring:
        if len(out) >= n:
            break
        if x not in out:
            out.append(x)
    return out
