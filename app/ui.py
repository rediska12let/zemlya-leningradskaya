from html import escape
from pathlib import Path
from functools import lru_cache
from urllib.parse import parse_qs,quote

css=Path(__file__).with_name('style.css').read_text(encoding='utf8')
demo='. Учебная подборка. Состав и номера уточняются у команды проекта.'

def page(content,tab='catalog'):
    links=''.join(f'<a href="{path}"'+(' aria-current="page"' if tab==key else '')+f'>{label}</a>'
        for key,path,label in [('catalog','/','Каталог'),('codes','/codes','QR-коды')])
    return (f'<!doctype html><html lang="ru"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Земля Ленинградская</title><style>{css}</style>'
            '<header><a href="/" class="brand">Земля Ленинградская</a>'
            f'<nav>{links}</nav></header><main>{content}</main>'
            '<footer>Учебное издание игры-лото «Земля Ленинградская»</footer></html>').encode()

def catalog(rows,url,folder):
    codes=url.path=='/codes'
    params=parse_qs(url.query)
    q=params.get('q',[''])[0].strip()[:100]
    city=params.get('place',[''])[0]
    term=q.casefold().replace('ё','е')
    links=[]
    places=set()
    for n,k,t,i,a,*_ in rows:
        if not a:continue
        place=i.removesuffix(demo) if i.endswith(demo) else ''
        if place:places.add(place)
        if city and city!=place:continue
        if term and not (int(term)==n if term.isdecimal() else term in (t+' '+place).casefold().replace('ё','е')):continue
        if codes:
            if (folder/'SVG'/f'{n:03}.svg').is_file():
                links.append(f'<a class="sheet" href="/qr/{n}.svg" download><img alt="Код {n}" src="/qr/{n}.svg"><strong>№ {n:02}. {escape(t)}</strong><span>Скачать SVG</span></a>')
        else:
            links.append(f'<a class="entry" href="/o/{n}"><b>{n:02}</b><strong>{escape(t)}</strong><span>{escape(place)}</span></a>')
    title='QR-коды для печати' if codes else 'Каталог объектов'
    opts=''.join(f'<option{" selected" if city==x else ""}>{escape(x)}</option>' for x in sorted(places))
    form=f'''<form><input aria-label="Поиск" type="search" name="q" maxlength="100" placeholder="Название или номер карточки" value="{escape(q)}">
    <select name="place" aria-label="Выбор места"><option value="">Все города и районы</option>{opts}</select><button>Найти</button></form>'''
    clear=f'<a href="{url.path}">Сбросить поиск</a>' if q or city else ''
    hint=''
    if codes:
        msg='Для проверки на этом компьютере. Для телефона запустите PHONE.bat.' if folder.name=='QR' else 'Для телефона в одной сети с компьютером.'
        hint=f'<aside>{msg} <a href="/print.pdf">Скачать все листы A4 (PDF)</a></aside>'
    headings='' if codes else '<div class="entry labels"><span>№</span><span>Название</span><span>Место</span></div>'
    result=headings+'<section class="'+('sheets' if codes else 'list')+'">'+''.join(links)+'</section>' if links else '<p>Ничего не найдено. Проверьте номер или выберите другой район.</p>'
    return page(f'<div class="heading"><h1>{title}</h1><h2>Найдено: {len(links)}</h2></div>'+form+clear+hint+result,'codes' if codes else 'catalog')

@lru_cache(maxsize=256)
def card(n,title,info,image):
    visual=f'<img src="/img/{n}.jpg" alt="{escape(title)}">' if image else ''
    if info.endswith(demo):
        town=info.removesuffix(demo)
        body=f'<dt>Место</dt><dd><a href="/?place={quote(town)}">{escape(town)}</a></dd>'
    else:
        body=f'<dt>Справка</dt><dd>{escape(info)}</dd>'
    return page(f'''<article><a href="/">Вернуться в каталог</a><div class="record">Карточка № {n:02}</div>
    <h1>{escape(title)}</h1>{visual}<dl>{body}<dt>Постоянный адрес</dt><dd><code>/o/{n}</code></dd></dl>
    <a class="print" href="/codes?q={n}">Открыть QR-код</a></article>''')

def error(status):
    title,msg=('Карточка не найдена','Проверьте номер или найдите объект по названию.') if status==404 else ('Карточка в архиве','Объект снят с публикации. Его номер сохранён.')
    return page(f'<article><div class="record">Ошибка {status}</div><h1>{title}</h1><p>{msg}</p><a class="print" href="/">Вернуться в каталог</a></article>')
