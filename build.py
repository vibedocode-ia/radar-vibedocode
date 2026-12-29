#!/usr/bin/env python3
"""Gera o site estático do Radar VibeDoCode a partir das edições em
~/workspace/radar-diario/edicoes/AAAA-MM-DD.md

Uso: python3 build.py   ->  gera ./public/
Edição nova entra direto, sem aprovação (decisão do Vanderson em 29/12/2026):
salvar o .md em um dos formatos aceitos e rodar este comando de novo.
Formatos: antigo (## Mensagem N — título, ### Texto de Threads N ou ## Threads N)
e atual (## N. título, ### Mensagem WhatsApp, ### Threads, ### Capa),
ambos com ## Legenda Instagram (principal) e ## Ficha de verificação com ### N.
Capas: story-AAAA-MM-DD-N.webp na pasta das edições.
"""
import html, json, re, shutil, unicodedata
from pathlib import Path

HOME = Path.home()
EDICOES = HOME / "workspace/radar-diario/edicoes"
SELO = HOME / "workspace/vibedocode-assets/logos/vibedocode-news-real.png"
OUT = Path(__file__).parent / "public"
GRUPO = "https://chat.whatsapp.com/KHvjzro7oosHa5SKizAMM2"
SITE = "https://radar.vibedocode.pro"

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:70].strip("-") or "noticia"

def esc(s): return html.escape(s, quote=True)

def md_inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"(https?://[^\s)]+)", r'<a href="\1" rel="noopener" target="_blank">\1</a>', s)
    return s

def paras(text):
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    out = []
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        if all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{md_inline(l[2:])}</li>" for l in lines) + "</ul>")
        else:
            out.append("<p>" + "<br>".join(md_inline(l) for l in lines) + "</p>")
    return "\n".join(out)

def parse_edition(path):
    date = path.stem  # AAAA-MM-DD
    y, m, d = date.split("-")
    text = path.read_text(encoding="utf-8")
    # divide em seções por cabeçalho ## ou ###
    parts = re.split(r"(?m)^(#{2,3})\s+(.+)$", text)
    # parts: [pre, hashes, titulo, corpo, hashes, titulo, corpo, ...]
    sections = []
    for i in range(1, len(parts), 3):
        sections.append((len(parts[i]), parts[i+1].strip(), parts[i+2].strip()))
    msgs, threads, ficha = {}, {}, {}
    legenda = ""
    current_n = None
    in_ficha = False

    def clean(body):
        body = re.sub(r"(?m)^Capa:.*$", "", body)
        body = re.sub(r"(?m)^---\s*$", "", body)
        return body.strip()
    for level, title, body in sections:
        low = title.lower()
        if "ficha de verificação" in low:
            in_ficha = True
            continue
        if "autocrítica" in low and level == 2:
            in_ficha = False
            current_n = None
            continue
        if low.startswith("legenda") and not in_ficha:
            legenda = clean(body)
            continue
        # formato atual (29/12/2026 em diante): ## N. título + subseções
        nm = re.match(r"(\d)\.\s+(.+)", title)
        if nm and level == 2 and not in_ficha:
            current_n = int(nm.group(1))
            t = re.sub(r"\s*\((principal|desdobramento|candidato[^)]*)\)\s*$", "", nm.group(2).strip(), flags=re.I)
            msgs[current_n] = {"title": t, "body": ""}
            continue
        if current_n and not in_ficha and low == "mensagem whatsapp":
            msgs[current_n]["body"] = clean(body)
            continue
        if current_n and not in_ficha and low == "threads":
            threads[current_n] = clean(body)
            continue
        if current_n and not in_ficha and low == "capa":
            continue
        mm = re.match(r"mensagem\s+(\d)\s*(?:\(principal\))?\s*[-—]\s*(.+)", low)
        if mm and not in_ficha:
            n = int(mm.group(1))
            t = re.sub(r"\s*\((principal|desdobramento|candidato[^)]*)\)\s*$", "", title.split("—",1)[-1].split("-",1)[-1].strip() if "—" in title or "-" in title else title, flags=re.I)
            # título limpo: depois do primeiro — ou - após "Mensagem N"
            t = re.sub(r"^mensagem\s+\d\s*(\(principal\))?\s*[-—]\s*", "", title, flags=re.I)
            t = re.sub(r"\s*\((principal|desdobramento|candidato)[^)]*\)\s*$", "", t, flags=re.I).strip()
            # corpo pode conter subseção Threads embutida (formato 28/12 já vem separado pelo split)
            msgs[n] = {"title": t, "body": clean(body)}
            continue
        tm = re.match(r"(?:texto de )?threads\s+(\d)", low)
        if tm and not in_ficha:
            threads[int(tm.group(1))] = clean(body)
            continue
        if low.startswith("texto de threads") and not in_ficha:
            threads.setdefault(1, clean(body))
            continue
        if in_ficha:
            fm = re.match(r"(\d)\.\s+(.+)", title)
            if fm:
                ficha[int(fm.group(1))] = {"title": fm.group(2).strip(), "body": body}
    items = []
    for n in sorted(msgs):
        cover = EDICOES / f"story-{date}-{n}.webp"
        if not cover.exists() and n == 1:
            alt = EDICOES / f"capa-{date}.webp"
            cover = alt if alt.exists() else cover
        items.append({
            "n": n, "date": date, "date_br": f"{d}/{m}/{y}",
            "title": msgs[n]["title"], "body": msgs[n]["body"],
            "threads": threads.get(n, ""), "ficha": ficha.get(n),
            "legenda": legenda if n == 1 else "",
            "cover": cover if cover.exists() else None,
            "slug": f"{date}-{n}-{slugify(msgs[n]['title'])}",
            "principal": n == 1,
        })
    return {"date": date, "date_br": f"{d}/{m}/{y}", "items": items}

CSS = """
:root{--creme:#F2EBDD;--grafite:#232B1E;--oliva:#7C8F2E;--escuro:#141A12}
*{box-sizing:border-box}body{margin:0;background:var(--creme);color:var(--grafite);
font-family:Manrope,system-ui,sans-serif;line-height:1.55}
a{color:inherit}img{max-width:100%;display:block}
header.top{background:var(--escuro);color:var(--creme);padding:14px 20px;
display:flex;align-items:center;gap:16px;flex-wrap:wrap;position:sticky;top:0;z-index:5}
header.top img{height:38px;width:auto}
header.top nav{margin-left:auto;display:flex;gap:18px;font-weight:700;font-size:.95rem}
header.top nav a{text-decoration:none}header.top nav a:hover{color:#b7c46a}
.wrap{max-width:1080px;margin:0 auto;padding:24px 20px 64px}
.kicker{font-family:"Instrument Serif",serif;font-style:italic;color:var(--oliva);font-size:1.15rem}
h1{font-family:Anton,sans-serif;font-weight:400;text-transform:uppercase;line-height:1.05;
font-size:clamp(2rem,6vw,3.4rem);margin:.15em 0 .3em}
h2{font-family:Anton,sans-serif;font-weight:400;text-transform:uppercase;font-size:1.5rem;margin:2em 0 .6em}
.meta{opacity:.75;font-size:.9rem;font-weight:700}
.hero{display:grid;gap:24px;margin:12px 0 8px}
@media(min-width:760px){.hero{grid-template-columns:1.15fr .85fr;align-items:center}}
.hero img{border-radius:14px;aspect-ratio:4/5;object-fit:cover;width:100%}
.resumo{font-size:1.08rem}
.btn{display:inline-block;background:var(--oliva);color:#fff;font-weight:800;text-decoration:none;
padding:12px 20px;border-radius:999px;margin-top:14px}
.btn.dark{background:var(--grafite)}
.grid{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.card{background:#fbf7ec;border:1px solid #ddd2b8;border-radius:14px;overflow:hidden;text-decoration:none;
display:flex;flex-direction:column}
.card img{aspect-ratio:4/5;object-fit:cover;width:100%}
.card .semcapa{aspect-ratio:4/5;background:var(--grafite);color:var(--creme);display:flex;
align-items:center;justify-content:center;padding:20px;text-align:center;
font-family:Anton,sans-serif;text-transform:uppercase;font-size:1.3rem;line-height:1.2}
.card .c{padding:14px 16px 18px}.card h3{margin:.2em 0 .4em;font-size:1.05rem;line-height:1.3}
.card p{margin:0;font-size:.92rem;opacity:.85}
.tag{display:inline-block;background:var(--oliva);color:#fff;font-size:.72rem;font-weight:800;
padding:2px 9px;border-radius:999px;text-transform:uppercase;letter-spacing:.04em}
article{max-width:760px;margin:0 auto}
article .capa{border-radius:14px;margin:18px auto;max-height:78vh;width:auto}
article p{font-size:1.06rem}
.box{background:#fbf7ec;border:1px solid #ddd2b8;border-left:5px solid var(--oliva);
border-radius:10px;padding:16px 20px;margin:26px 0}
.box h2{margin-top:0;font-size:1.15rem}
.box.ficha{font-size:.95rem}
.cta{background:var(--escuro);color:var(--creme);border-radius:16px;padding:28px;margin:44px 0 0;text-align:center}
.cta h2{margin:0 0 .3em;color:var(--creme)}
.busca{width:100%;padding:14px 18px;font-size:1.05rem;border:2px solid var(--grafite);
border-radius:999px;background:#fff;font-family:inherit;margin:8px 0 22px}
footer{background:var(--escuro);color:var(--creme);padding:30px 20px;text-align:center}
footer img{height:34px;margin:0 auto 10px}
.edicao-lista{list-style:none;padding:0}.edicao-lista li{padding:12px 0;border-bottom:1px solid #ddd2b8}
.edicao-lista a{font-weight:800;text-decoration:none;font-size:1.1rem}
.acoes{display:grid;grid-template-columns:repeat(auto-fill,minmax(76px,1fr));gap:10px;margin:20px 0}
.acoes button,.acoes a.acao{background:var(--grafite);color:var(--creme);border:0;cursor:pointer;
font-family:inherit;font-weight:700;font-size:.72rem;line-height:1.15;padding:12px 6px 10px;
border-radius:14px;text-decoration:none;display:flex;flex-direction:column;align-items:center;
justify-content:center;gap:6px;text-align:center;min-height:74px}
.acoes svg{width:24px;height:24px;flex:none}
.acoes button:hover,.acoes a.acao:hover{background:var(--oliva);color:#fff}
.acoes button.ok{background:var(--oliva);color:#fff}
.acoes button.postar{background:var(--oliva);color:#fff}
textarea.copia{position:absolute;left:-9999px;top:-9999px}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
 '<link href="https://fonts.googleapis.com/css2?family=Anton&family=Instrument+Serif:ital@1&family=Manrope:wght@400;700;800&display=swap" rel="stylesheet">')

def page(title, desc, body, path="/"):
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE}{path}">
<link rel="icon" href="/assets/selo.png">{FONTS}<style>{CSS}</style></head><body>
<header class="top"><a href="/"><img src="/assets/selo.png" alt="VibeDoCode NEWS"></a>
<nav><a href="/">Hoje</a><a href="/arquivo/">Arquivo</a><a href="/busca/">Buscar</a>
<a href="{GRUPO}" rel="noopener" target="_blank">Grupo gratuito</a></nav></header>
<main class="wrap">{body}</main>
<footer><img src="/assets/selo.png" alt="VibeDoCode NEWS">
<p>Radar Diário VibeDoCode — notícia de IA traduzida pra quem constrói negócio de verdade.</p>
<p><a href="{GRUPO}" rel="noopener" target="_blank">Entrar no grupo gratuito no WhatsApp</a> · @vibedocode</p>
</footer></body></html>"""

def resumo(item, n=170):
    t = re.sub(r"\s+", " ", item["body"]).strip()
    return t[:n].rsplit(" ", 1)[0] + "…" if len(t) > n else t

def card(item):
    if item["cover"]:
        img = f'<img src="/capas/{item["slug"]}-thumb.webp" alt="{esc(item["title"])}" loading="lazy">'
    else:
        img = f'<div class="semcapa">{esc(item["title"])}</div>'
    tag = '<span class="tag">Principal</span> ' if item["principal"] else ""
    return (f'<a class="card" href="/noticia/{item["slug"]}/">{img}<div class="c">'
            f'<div class="meta">{tag}{item["date_br"]}</div><h3>{esc(item["title"])}</h3>'
            f'<p>{esc(resumo(item, 130))}</p></div></a>')

def cta():
    return (f'<section class="cta"><h2>Isso aqui é só o resumo do dia</h2>'
            f'<p>No grupo gratuito do VibeDoCode a galera troca ideia sobre cada notícia, '
            f'testa ferramenta e mostra o que funcionou no negócio de verdade.</p>'
            f'<a class="btn" href="{GRUPO}" rel="noopener" target="_blank">Entrar no grupo gratuito</a></section>')

COPY_JS = """
<script>
function radarShareFile(text, imgUrl){
  return fetch(imgUrl).then(function(r){ return r.blob(); })
    .then(function(blob){ return createImageBitmap(blob); })
    .then(function(bmp){
      var c = document.createElement('canvas');
      c.width = bmp.width; c.height = bmp.height;
      c.getContext('2d').drawImage(bmp, 0, 0);
      return new Promise(function(res, rej){
        c.toBlob(function(p){ p ? res(p) : rej(new Error('jpg')); }, 'image/jpeg', 0.92);
      });
    })
    .then(function(jpg){
      var file = new File([jpg], 'capa-radar.jpg', {type: 'image/jpeg'});
      var data = {files: [file], text: text};
      if (!navigator.share || !navigator.canShare || !navigator.canShare(data)) {
        throw new Error('sem-share');
      }
      return navigator.share(data);
    });
}
document.querySelectorAll('[data-post]').forEach(function(b){
  b.addEventListener('click', function(){
    var kind = b.getAttribute('data-post');
    var textEl = document.getElementById(b.getAttribute('data-text'));
    var text = textEl ? textEl.value : '';
    var img = b.getAttribute('data-img');
    var url = b.getAttribute('data-url');
    var o = b.innerHTML;
    function fail(msg){ b.textContent = msg;
      setTimeout(function(){ b.innerHTML = o; }, 2600); }
    var copyFirst = b.getAttribute('data-copy-first');
    if (copyFirst && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(copyFirst === 'link' ? url : text).catch(function(){});
    }
    var p = img ? radarShareFile(text, img) : Promise.reject(new Error('sem-imagem'));
    p.catch(function(e){
      if (e && e.name === 'AbortError') { return; }
      if (kind === 'threads') {
        window.open('https://www.threads.com/intent/post?text=' +
          encodeURIComponent(text) + '&url=' + encodeURIComponent(url), '_blank');
      } else {
        fail('Abre pelo celular pra postar');
      }
    });
  });
});
document.querySelectorAll('[data-copy-img]').forEach(function(b){
  b.addEventListener('click', function(){
    var url = b.getAttribute('data-copy-img');
    var o = b.innerHTML;
    function done(){ b.textContent='Imagem copiada ✓'; b.classList.add('ok');
      setTimeout(function(){ b.innerHTML=o; b.classList.remove('ok'); }, 1800); }
    function fail(){ b.textContent='Não deu, baixa a capa';
      setTimeout(function(){ b.innerHTML=o; }, 2200); }
    if (!navigator.clipboard || !window.ClipboardItem) { fail(); return; }
    var png = fetch(url).then(function(r){ return r.blob(); })
      .then(function(blob){ return createImageBitmap(blob); })
      .then(function(bmp){
        var c = document.createElement('canvas');
        c.width = bmp.width; c.height = bmp.height;
        c.getContext('2d').drawImage(bmp, 0, 0);
        return new Promise(function(res, rej){
          c.toBlob(function(p){ p ? res(p) : rej(new Error('png')); }, 'image/png');
        });
      });
    navigator.clipboard.write([new ClipboardItem({'image/png': png})]).then(done, fail);
  });
});
document.querySelectorAll('[data-copy]').forEach(function(b){
  b.addEventListener('click', function(){
    var t = document.getElementById(b.getAttribute('data-copy')).value;
    function done(){ var o=b.innerHTML; b.textContent='Copiado ✓'; b.classList.add('ok');
      setTimeout(function(){ b.innerHTML=o; b.classList.remove('ok'); }, 1800); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(done, function(){ fallback(); });
    } else { fallback(); }
    function fallback(){ var ta=document.createElement('textarea'); ta.value=t;
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch(e) {}
      document.body.removeChild(ta); }
  });
});
</script>"""

ICONS = {
 "threads": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-4 8"/></svg>',
 "instagram": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>',
 "story": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="7" y="2" width="10" height="20" rx="3"/><circle cx="12" cy="12" r="3"/></svg>',
 "whats": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12a9 9 0 1 1-16.6 4.4L3 21l4.7-1.3A9 9 0 0 1 21 12z"/></svg>',
 "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>',
 "image": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/></svg>',
 "download": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v12m0 0 5-5m-5 5-5-5"/><path d="M4 21h16"/></svg>',
 "link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>',
}

def botoes(item):
    parts = []
    def btn(label, texto, key, icon="copy"):
        tid = f"copia-{key}-{item['slug']}"
        parts.append(f'<button type="button" data-copy="{tid}" title="{label}">{ICONS[icon]}<span>{label}</span></button>'
                     f'<textarea class="copia" id="{tid}" readonly>{esc(texto)}</textarea>')
    img = f"/capas/originais/{item['slug']}{item['cover'].suffix}" if item["cover"] else ""
    feed = f"/capas/feed/{item['slug']}.jpg" if item["cover"] else ""
    news_url = f"https://radar.vibedocode.pro/noticia/{item['slug']}/"
    if item["threads"]:
        parts.append(f'<button type="button" class="postar" data-post="threads" data-copy-first="text" '
                     f'data-text="copia-threads-{item["slug"]}" data-img="{img}" '
                     f'data-url="{news_url}" title="Copia o texto e abre o compartilhamento com a imagem">{ICONS["threads"]}<span>Postar Threads</span></button>')
    if item["cover"]:
        ig_text = f"copia-legenda-{item['slug']}" if item.get("legenda") else f"copia-whats-{item['slug']}"
        parts.append(f'<button type="button" class="postar" data-post="instagram" data-copy-first="link" '
                     f'data-text="{ig_text}" data-img="{img}" '
                     f'data-url="{news_url}" title="Copia o link da matéria e abre o compartilhamento com a capa inteira">{ICONS["story"]}<span>Stories</span></button>')
        parts.append(f'<button type="button" class="postar" data-post="instagram" data-copy-first="text" '
                     f'data-text="{ig_text}" data-img="{feed}" '
                     f'data-url="{news_url}" title="Copia a legenda e compartilha a versão 4:5 sem corte">{ICONS["instagram"]}<span>Feed 4:5</span></button>')
    if item["body"]:
        btn("WhatsApp", item["body"], "whats", "whats")
    if item["threads"]:
        btn("Texto Threads", item["threads"], "threads", "copy")
    if item.get("legenda"):
        btn("Legenda", item["legenda"], "legenda", "copy")
    btn("Link matéria", news_url, "link", "link")
    if item["cover"]:
        ext = item["cover"].suffix
        parts.append(f'<button type="button" data-copy-img="/capas/originais/{item["slug"]}{ext}" title="Copiar imagem">{ICONS["image"]}<span>Copiar imagem</span></button>')
        parts.append(f'<a class="acao" href="/capas/originais/{item["slug"]}{ext}" '
                     f'download="capa-{item["slug"]}{ext}" title="Baixar capa original">{ICONS["download"]}<span>Baixar capa</span></a>')
    return f'<div class="acoes">{"".join(parts)}</div>' if parts else ""

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    (OUT / "capas").mkdir()
    (OUT / "capas" / "originais").mkdir()
    (OUT / "capas" / "feed").mkdir()
    shutil.copy(SELO, OUT / "assets/selo.png")

    files = sorted(p for p in EDICOES.glob("20??-??-??.md"))
    editions = [parse_edition(p) for p in files]
    editions = [e for e in editions if e["items"]]
    all_items = [i for e in editions for i in e["items"]]

    # capas otimizadas: thumb 540px pra grade, 900px pra página
    from PIL import Image, ImageFilter
    for item in all_items:
        if not item["cover"]:
            continue
        shutil.copy(item["cover"], OUT / "capas" / "originais" / f"{item['slug']}{item['cover'].suffix}")
        im = Image.open(item["cover"]).convert("RGB")
        for suffix, w, q in (("-thumb", 540, 72), ("", 900, 78)):
            r = im.copy()
            if r.width > w:
                r = r.resize((w, round(r.height * w / r.width)), Image.LANCZOS)
            r.save(OUT / f"capas/{item['slug']}{suffix}.webp", "WEBP", quality=q)
        # versão feed 4:5 (1080x1350) sem cortar a capa: fundo desfocado + capa inteira
        bg = im.copy()
        scale = max(1080 / bg.width, 1350 / bg.height)
        bg = bg.resize((round(bg.width * scale), round(bg.height * scale)), Image.LANCZOS)
        x = (bg.width - 1080) // 2; y = (bg.height - 1350) // 2
        bg = bg.crop((x, y, x + 1080, y + 1350)).filter(ImageFilter.GaussianBlur(40))
        fg = im.copy()
        fg.thumbnail((1080, 1350), Image.LANCZOS)
        bg.paste(fg, ((1080 - fg.width) // 2, (1350 - fg.height) // 2))
        bg.save(OUT / f"capas/feed/{item['slug']}.jpg", "JPEG", quality=90)

    latest = editions[-1]
    hero = latest["items"][0]
    hero_img = (f'<img src="/capas/{hero["slug"]}.webp" alt="{esc(hero["title"])}">'
                if hero["cover"] else "")
    resto = [i for i in reversed(all_items) if i is not hero]
    home = f"""
<p class="kicker">radar diário · edição de {latest['date_br']}</p>
<section class="hero"><div>
<span class="tag">Notícia principal</span>
<h1>{esc(hero['title'])}</h1>
<p class="resumo">{esc(resumo(hero, 300))}</p>
<a class="btn dark" href="/noticia/{hero['slug']}/">Ler a notícia</a>
</div>{hero_img}</section>
<h2>Edição de {latest['date_br']}</h2>
<div class="grid">{''.join(card(i) for i in latest['items'][1:])}</div>
<h2>Edições anteriores</h2>
<div class="grid">{''.join(card(i) for i in resto if i['date'] != latest['date'])}</div>
{cta()}"""
    (OUT / "index.html").write_text(page(
        "Radar VibeDoCode — notícia de IA todo dia",
        "Radar Diário VibeDoCode: as notícias de IA que importam pra quem constrói negócio, com o concreto, a armadilha e onde testar.",
        home), encoding="utf-8")

    # página por notícia
    for item in all_items:
        capa = (f'<img class="capa" src="/capas/{item["slug"]}.webp" alt="{esc(item["title"])}">'
                if item["cover"] else "")
        threads = (f'<section class="box"><h2>Versão Threads</h2>{paras(item["threads"])}</section>'
                   if item["threads"] else "")
        ficha = (f'<section class="box ficha"><h2>Fontes e verificação</h2>{paras(item["ficha"]["body"])}</section>'
                 if item["ficha"] else "")
        legenda = (f'<section class="box"><h2>Legenda do Instagram</h2>{paras(item["legenda"])}</section>'
                   if item.get("legenda") else "")
        body = f"""<article>
<p class="kicker">edição de {item['date_br']}</p>
<h1>{esc(item['title'])}</h1>
<p class="meta">Radar Diário VibeDoCode · {item['date_br']}</p>
{capa}{botoes(item)}{paras(item['body'])}{threads}{legenda}{ficha}{COPY_JS}
<p><a href="/edicao/{item['date']}/">← Todas as notícias da edição de {item['date_br']}</a></p>
{cta()}</article>"""
        d = OUT / "noticia" / item["slug"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(page(
            f"{item['title']} — Radar VibeDoCode", resumo(item, 150), body,
            f"/noticia/{item['slug']}/"), encoding="utf-8")

    # página por edição + arquivo
    for e in editions:
        body = f"""<p class="kicker">radar diário</p><h1>Edição de {e['date_br']}</h1>
<div class="grid">{''.join(card(i) for i in e['items'])}</div>{cta()}"""
        d = OUT / "edicao" / e["date"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(page(
            f"Edição de {e['date_br']} — Radar VibeDoCode",
            f"As {len(e['items'])} notícias do Radar VibeDoCode de {e['date_br']}.",
            body, f"/edicao/{e['date']}/"), encoding="utf-8")
    lista = "".join(
        f'<li><a href="/edicao/{e["date"]}/">Edição de {e["date_br"]}</a> '
        f'<span class="meta">· {len(e["items"])} notícias · principal: {esc(e["items"][0]["title"])}</span></li>'
        for e in reversed(editions))
    d = OUT / "arquivo"; d.mkdir()
    (d / "index.html").write_text(page("Arquivo — Radar VibeDoCode",
        "Todas as edições do Radar Diário VibeDoCode.",
        f'<p class="kicker">arquivo</p><h1>Todas as edições</h1><ul class="edicao-lista">{lista}</ul>{cta()}',
        "/arquivo/"), encoding="utf-8")

    # busca no cliente
    index = [{"t": i["title"], "d": i["date_br"], "u": f"/noticia/{i['slug']}/",
              "r": resumo(i, 140),
              "b": (i["title"] + " " + i["body"]).lower()} for i in reversed(all_items)]
    (OUT / "busca.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    d = OUT / "busca"; d.mkdir()
    busca_body = """<p class="kicker">busca</p><h1>Buscar no Radar</h1>
<input class="busca" id="q" type="search" placeholder="Ex.: n8n, token, agente, preço…" autofocus>
<div class="grid" id="res"></div>
<script>
let dados=[];
fetch('/busca.json').then(r=>r.json()).then(j=>{dados=j;mostra('')});
const q=document.getElementById('q'),res=document.getElementById('res');
const norm=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
function mostra(termo){
  const t=norm(termo).trim();
  const hits=t?dados.filter(x=>norm(x.b).includes(t)):dados;
  res.innerHTML=hits.length?hits.map(x=>
   `<a class="card" href="${x.u}"><div class="c"><div class="meta">${x.d}</div>`+
   `<h3>${x.t}</h3><p>${x.r}</p></div></a>`).join('')
   :'<p>Nada encontrado. Tenta outro termo.</p>';
}
q.addEventListener('input',()=>mostra(q.value));
</script>""" + cta()
    (d / "index.html").write_text(page("Buscar — Radar VibeDoCode",
        "Busque em todas as notícias do Radar VibeDoCode.", busca_body, "/busca/"),
        encoding="utf-8")

    print(f"edições: {len(editions)} | notícias: {len(all_items)} | "
          f"com capa: {sum(1 for i in all_items if i['cover'])} | "
          f"com Threads: {sum(1 for i in all_items if i['threads'])} | "
          f"com legenda: {sum(1 for i in all_items if i.get('legenda'))} | "
          f"com ficha: {sum(1 for i in all_items if i['ficha'])}")
    for e in editions:
        print(e["date"], [i["title"][:45] for i in e["items"]])

if __name__ == "__main__":
    main()
