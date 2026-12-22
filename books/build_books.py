#!/usr/bin/env python3
"""Build the Books section pages for anwaardigital.com from
~/workspace/website/books/master-list.md — VERIFIED entries only.

Outputs (workspace only, never pushed by this script):
  ~/workspace/website/books.html
  ~/workspace/website/books/audio-books.html
  ~/workspace/website/books/pdf-books.html

Rules enforced here:
- Only VERIFIED tables are parsed; DRAFT tables are ignored entirely.
- Source URLs are copied verbatim, never changed or invented.
- Muntakhab Ahadith (Al-Huda) is entry #1 on the audio page.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path.home() / "workspace" / "website"
MASTER = ROOT / "books" / "master-list.md"

# Broad filter category per (section, row sub-category text).
# Subcat-keyword based (not row-number based) so later batches keep
# correct categories when rows are appended.
def cat_for(section, subcat):
    s = subcat or ""
    if section == "hindi-ali":
        return "Hindi Books" if "Hindi" in s else "Seerat"
    if section == "quran":
        return "Quran"
    if section == "hadith":
        return "Hadith"
    if section == "fiqh-aqaid":
        if "Aqaid" in s or "Aqeedah" in s:
            return "Aqaid"
        return "Fiqh"
    if section == "seerat-history":
        if "History" in s:
            return "Islamic History"
        return "Seerat"
    if section == "barelvi-tasawwuf-dua":
        if s == "Aqaid / Barelvi":
            return "Barelvi Ulama"
        if "Children" in s:
            return "Children"
        if "Biography" in s or "Malfoozat" in s:
            return "Barelvi Ulama"
        if "Dars-e-Quran" in s:
            return "Barelvi Ulama"
        if "Naat" in s or "Hamd" in s or "Kalam" in s:
            return "Naat"
        if "Dua" in s:
            return "Dua"
        if "Aqaid" in s:
            return "Aqaid"
        if "Fatawa" in s or "Fiqh" in s:
            return "Fiqh"
        return "Tasawwuf"
    return "Quran"

SECTION_ORDER = ["quran", "hadith", "fiqh-aqaid", "seerat-history", "barelvi-tasawwuf-dua"]


def parse_verified(path):
    """Return {('audio'|'pdf'): [entry, ...]} from VERIFIED tables only."""
    text = path.read_text(encoding="utf-8")
    entries = {"audio": [], "pdf": []}
    current_section = None
    current_kind = None  # 'audio' | 'pdf' | 'draft'
    for line in text.splitlines():
        m = re.match(r"## CATEGORY:\s*(\S+)", line)
        if m:
            current_section = m.group(1)
            current_kind = None
            continue
        m = re.match(r"## VERIFIED — (AUDIO|PDF)", line)
        if m:
            current_kind = m.group(1).lower()
            continue
        if line.startswith("## DRAFT"):
            current_kind = "draft"
            continue
        if line.startswith("## "):
            current_kind = None
            continue
        if current_kind in ("audio", "pdf") and line.startswith("|") and not line.startswith("| #"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 9 or not cells[0].isdigit():
                continue
            idx = int(cells[0])
            cat = cat_for(current_section, cells[4])
            entries[current_kind].append({
                "section": current_section,
                "idx": idx,
                "title_ur": cells[1],
                "title_en": cells[2],
                "author": cells[3],
                "subcat": cells[4],
                "language": cells[5],
                "source": cells[7],
                "url": cells[8],
                "cat": cat,
            })
    return entries


def esc(s):
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- templates
GTAG = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-Y1L9MCHLC4"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-Y1L9MCHLC4');
</script>
<script src="{P}cookie-consent.js" defer></script>"""

HEAD_COMMON = """
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="author" content="Malik Muhammad Anwaar">
<meta name="robots" content="index, follow">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{P}styles.css">
<link rel="icon" type="image/png" href="{P}anwaar-icon-192.png">"""

BOOK_CSS = """
<style>
.books-wrap{max-width:1000px;margin:0 auto;padding:5.5rem 1.2rem 3.5rem}
.books-wrap h1{font-size:2rem;color:#7fe0b2;line-height:1.35;margin:.4rem 0 .8rem}
.books-wrap h2{font-size:1.45rem;color:#7fe0b2;margin:2.2rem 0 .8rem}
.books-wrap h3{font-size:1.08rem;color:#7fe0b2;margin:1.3rem 0 .3rem}
body.light-mode .books-wrap h3{color:#0A3D2E}
.books-wrap p,.books-wrap li{color:#c8d6d0;line-height:1.85}
.books-wrap a{color:#6fd3a7;font-weight:500}
.credit-note{background:#152b25;border:1px solid #23453a;border-left:4px solid #FFD700;border-radius:.6rem;padding:1rem 1.2rem;margin:1.4rem 0}
.credit-note strong{color:#fff}
.books-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px;margin:1.6rem 0}
.book-card{background:#122b21;border:1px solid #23453a;border-radius:.9rem;padding:1.3rem 1.4rem;display:flex;flex-direction:column;gap:.35rem}
.book-card:hover{border-color:rgba(255,215,0,.45)}
.book-title-ur{font-size:1.35rem;line-height:1.9;color:#fff;text-align:right}
.book-title-en{font-size:1.05rem;font-weight:600;color:#7fe0b2}
.book-meta{font-size:.88rem;color:#9db8ab;line-height:1.6}
.book-badge{display:inline-block;background:#0d2818;border:1px solid #7fe0b2;color:#7fe0b2;border-radius:2rem;padding:.1rem .7rem;font-size:.78rem;font-weight:600;margin-right:.4rem}
.book-lang{font-size:.8rem;color:#9db8ab}
.book-btn{margin-top:.6rem;align-self:flex-start}
.book-search-row{display:flex;flex-wrap:wrap;gap:12px;margin:1.4rem 0}
.book-search-row input[type="search"]{flex:1;min-width:220px;padding:.7rem 1rem;border-radius:.6rem;border:1px solid #23453a;background:#122b21;color:#e6f2ec;font-family:inherit;font-size:1rem}
.book-search-row select{padding:.7rem 1rem;border-radius:.6rem;border:1px solid #23453a;background:#122b21;color:#e6f2ec;font-family:inherit;font-size:1rem}
.book-search-row input[type="search"]::placeholder{color:#8aa89c}
.book-count{font-size:.9rem;color:#9db8ab;margin:.4rem 0}
.no-results{display:none;text-align:center;padding:2rem 0;color:#9db8ab}
.cat-list{columns:2;column-gap:2rem;margin:.6rem 0 1.4rem}
.cat-list li{break-inside:avoid;margin-bottom:.5rem}
body.light-mode .books-wrap h1,body.light-mode .books-wrap h2{color:#0A3D2E}
body.light-mode .books-wrap p,body.light-mode .books-wrap li{color:#444}
body.light-mode .credit-note{background:#f4f8f6;border-color:#e2ece8}
body.light-mode .credit-note strong{color:#0A3D2E}
body.light-mode .book-card{background:#fff;border-color:#e2ece8}
body.light-mode .book-title-ur{color:#0A3D2E}
body.light-mode .book-title-en{color:#0e6b4d}
body.light-mode .book-meta,body.light-mode .book-lang,body.light-mode .book-count{color:#666}
body.light-mode .book-search-row input[type="search"],body.light-mode .book-search-row select{background:#fff;color:#222;border-color:#d5e2dc}
</style>"""

NAV = """
<!-- ============ NAVBAR ============ -->
<nav class="navbar" id="navbar">
  <div class="nav-inner">
    <a href="{P}index.html" class="brand">
      <span class="brand-icon"><img src="{P}anwaar-icon-192.png" alt="Anwaar Digital" width="34" height="34"></span>
      <span class="brand-text">Anwaar <span class="gold">Digital</span></span>
    </a>
    <button class="nav-toggle" id="navToggle" aria-label="Menu">☰</button>
    <button id="darkModeToggle" class="dark-toggle" aria-label="Toggle theme"></button>
    <ul class="nav-links" id="navLinks">
      <li><a href="{P}index.html">Home</a></li>
      <li><a href="{P}blog.html">Blog</a></li>
      <li><a href="{P}books.html"{BOOKSACTIVE}>Books</a></li>
      <li><a href="{P}about.html">About</a></li>
      <li><a href="{P}contact.html">Contact</a></li>
    </ul>
  </div>
</nav>"""

FOOTER = """
<!-- ============ FOOTER ============ -->
<footer class="footer">
  <div class="container">
    <div class="footer-brand"><img src="{P}anwaar-icon-192.png" alt="Anwaar Digital" width="30" height="30">Anwaar <span class="gold-text">Digital</span></div>
    <p>All apps developed by Malik Muhammad Anwaar</p>
    <p class="footer-note"> Please remember me in your prayers</p>
    <div class="footer-links">
      <a href="{P}index.html">Home</a> · <a href="{P}blog.html">Blog</a> · <a href="{P}books.html">Books</a> · <a href="{P}about.html">About</a> · <a href="{P}contact.html">Contact</a>
    </div>
    <div class="footer-links footer-legal">
      <a href="{P}privacy.html">Privacy Policy</a> · <a href="{P}terms.html">Terms of Service</a> · <a href="{P}disclaimer.html">Disclaimer</a>
    </div>
    <div class="social-links">
      <a href="https://www.youtube.com/@TareekhKayRaaz-y9h" target="_blank" rel="noopener" aria-label="Tareekh Kay Raaz on YouTube" title="Tareekh Kay Raaz"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="4"/><polygon points="10 9.5 15.5 12 10 14.5" fill="currentColor" stroke="none"/></svg></a>
      <a href="https://wa.me/923288317526" target="_blank" rel="noopener" aria-label="WhatsApp" title="WhatsApp"><svg fill="currentColor" aria-hidden="true" role="img" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><title>WhatsApp</title><path d="M17.472 14.375c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg></a>
      <a href="mailto:contact@anwaardigital.com" aria-label="Email" title="Email"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2-2-2z"/><polyline points="22,6 12,13 2,6"/></svg></a>
    </div>
    <p class="copyright">© 2026 Anwaar Digital. All rights reserved.</p>
  </div>
</footer>

<a href="https://wa.me/923288317526?text=Assalam%20o%20Alaikum!" target="_blank" rel="noopener" class="wa-float" aria-label="WhatsApp"><svg viewBox="0 0 32 32" width="32" height="32" fill="#fff" xmlns="http://www.w3.org/2000/svg"><path d="M16 3C9.4 3 4 8.4 4 15c0 2.4.7 4.6 1.9 6.5L4 29l7.7-1.9c1.8 1 3.9 1.6 6.1 1.6h.2c6.6 0 12-5.4 12-12S22.6 3 16 3zm0 21.8c-1.9 0-3.7-.5-5.3-1.5l-.4-.2-4.6 1.1 1.2-4.4-.3-.4c-1.1-1.7-1.7-3.7-1.7-5.7 0-5.5 4.5-10 10-10s10 4.5 10 10-4.5 10.1-9.9 10.1zm5.5-7.4c-.3-.2-1.8-.9-2-1-.3-.1-.5-.2-.7.1-.2.3-.8 1-1 1.2-.2.2-.4.2-.7.1-.3-.2-1.3-.5-2.4-1.5-.9-.8-1.5-1.8-1.7-2-.2-.3 0-.5.1-.6l.9-1c.2-.3.3-.5.4-.7.1-.2 0-.4 0-.6-.1-.2-.7-1.7-1-2.3-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.6.2-.9.4-.3.3-1.1 1.1-1.1 2.7s1.2 3.1 1.3 3.4c.2.2 2.2 3.4 5.4 4.8.8.3 1.4.5 1.8.7.8.2 1.5.2 2 .1.6-.1 1.8-.7 2-1.4.3-.7.3-1.3.2-1.4-.1-.1-.3-.2-.6-.3z"/></svg></a>

<script src="{P}darkmode.js"></script>
<script>
document.getElementById('navToggle').addEventListener('click', function(){ document.getElementById('navLinks').classList.toggle('open'); });
</script>

<!-- Back to top button -->
<button id="backToTop" aria-label="Back to top" title="Back to top"
style="position:fixed;bottom:24px;right:24px;width:48px;height:48px;border-radius:50%;border:none;background:#FFD700;color:#1a1a1a;font-size:22px;line-height:1;cursor:pointer;opacity:0;visibility:hidden;transition:opacity .3s,visibility .3s,transform .2s;box-shadow:0 4px 12px rgba(0,0,0,.35);z-index:9999;padding:0;">&#8593;</button>
<script>
(function(){var b=document.getElementById('backToTop');if(!b)return;
window.addEventListener('scroll',function(){var s=window.pageYOffset||document.documentElement.scrollTop;
if(s>300){b.style.opacity='1';b.style.visibility='visible';}else{b.style.opacity='0';b.style.visibility='hidden';}},{passive:true});
b.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
b.addEventListener('mouseenter',function(){b.style.transform='scale(1.12)';});
b.addEventListener('mouseleave',function(){b.style.transform='scale(1)';});})();
</script>"""

FILTER_JS = """
<script>
(function(){
  var q = document.getElementById('bookSearch');
  var sel = document.getElementById('catFilter');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.book-card'));
  var count = document.getElementById('bookCount');
  var none = document.getElementById('noResults');
  function apply(){
    var term = (q.value || '').toLowerCase().trim();
    var cat = sel.value;
    var shown = 0;
    cards.forEach(function(c){
      var text = (c.getAttribute('data-search') || '').toLowerCase();
      var ok = (!term || text.indexOf(term) !== -1) && (cat === 'all' || c.getAttribute('data-cat') === cat);
      c.style.display = ok ? '' : 'none';
      if (ok) shown++;
    });
    count.textContent = shown + ' of ' + cards.length + ' books shown';
    none.style.display = shown === 0 ? 'block' : 'none';
  }
  q.addEventListener('input', apply);
  sel.addEventListener('change', apply);
})();
</script>"""

CREDIT_TEXT = ("All books belong to their authors, publishers and the original sources that share them. "
               "Anwaar Digital does not host any book — every Listen or Read button takes you to the original "
               "source (archive.org, Al-Huda International or Dawat-e-Islami), and full credit is given to the source on every book. "
               "Nothing here is re-hosted or copied.")

# ---------------------------------------------------------------- builders
def book_card(e, btn_text, n):
    author = e["author"] if e["author"] != "—" else "Not listed"
    search = " ".join([e["title_ur"], e["title_en"], author, e["cat"], e["subcat"], e["language"], e["source"]])
    return f"""      <article class="book-card" data-cat="{esc(e['cat'])}" data-search="{esc(search)}">
        <h3 class="book-title-ur" dir="rtl" lang="ur">{esc(e['title_ur'])}</h3>
        <div class="book-title-en">{esc(e['title_en'])}</div>
        <div class="book-meta">Author: {esc(author)}</div>
        <div><span class="book-badge">{esc(e['cat'])}</span> <span class="book-lang">Language: {esc(e['language'])}</span></div>
        <div class="book-meta">Source: {esc(e['source'])}</div>
        <a class="btn btn-gold book-btn" href="{esc(e['url'])}" target="_blank" rel="noopener">{btn_text}</a>
      </article>"""



BOOKS_FAQ = [
 ("Are these Islamic books free?", "Yes. All 375 audio books and 483 PDF books on Anwaar Digital are free to listen to, read and download. There is no signup and no charge."),
 ("Which Islamic books are included?", "The collection covers the Holy Quran with Urdu translation and tafsir (including Kanz-ul-Iman), Hadith collections such as Sahih Bukhari, Hanafi Fiqh and Fatawa (including Bahar-e-Shariat and Fatawa Razawiyya), Aqaid, Seerat-un-Nabi, Islamic history, the works of Barelvi Ulama, Tasawwuf, duas and books for children."),
 ("In which language are the books?", "The books are mainly in Urdu, so Urdu readers and listeners anywhere in the world can benefit from them."),
 ("Does Anwaar Digital host these books?", "No. Anwaar Digital does not host or copy any book. Every Listen or Read button takes you to the original source (archive.org, Al-Huda International or Dawat-e-Islami), with full credit to the author, publisher and source on every book."),
 ("How do I find a specific book?", "Open the Audio Books or PDF Books page and use the search box to search by title or author, or use the category filter to browse Quran, Hadith, Fiqh, Aqaid, Seerat and other categories."),
]
PDF_FAQ = [
 ("Are these Islamic PDF books free to download?", "Yes. All 483 PDF books listed here are free to read online or download, with no signup and no charge."),
 ("Which PDF books can I read here?", "Urdu PDF books including Kanz-ul-Iman (Quran translation by Imam Ahmed Raza Khan Barelvi), Sahih Bukhari, Bahar-e-Shariat, Fatawa Razawiyya, Seerat, Fiqh, Aqaid, Tasawwuf and more, across 11 categories."),
 ("Where does the download come from?", "Anwaar Digital does not host any book. The Read / Download PDF button takes you to the original source (archive.org, Al-Huda International or Dawat-e-Islami), with full credit to the author, publisher and source."),
 ("How do I find a book by title or author?", "Use the search box at the top of this page to search by title or author, or choose a category such as Quran, Hadith or Fiqh from the filter."),
]
AUDIO_FAQ = [
 ("Are these Islamic audio books free to listen to?", "Yes. All 375 audio books listed here are free to listen to online, with no signup and no charge."),
 ("What can I listen to here?", "Quran tilawat with Urdu tarjuma, Hadith dars, Seerat-un-Nabi, Fiqh, bayanat and naats in Urdu, across 11 categories including Quran, Hadith, Seerat and Tasawwuf."),
 ("Where does the audio come from?", "Anwaar Digital does not host any audio book. The Listen button takes you to the original source (archive.org, Al-Huda International or Dawat-e-Islami), with full credit to the author and source."),
 ("How do I find an audio book by title or author?", "Use the search box at the top of this page to search by title or author, or choose a category such as Quran, Hadith or Seerat from the filter."),
]

def faq_ld(qas):
    return json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas]},
        ensure_ascii=False, indent=2)

def faq_html(qas):
    items = "\n".join(f"  <h3>{q}</h3>\n  <p>{a}</p>" for q, a in qas)
    return "  <h2>Frequently Asked Questions</h2>\n" + items + "\n"

def listing_page(kind, entries, title, desc, canonical, btn_text, pfx):
    itemlist = [{
        "@type": "ListItem", "position": i + 1,
        "item": {"@type": "Book", "name": e["title_en"],
                 "inLanguage": e["language"], "url": e["url"],
                 "author": {"@type": "Person", "name": e["author"]} if e["author"] != "—" else None}
    } for i, e in enumerate(entries)]
    for it in itemlist:
        if it["item"]["author"] is None:
            del it["item"]["author"]
    ld = {"@context": "https://schema.org", "@type": "ItemList",
          "name": title, "description": desc, "numberOfItems": len(entries),
          "itemListElement": itemlist}
    cats = sorted({e["cat"] for e in entries})
    options = '<option value="all">All categories</option>\n' + "\n".join(
        f'        <option value="{esc(c)}">{esc(c)}</option>' for c in cats)
    cards = "\n".join(book_card(e, btn_text, i + 1) for i, e in enumerate(entries))
    nav = NAV.replace("{P}", pfx).replace("{BOOKSACTIVE}", ' class="active"')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{GTAG.replace("{P}", pfx)}
{HEAD_COMMON.replace("{P}", pfx)}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="islamic books urdu, free islamic audio books, free islamic pdf books, urdu islamic books, kanz-ul-iman, sahih bukhari urdu, seerat books">
<link rel="canonical" href="{canonical}">
<!-- Open Graph -->
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:site_name" content="Anwaar Digital">
<meta property="og:image" content="https://anwaardigital.com/anwaar-icon-512.png">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
{BOOK_CSS}
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
<script type="application/ld+json">
{faq_ld(AUDIO_FAQ if kind == 'audio' else PDF_FAQ)}
</script>
</head>
<body>
{nav}
<main>
<div class="books-wrap">
  <h1>{'Free Islamic Audio Books in Urdu — Listen Online' if kind == 'audio' else ('Hindi PDF Books — Free Islamic Books in Hindi' if kind == 'hindi' else 'Free Islamic PDF Books in Urdu — Read &amp; Download')}</h1>
  <p>{esc(desc)}</p>
  <p>{'This Hindi section lists free Islamic PDF books in Hindi (Devanagari), starting with books on the shan of Hazrat Ali (رضی اللہ عنہ) — Faizane Moula Ali Mushkil Kusha, Karamate Shere Khuda and Tehqeeqe Imamat by Ala Hazrat Imam Ahmad Raza Khan Barelvi — followed by Kanzul Iman Hindi and other Sunni Hanafi Barelvi books. Search by title or author, then tap Read / Download PDF to open the book at its original source.' if kind == 'hindi' else ('This page lists 375 free Islamic audio books in Urdu. Search by title or author, or filter by category — Quran, Hadith, Fiqh, Aqaid, Seerat, Islamic History, Barelvi Ulama, Tasawwuf, Dua, Naat and Children — then tap Listen to hear the book at its original source.' if kind == 'audio' else 'This page lists 483 free Islamic PDF books in Urdu and Hindi. Search by title or author, or filter by category — Quran, Hadith, Fiqh, Aqaid, Seerat, Islamic History, Barelvi Ulama, Tasawwuf, Dua, Naat and Children — then tap Read / Download PDF to open the book at its original source.')}</p>
  <div class="credit-note"><strong>Credit and sources:</strong> {CREDIT_TEXT}</div>
  <div class="credit-note"><strong>Free Islam 786 app:</strong> Quran, Hadith, dua aur namaz ke waqt ke liye hamari muft app dekhen — <a href="{pfx}apps/islam-786.html">Islam 786 app</a> &middot; <a href="{pfx}ai/">Anwaar AI</a> &middot; <a href="https://whatsapp.com/channel/0029Vb9yFEE2kNFstKrUJJ0r" target="_blank" rel="noopener">WhatsApp Channel</a></div>
  <div class="book-search-row">
    <input type="search" id="bookSearch" placeholder="Search by title or author..." aria-label="Search books">
    <select id="catFilter" aria-label="Filter by category">
{options}
    </select>
  </div>
  <p class="book-count" id="bookCount">{len(entries)} of {len(entries)} books shown</p>
  <div class="books-grid" id="booksGrid">
{cards}
  </div>
  <p class="no-results" id="noResults">No books match your search. Try a different word or choose another category.</p>
  <div class="credit-note"><strong>Credit and sources:</strong> {CREDIT_TEXT}</div>
{faq_html(AUDIO_FAQ if kind == 'audio' else PDF_FAQ)}  <p><a href="{pfx}books.html">&larr; Back to Books</a></p>
</div>
</main>
{FOOTER.replace("{P}", pfx)}
{FILTER_JS}
</body>
</html>
"""


def landing_page(audio_n, pdf_n):
    pfx = ""
    nav = NAV.replace("{P}", pfx).replace("{BOOKSACTIVE}", ' class="active"')
    ld = {"@context": "https://schema.org", "@type": "CollectionPage",
          "name": "Islamic Books — Free Audio & PDF Books | Anwaar Digital",
          "description": "Free Islamic books in Urdu: listen to audio books or read and download PDF books. All books link to their original sources with full credit.",
          "url": "https://anwaardigital.com/books.html",
          "inLanguage": "en",
          "isPartOf": {"@type": "WebSite", "name": "Anwaar Digital", "url": "https://anwaardigital.com/"},
          "author": {"@type": "Person", "name": "Malik Muhammad Anwaar"}}
    cats = ["Hindi Books", "Quran", "Hadith", "Fiqh", "Aqaid", "Seerat", "Islamic History",
            "Barelvi Ulama", "Tasawwuf", "Dua & Children"]
    cat_items = "\n".join(f"      <li><strong>{esc(c)}</strong></li>" for c in cats)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{GTAG.replace("{P}", pfx)}
{HEAD_COMMON.replace("{P}", pfx)}
<title>Islamic Books — Free Audio &amp; PDF Books | Anwaar Digital</title>
<meta name="description" content="Free Islamic books in Urdu — listen to audio books or read and download PDF books. Quran, Hadith, Fiqh, Aqaid, Seerat, Islamic History and more. All books link to their original sources with full credit.">
<meta name="keywords" content="islamic books, free islamic audio books, free islamic pdf books, urdu islamic books, quran urdu, hadith books urdu, seerat books">
<link rel="canonical" href="https://anwaardigital.com/books.html">
<!-- Open Graph -->
<meta property="og:type" content="website">
<meta property="og:title" content="Islamic Books — Free Audio &amp; PDF Books | Anwaar Digital">
<meta property="og:description" content="Free Islamic books in Urdu — listen to audio books or read and download PDF books. All books link to their original sources with full credit.">
<meta property="og:url" content="https://anwaardigital.com/books.html">
<meta property="og:site_name" content="Anwaar Digital">
<meta property="og:image" content="https://anwaardigital.com/anwaar-icon-512.png">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="Islamic Books — Free Audio &amp; PDF Books | Anwaar Digital">
<meta name="twitter:description" content="Free Islamic books in Urdu — listen to audio books or read and download PDF books.">
{BOOK_CSS}
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
<script type="application/ld+json">
{faq_ld(BOOKS_FAQ)}
</script>
</head>
<body>
{nav}
<main>
<div class="books-wrap">
  <h1>Islamic Books — Free Audio &amp; PDF Books</h1>
  <p>Welcome to the Books section of Anwaar Digital. Here you will find free Islamic books in Urdu, in two easy forms: <strong>audio books</strong> you can listen to, and <strong>PDF books</strong> you can read online or download. The collection covers the Holy Quran with Urdu translation and tafsir, Hadith collections, Hanafi Fiqh and Fatawa, Aqaid, Seerat-un-Nabi, Islamic history, the works of Barelvi Ulama, Tasawwuf, duas, and books for children.</p>
  <p>Every book links to its original source — we do not host any book ourselves. Just pick a book, tap Listen or Read, and you will be taken to the original page where the book is shared, with full credit to its author and publisher.</p>
  <div class="books-grid">
    <div class="book-card">
      <h2 style="margin:0 0 .4rem">Audio Books</h2>
      <p>{audio_n} books. Listen to Quran tilawat with Urdu tarjuma, Hadith dars, Seerat, bayanat and naats, in Urdu.</p>
      <a class="btn btn-gold book-btn" href="books/audio-books.html">Browse Audio Books</a>
    </div>
    <div class="book-card">
      <h2 style="margin:0 0 .4rem">PDF Books</h2>
      <p>{pdf_n} books. Read and download Urdu PDF books: Kanz-ul-Iman, Sahih Bukhari, Bahar-e-Shariat, Fatawa Razawiyya and more.</p>
      <a class="btn btn-gold book-btn" href="books/pdf-books.html">Browse PDF Books</a>
    </div>
    <div class="book-card">
      <h2 style="margin:0 0 .4rem">Hindi PDF Books</h2>
      <p>11 books. Free Islamic PDF books in Hindi, starting with Hazrat Ali (رضی اللہ عنہ) ki shan par books, Kanzul Iman Hindi and more.</p>
      <a class="btn btn-gold book-btn" href="books/hindi-pdf-books.html">Browse Hindi PDF Books</a>
    </div>
  </div>
  <h2>Browse by category</h2>
  <ul class="cat-list">
{cat_items}
  </ul>
  <p>Use the search box and category filter on the Audio Books and PDF Books pages to find a book by its title or author.</p>
  <div class="credit-note"><strong>Credit and sources:</strong> {CREDIT_TEXT}</div>
  <p>The collection now has 375 audio books and 483 PDF books, including a Hindi PDF Books section, every link checked and verified.</p>
{faq_html(BOOKS_FAQ)}</div>
</main>
{FOOTER.replace("{P}", pfx)}
</body>
</html>
"""


def main():
    entries = parse_verified(MASTER)
    for kind in ("audio", "pdf"):
        per_section = {}
        for e in entries[kind]:
            per_section[e["section"]] = per_section.get(e["section"], 0) + 1
        print(kind, "total:", len(entries[kind]), "per section:", per_section)
        expected = 375 if kind == "audio" else 483
        assert len(entries[kind]) == expected, f"{kind} count != {expected}"
        assert not any("TBD" in e["url"] for e in entries[kind]), f"{kind} has TBD url"

    audio = entries["audio"]
    # Muntakhab Ahadith must be entry #1 on the audio page
    m = [e for e in audio if e["url"] == "https://www.alhudapk.com/audio/category-2/al-hadith/muntakhab-ahadith.html"]
    if len(m) == 1:
        audio = [m[0]] + [e for e in audio if e is not m[0]]
    # keep section order otherwise: quran, hadith(2..10), fiqh-aqaid, seerat, barelvi
    pdf = entries["pdf"]

    (ROOT / "books.html").write_text(landing_page(len(audio), len(pdf)), encoding="utf-8")
    (ROOT / "books" / "audio-books.html").write_text(
        listing_page("audio", audio,
                     "Free Islamic Audio Books in Urdu — Listen Online | Anwaar Digital",
                     "Listen to free Islamic audio books in Urdu — Quran tilawat with Urdu tarjuma, Hadith, Seerat, Fiqh and more. All audio links to the original source with full credit.",
                     "https://anwaardigital.com/books/audio-books.html", "Listen", "../"), encoding="utf-8")
    (ROOT / "books" / "pdf-books.html").write_text(
        listing_page("pdf", pdf,
                     "Free Islamic PDF Books in Urdu — Read & Download | Anwaar Digital",
                     "Read and download free Islamic PDF books in Urdu — Kanz-ul-Iman, Sahih Bukhari, Bahar-e-Shariat, Fatawa Razawiyya, Seerat and more. All books link to the original source with full credit.",
                     "https://anwaardigital.com/books/pdf-books.html", "Read / Download PDF", "../"), encoding="utf-8")
    hindi = [e for e in pdf if e["language"] == "Hindi"]
    assert len(hindi) == 11, f"hindi count {len(hindi)}"
    (ROOT / "books" / "hindi-pdf-books.html").write_text(
        listing_page("hindi", hindi,
                     "Hindi PDF Books — Free Islamic Books in Hindi | Anwaar Digital",
                     "Free Islamic PDF books in Hindi — Hazrat Ali ki shan par Faizane Moula Ali Mushkil Kusha, Karamate Shere Khuda, Tehqeeqe Imamat by Ala Hazrat, Kanzul Iman Hindi and more Sunni Hanafi Barelvi books. All books link to the original source with full credit.",
                     "https://anwaardigital.com/books/hindi-pdf-books.html", "Read / Download PDF", "../"), encoding="utf-8")
    print("WROTE books.html, books/audio-books.html, books/pdf-books.html, books/hindi-pdf-books.html")


if __name__ == "__main__":
    main()
