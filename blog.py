"""Статьи блога: чтение posts/*.md и разметка текста статьи в html.

Формат файла статьи – шапка «ключ: значение» (rubrics: slug, slug – рубрики из RUBRICS), строка ---, текст.
В тексте:
  ## Шаг 1. Заголовок        – заголовок шага (номер выводится отдельной меткой)
  ## Заголовок               – обычный заголовок раздела
  абзацы, списки «1.» и «-», **жирный**, [текст](ссылка)
  > фраза                    – выделенная цитата
  ### Подзаголовок           – подраздел внутри раздела ##, в содержание не попадает
  [[toc]]                    – содержание статьи по заголовкам
  ::: story Подпись ... :::  – врезка-история из практики
  ::: note Подпись ... :::   – врезка-пояснение
  ::: key ... :::            – главный вывод крупно
  ::: cards ... :::          – список «1. **Название.** текст» карточками
  ::: tiles ... :::          – цифры «- **цифра** пояснение» плитками
  ::: tools ... :::          – инструменты «- **[Название](ссылка)** – текст» карточками
  ::: cta Заголовок ... :::  – фиолетовый блок с кнопкой на форму
  ::: game :::               – блок игры-тренажера «Касса тает» со ссылкой
  ::: review Подпись ... :::  – отзыв клиента обычным шрифтом, подпись под ним
  ![подпись](cases/x/1.webp) – картинка из assets/img; несколько строк подряд – картинки в ряд, подпись берется у первой
  ?? Вопрос + строки ответа  – частые вопросы (в конце файла)
"""
import html, os, re

E = html.escape
SITE = "https://a-gavrish.com"
# Рубрики блога: slug → название. В шапке статьи – «rubrics: slug1, slug2», порядок здесь = порядок кнопок на странице блога.
RUBRICS = {
    "otdel-prodazh": "Отдел продаж",
    "skripty": "Скрипты и техники",
    "vozrazheniya": "Возражения",
    "perepiska": "Переписка",
    "baza": "Работа с базой",
}
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
TRANSLIT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "h", "c", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


def ru_date(d):
    y, m, dd = d.split("-")
    return f"{int(dd)} {MONTHS[int(m) - 1]} {y}"


def slugify(t):
    t = "".join(TRANSLIT.get(c, c) for c in t.lower())
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60]


def load_posts(root):
    posts = []
    d = os.path.join(root, "posts")
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(d, fn), encoding="utf-8").read()
        head, _, body = raw.partition("\n---\n")
        meta = dict(l.split(": ", 1) for l in head.splitlines() if ": " in l)
        faq, text = [], []
        lines = body.strip().splitlines()
        i = 0
        while i < len(lines):
            if lines[i].startswith("?? "):
                q, i, ans = lines[i][3:].strip(), i + 1, []
                while i < len(lines) and lines[i].strip() and not lines[i].startswith("?? "):
                    ans.append(lines[i].strip())
                    i += 1
                faq.append((q, " ".join(ans)))
            else:
                text.append(lines[i])
                i += 1
        meta["services"] = dict(x.strip().split("=", 1) for x in meta.get("services", "").split(";") if "=" in x)
        meta["rubrics"] = [r.strip() for r in meta.get("rubrics", "").split(",") if r.strip() in RUBRICS]
        meta["body"], meta["faq"] = "\n".join(text), faq
        words = len(re.findall(r"\w+", meta["body"]))
        meta["minutes"] = max(1, round(words / 180))
        posts.append(meta)
    return sorted(posts, key=lambda p: p["date"], reverse=True)


from content import GAME_BOT, GAME_WEB


def game_block(tag="aside"):
    """Блок игры-тренажера «Касса тает»: в статье и на странице блога."""
    return f"""<{tag} class="p-game"><p class="p-label">Тренажер «Касса тает»</p><h3>Проверьте своих продавцов в игре</h3>
<p>Если хотите проверить менеджеров прямо сейчас, дайте им пройти мой тренажер. Менеджер переписывается с пятью клиентами из вашей ниши – недвижимость, стоматология, спа, турагентство, B2B и другие. Каждый слитый клиент забирает деньги из кассы, а после каждого диалога нейросеть показывает ошибки и как стоило ответить.</p>
<a class="btn" href="{GAME_BOT}" data-game>Играть в Telegram</a><a class="p-game-alt" href="{GAME_WEB}" data-game>Нет Telegram? Играть в браузере</a></{tag}>"""


SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")


def img_size(rel):
    """Ширина и высота картинки из src/ (webp, png, jpg) без сторонних библиотек; None, если не вышло."""
    try:
        with open(os.path.join(SRC_DIR, rel), "rb") as f:
            b = f.read(64 * 1024)
    except OSError:
        return None
    try:
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
            kind = b[12:16]
            if kind == b"VP8X":
                return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
            if kind == b"VP8 ":
                return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
            if kind == b"VP8L":
                v = int.from_bytes(b[21:25], "little")
                return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
        if b[:2] == b"\xff\xd8":
            i = 2
            while i < len(b) - 9:
                if b[i] != 0xFF:
                    i += 1
                    continue
                m = b[i + 1]
                if m in (0xC0, 0xC1, 0xC2):
                    return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
                i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    except Exception:
        return None
    return None


def img_tag(src, alt, rel):
    """Скриншоты сняты на ретина-экране, поэтому показываем их не шире половины их пикселей – мелкая картинка не раздувается."""
    size = img_size(rel)
    if not size:
        return f'<img src="{src}" alt="{alt}" loading="lazy" decoding="async">'
    w, h = size
    return (f'<img src="{src}" alt="{alt}" width="{w}" height="{h}" loading="lazy" decoding="async" '
            f'style="width:{min(w, max(w // 2, 280))}px;max-width:100%">')


class Render:
    """Текст статьи → html. u – функция генератора сайта для внутренних ссылок."""

    def __init__(self, u, img=None):
        self.u = u
        self.img = img or (lambda p: "/assets/img/" + p)
        self.toc = []

    def inline(self, t):
        t = E(t, quote=False)

        def link(m):
            href = m.group(2)
            if href.startswith(SITE):
                href = self.u(href[len(SITE) + 1:])
            return f'<a href="{href}">{m.group(1)}</a>'
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)

    def heading(self, t, level=2):
        """## – раздел (попадает в содержание), ### – подраздел внутри раздела (в содержание не попадает)."""
        h = f"h{level}"
        m = re.match(r"Шаг (\d+)\.\s*(.*)", t)
        if m:
            hid = "shag-" + m.group(1)
            if level == 2:
                self.toc.append((hid, f"Шаг {m.group(1)}. {m.group(2)}"))
            return f'<{h} id="{hid}" class="p-step"><span class="p-num">Шаг {m.group(1)}</span> {self.inline(m.group(2))}</{h}>'
        hid = slugify(t)
        if level == 2:
            self.toc.append((hid, t))
        return f'<{h} id="{hid}">{self.inline(t)}</{h}>'

    def items(self, lines):
        """Строки списка → пункты (продолжение пункта без маркера приклеивается к нему)."""
        out = []
        for l in lines:
            m = re.match(r"^(?:\d+\.|-)\s+(.*)", l)
            if m:
                out.append(m.group(1))
            elif l.strip() and out:
                out[-1] += " " + l.strip()
        return out

    def lead_split(self, item):
        """«**Название.** текст» → (Название, текст); ссылка в названии сохраняется."""
        m = re.match(r"^\*\*(.+?)\*\*\s*[–-]?\s*(.*)", item)
        if not m:
            return "", item
        rest = m.group(2)
        return m.group(1).rstrip("."), rest[:1].upper() + rest[1:]

    def block(self, kind, label, lines):
        if kind == "cards":
            cards = []
            for n, it in enumerate(self.items(lines), 1):
                t, rest = self.lead_split(it)
                cards.append(f'<li><span class="p-card-n">{n:02d}</span><div><h3>{self.inline(t)}</h3><p>{self.inline(rest)}</p></div></li>')
            return f'<ol class="p-cards">{"".join(cards)}</ol>'
        if kind == "tiles":
            tiles = []
            for it in self.items(lines):
                t, rest = self.lead_split(it)
                tiles.append(f"<li><b>{self.inline(t)}</b><span>{self.inline(rest)}</span></li>")
            return f'<ul class="p-tiles">{"".join(tiles)}</ul>'
        if kind == "tools":
            tools = []
            for it in self.items(lines):
                t, rest = self.lead_split(it)
                tools.append(f'<li><h3>{self.inline(t)}</h3><p>{self.inline(rest)}</p></li>')
            return f'<ul class="p-tools">{"".join(tools)}</ul>'
        if kind == "game":
            return game_block()
        inner = self.render(lines)
        if kind == "review":
            return f'<figure class="p-review"><blockquote>{inner}</blockquote><figcaption>{E(label)}</figcaption></figure>'
        if kind == "story":
            return f'<aside class="p-story"><p class="p-label">{E(label)}</p>{inner}</aside>'
        if kind == "note":
            return f'<aside class="p-note"><p class="p-label">{E(label)}</p>{inner}</aside>'
        if kind == "key":
            return f'<div class="p-key">{inner}</div>'
        if kind == "cta":
            # «::: cta Заголовок | Текст кнопки» – кнопка под тему статьи, по умолчанию разбор переписок
            label, _, button = label.partition(" | ")
            hid = slugify(label)
            self.toc.append((hid, label))
            return f'<section class="p-cta"><h2 id="{hid}">{E(label)}</h2>{inner}<a class="btn" href="#offer">{E(button or "Хочу разбор переписок")}</a></section>'
        return inner

    def figure(self, imgs):
        """Картинки подряд → одна фигура; картинка кликабельна и открывается в полном размере."""
        cells = "".join(f'<a href="{self.img(p)}" target="_blank" rel="noopener">{img_tag(self.img(p), E(alt), p)}</a>' for alt, p in imgs)
        cap = imgs[0][0]
        return (f'<figure class="p-fig"><div class="p-fig-row" style="--n:{min(len(imgs), 3)}">{cells}</div>'
                + (f"<figcaption>{self.inline(cap)}</figcaption>" if cap else "") + "</figure>")

    def render(self, lines):
        out, buf, lst = [], [], None

        def flush():
            nonlocal buf, lst
            if buf:
                out.append("<p>" + self.inline(" ".join(buf)) + "</p>")
                buf = []
            if lst:
                tag, its = lst
                out.append(f"<{tag}>" + "".join(f"<li>{self.inline(i)}</li>" for i in its) + f"</{tag}>")
                lst = None
        i = 0
        while i < len(lines):
            line = lines[i].rstrip()
            m_blk = re.match(r"^:::\s*(\w+)\s*(.*)$", line)
            m_img = re.match(r"^!\[(.*?)\]\((\S+)\)$", line)
            mo, mu = re.match(r"^\d+\.\s+(.*)", line), re.match(r"^-\s+(.*)", line)
            if line.startswith("|") and line.endswith("|"):
                flush()
                rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                        rows.append(cells)
                    i += 1
                head, body = rows[0], rows[1:]
                th = "".join(f"<th>{self.inline(c)}</th>" for c in head)
                trs = "".join("<tr>" + "".join(f"<td>{self.inline(c)}</td>" for c in r) + "</tr>" for r in body)
                out.append(f'<div class="p-table"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
                continue
            if m_img:
                flush()
                imgs = []
                while i < len(lines):
                    mi = re.match(r"^!\[(.*?)\]\((\S+)\)$", lines[i].rstrip())
                    if not mi:
                        break
                    imgs.append((mi.group(1), mi.group(2)))
                    i += 1
                out.append(self.figure(imgs))
                continue
            if m_blk:
                flush()
                kind, label, inner = m_blk.group(1), m_blk.group(2).strip(), []
                i += 1
                while i < len(lines) and lines[i].strip() != ":::":
                    inner.append(lines[i])
                    i += 1
                out.append(self.block(kind, label, inner))
            elif not line:
                flush()
            elif line == "[[toc]]":
                flush()
                out.append("<!--TOC-->")
            elif line.startswith("### "):
                flush()
                out.append(self.heading(line[4:], 3))
            elif line.startswith("## "):
                flush()
                out.append(self.heading(line[3:]))
            elif line.startswith("> "):
                flush()
                out.append(f'<blockquote class="p-quote"><p>{self.inline(line[2:])}</p></blockquote>')
            elif mo or mu:
                tag = "ol" if mo else "ul"
                if buf or (lst and lst[0] != tag):
                    flush()
                lst = lst or (tag, [])
                lst[1].append((mo or mu).group(1))
            else:
                if lst:
                    flush()
                buf.append(line)
            i += 1
        flush()
        return "\n".join(out)


NUM_PREFIX = re.compile(r"^\d+\.\s+")


def toc_html(toc, cls):
    # содержание без сквозной нумерации, чтобы цифры не спорили с номерами шагов в тексте;
    # шаги подписаны в содержании так же, как в заголовке («Шаг 1. …»)
    items = "".join(f'<li><a href="#{i}">{E(NUM_PREFIX.sub("", t))}</a></li>' for i, t in toc)
    return f'<nav class="{cls}" aria-label="Содержание"><p class="p-label">Содержание</p><ul>{items}</ul></nav>'


def render_post(body, u, img=None):
    """Текст статьи → (html, содержание для боковой колонки). Содержание в тексте видно только на узких экранах."""
    r = Render(u, img)
    h = r.render(body.splitlines())
    return h.replace("<!--TOC-->", toc_html(r.toc, "p-toc")), toc_html(r.toc, "p-toc-side")


if __name__ == "__main__":
    import sys
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    for p in load_posts(root):
        h, toc = render_post(p["body"], lambda x: "/" + x)
        print(p["slug"], p["minutes"], "мин;", toc.count("<li>"), "разделов;", h.count("<aside"), "врезок;", len(p["faq"]), "вопросов")
        if len(sys.argv) > 2:
            open(sys.argv[2], "w").write(h)


# Нижний блок статьи. По умолчанию – бесплатный разбор переписок (offer_block из gen.py).
# «offer: ...» в шапке статьи выбирает оффер под тему статьи (тексты взяты из офферов кейсов).
CALL = ("Формат", "созвон в Zoom до часа")
OFFERS = {
    "konsultaciya": dict(label="Бесплатно", title="Консультация по вашему отделу продаж", button="Обсудить проект",
                         facts=[("Вы рассказываете", "о задаче и о том, как продаете сейчас"),
                                ("Вы получаете", "взгляд со стороны и план, с чего начать"), CALL]),
    "trening": dict(label="Бесплатно", title="Обсуждение тренинга для вашей команды", button="Обсудить тренинг",
                    facts=[("Вы рассказываете", "о команде, продукте и задачах отдела"),
                           ("Вы получаете", "понимание, какой формат тренинга вам подойдет и что войдет в программу"), CALL]),
    "motivaciya": dict(label="Бесплатно", title="Консультация по системе мотивации", button="Обсудить мотивацию",
                       facts=[("Вы рассказываете", "как сейчас платите менеджерам и какой у вас цикл сделки"),
                              ("Вы получаете", "разбор системы мотивации и что поменять в первую очередь"), CALL]),
    "baza": dict(label="Бесплатно", title="Консультация по работе с клиентской базой", button="Обсудить работу с базой",
                 facts=[("Вы рассказываете", "как продаете сейчас и что знаете о своих клиентах"),
                        ("Вы получаете", "понимание, кого вернуть из базы, и план первых шагов"), CALL]),
    "autrich": dict(label="Бесплатно", title="Консультация по поиску клиентов в B2B", button="Обсудить поиск клиентов",
                    facts=[("Вы рассказываете", "кому продаете и как ищете клиентов сейчас"),
                           ("Вы получаете", "понимание, где искать клиентов и с чего начать"), CALL]),
    "kp": dict(label="Бесплатно", title="Разбор вашего коммерческого предложения", button="Хочу разбор КП",
               facts=[("Вы присылаете", "КП, которое отправляете клиентам"),
                      ("Вы получаете", "разбор и что поменять в первую очередь"), CALL]),
}
KONSULTACIYA = OFFERS["konsultaciya"]


def post_offer(p, g):
    o = OFFERS.get(p.get("offer") or "")
    if not o:
        return g["offer_block"]()
    facts = "".join(f"<li><b>{E(k)}</b> {E(v)}</li>" for k, v in o["facts"])
    form = g["lead_form"]().replace(">Хочу разбор переписок<", f">{E(o['button'])}<")
    return f"""<section class="offer" id="offer"><div class="wrap offer-in">
<div class="offer-text"><p class="label">{E(o["label"])}</p><h2>{E(o["title"])}</h2>
<ul class="offer-facts">{facts}</ul>
<p class="offer-msgr">Удобнее в мессенджере? Пишите в <a href="{g['TG']}">Telegram</a> или <a href="{g['WA']}">WhatsApp</a>.</p></div>
{form}</div></section>"""
