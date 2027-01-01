"""Generate the static bilingual handbook, including one change history per library.
Edit content/{ru,en}/<package>.html for the guides and CHANGELOG.md for releases.
No third-party build dependency; paths also work under GitHub's /project/ prefix.
"""
import argparse
import html
import json
import posixpath
import re
from pathlib import Path

from changelog import BASE, CATEGORIES, RU, inline, parse

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
CONTENT = Path(__file__).parent / "content"
GUIDES = {"start": ("Установка", "Installation"), "demo": ("Демо", "Demos"), "build": ("Сборка и тесты", "Build and test")}
GROUPS = {"docx":"office","xlsx":"office","ui":"interface","notify":"interface","tray":"interface","clipboard":"system","gamepad":"system","updater":"system","sysinfo":"system","shortcut":"system","capture":"media","ipc":"system","display":"media","gdi":"media","geoip":"system"}
LABELS = {"office":("Документы","Documents"),"interface":("Интерфейс","Interface"),"system":("Система","System"),"media":("Графика","Graphics")}

def render_all(lang, sections, releases):
    ru = lang == "ru"
    t = lambda ru_text,en_text: ru_text if ru else en_text
    prefix = "" if ru else "en/"
    alternate = "en/" if ru else ""
    src = CONTENT / lang
    catalog = json.loads((src / "catalog.json").read_text(encoding="utf-8"))
    def route(path, target):
        return posixpath.relpath(target or ".", (prefix+path).rstrip("/") or ".") + "/"
    def page(path, caption, main, directory=False):
        home=route(path,prefix); assets=route(path,"assets"); local=route(path,alternate+path)
        index=home+"#packages"
        # Open the same library (and the same tab) when changing languages.
        head=''.join(f'<link rel="alternate" hreflang="{l}" href="{url}">' for l,url in ((lang,'./'),(t("en","ru"),local)))
        return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#0d0d0d"><meta name="description" content="{html.escape(caption,quote=True)} · Blood Libs"><title>{html.escape(caption)} · Blood Libs</title>{head}<link rel="icon" href="{assets}logo.svg" type="image/svg+xml"><link rel="stylesheet" href="{assets}site.css"><link rel="stylesheet" href="{assets}packages.css"><link rel="stylesheet" href="{assets}handbook.css"><script defer src="{assets}site.js"></script><script defer src="{assets}handbook.js"></script></head>
<body{' data-catalog' if directory else ''}><a class="skip" href="#main">{t("К содержанию","Skip to content")}</a><header id="top"><div class="wrap bar"><a class="brand" href="{home}"><img src="{assets}logo.svg" width="34" height="34" alt="">Blood Libs</a><nav aria-label="{t("Навигация","Main navigation")}"><a href="{index}">{t("Каталог","Catalog")}</a><a href="{home}gallery/">{t("Галерея","Gallery")}</a><a href="{home}changelog/" class="longnav">{t("Изменения","Changelog")}</a><a class="locale" lang="{t("en","ru")}" hreflang="{t("en","ru")}" href="{local}">{t("EN","RU")}</a></nav></div></header>
<main id="main" class="wrap">{main}</main><footer><div class="wrap foot"><b>Blood Libs</b><a href="{home}guide/start/">{t("Установка","Installation")}</a><a href="{home}benchmarks/">{t("Замеры","Benchmarks")}</a><a href="{BASE}">GitHub ↗</a></div></footer></body></html>
'''
    def package_version(name):
        return re.search(r'version\s*:\s*"([^"\n]+)"',(ROOT/("blood-"+name)/"package.blood").read_text(encoding="utf-8"))[1]
    def card(name,desc):
        i=list(catalog).index(name)+1
        asset=route("","assets")
        version=package_version(name)
        legacy_id = "bui" if name == "ui" else name
        return f'<a class="pkg" id="{legacy_id}" data-group="{GROUPS[name]}" data-name="{name}" href="packages/{name}/"><img width="30" height="30" alt="" src="{asset}packages/{name}.svg"><span><small>{i:02} / {t(*LABELS[GROUPS[name]])} · v{html.escape(version)}</small><b class="name">blood-{name}</b><span class="pkgdesc">{html.escape(desc)}</span></span><i aria-hidden="true">→</i></a>'
    filters=f'<label>{t("Найти библиотеку","Find a library")}<input type="search" id="search" autocomplete="off" placeholder="{t("Имя или описание","Name or description")}"></label><label>{t("Раздел","Category")}<select id="group"><option value="">{t("Все направления","All categories")}</option>'+''.join(f'<option value="{g}">{t(*labels)}</option>' for g,labels in LABELS.items())+'</select></label>'
    home=f'''<div class="bookhero"><div class="over">Native library collection / Blood</div><h1 class="wordmark"><span>Blood</span> <b>Libs</b></h1><p>{t("Выбери библиотеку, чтобы открыть инструкции, примеры кода и историю именно её версий.","Choose a library to open its guide, code examples and release history.")}</p><div class="actions"><a id="start" class="button" href="guide/start/">{t("Установка","Get started")} →</a><a id="demo" class="button light" href="guide/demo/">Blood Workbench ↗</a><a id="build" class="textlink" href="guide/build/">{t("Сборка и тесты","Build and test")} →</a></div></div>
<div class="cataloghead"><div><div class="over">Package index / 15</div><h2 id="library-list">{t("Библиотеки","Libraries")}</h2></div><div class="bookfilters" hidden>{filters}<output aria-live="polite" id="matches"></output></div></div>
<nav id="packages" aria-labelledby="library-list" class="registry bookgrid">{''.join(card(k,v) for k,v in catalog.items())}</nav><p id="nomatch" hidden>{t("Совпадений нет. Измени запрос или сбрось фильтр.","No matches. Change the search or clear the category.")}</p>'''
    yield DOCS/prefix/'index.html',page("",t("Каталог библиотек","Library catalog"),home,True)
    def crumb(path,label):
        return f'<nav class="crumb" aria-label="{t("Путь","Breadcrumb")}"><a href="{route(path,prefix)}#packages">← {t("Все библиотеки","All libraries")}</a><span aria-hidden="true"> / </span>{html.escape(label)}</nav>'
    def body(key,path):
        return (src/(key+".html")).read_text(encoding="utf-8").replace("<h2>","<h1>",1).replace("</h2>","</h1>",1).replace("{{assets}}",route(path,"assets").rstrip("/")).replace("{{home}}",route(path,prefix).rstrip("/"))
    def tabs(guide,history,is_history):
        def link(url, label, active):
            return f'<a href="{url}"'+(' aria-current="page"' if active else '')+'>'+label+'</a>'
        return '<nav class="booktabs" aria-label="'+t("Разделы пакета","Library sections")+'">'+link(guide,t("Руководство","Guide"),not is_history)+link(history,t("Что изменилось","Changes"),is_history)+'</nav>'
    for slug,desc in catalog.items():
        name="blood-"+slug;path=f"packages/{slug}/";hp=path+"changes/"
        extra=f' · <a href="{route(path,prefix)}gallery/">{t("Галерея UI","UI gallery")} ↗</a>' if slug=="ui" else ""
        version=package_version(slug)
        release_badge=f'<div class="booktools bookversion"><span>v{html.escape(version)}</span> · <a href="{BASE}/releases/tag/{name}-v{version}">{t("Текущий релиз","Current release")} ↗</a></div>'
        package_links=f'<div class="booktools"><a href="{BASE}/tree/main/{name}">GitHub / {name} ↗</a>{extra}</div>'
        yield DOCS/prefix/path/'index.html',page(path,name,crumb(path,name)+tabs("./","changes/",False)+release_badge+f'<div class="content bookcontent">{body(slug,path)}</div>'+package_links)
        entries=[]
        for section in sections:
            version=section["version"]
            if not version.startswith(name+"-v"):continue
            groups=[]
            for g in section["groups"]:
                title=CATEGORIES.get(g["title"],g["title"]) if ru else g["title"]
                bullets="".join('<li'+(' lang="en"' if ru and e not in RU else '')+'>'+inline(RU.get(e,e) if ru else e)+'</li>' for e in g["entries"])
                groups.append('<h3>'+html.escape(title)+'</h3><ul>'+bullets+'</ul>')
            entries.append(f'<article class="releasecard" id="{version}"><div><time>{section["date"] or ""}</time><h2>{version[len(name)+1:]}</h2><a href="{html.escape(releases[version],quote=True)}">GitHub ↗</a></div><div>{"".join(groups)}</div></article>')
        release_list="".join(entries) or f"<p>{t('Отдельные релизы пока не записаны.','No independent releases recorded yet.')}</p>"
        yield DOCS/prefix/hp/'index.html',page(hp,name+' / '+t("Изменения","Changes"),crumb(hp,name)+tabs("../","./",True)+f'<div class="bookheading"><div class="over">Package history</div><h1>{name}</h1><p>{t("Изменения только этой библиотеки.","Only releases of this library.")}</p></div>'+release_list)
    for key,labels in GUIDES.items():
        path=f"guide/{key}/";title=t(*labels)
        yield DOCS/prefix/path/'index.html',page(path,title,crumb(path,title)+'<div class="content bookcontent">'+body(key,path)+'</div>')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    sections,links=parse((ROOT/"CHANGELOG.md").read_text(encoding="utf-8"))
    for lang in ("ru","en"):
        for path,source in render_all(lang,sections,links):
            if args.check:
                if not path.is_file() or path.read_text(encoding="utf-8")!=source:
                    parser.error(f"{path.relative_to(ROOT)} is stale: run python scripts/docs/handbook.py")
            else:
                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(source.encode("utf-8"))
if __name__=="__main__":main()
