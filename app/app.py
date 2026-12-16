"""Локальный стенд. Редактирование только из командной строки."""
import argparse,sqlite3,re,html,csv,json,os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from functools import lru_cache
from contextlib import closing
ROOT=Path(__file__).resolve().parent
DB=ROOT/'state.sqlite'
def conn():
    return sqlite3.connect(DB,timeout=10)
def init():
    with closing(conn()) as c,c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS cards(id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL, title TEXT, info TEXT, active INTEGER DEFAULT 1,
            qr INTEGER DEFAULT 0, direct INTEGER DEFAULT 0);
        CREATE TRIGGER IF NOT EXISTS keep BEFORE DELETE ON cards
        BEGIN SELECT RAISE(ABORT,'reserved'); END;
        CREATE TRIGGER IF NOT EXISTS fixed BEFORE UPDATE OF id,key ON cards
        BEGIN SELECT RAISE(ABORT,'fixed'); END;
        CREATE TRIGGER IF NOT EXISTS retired BEFORE UPDATE OF active ON cards WHEN OLD.active=0
        BEGIN SELECT RAISE(ABORT,'retired'); END;
        """)
        if not c.execute('SELECT count(*) FROM cards').fetchone()[0]:
            with (ROOT/'catalog.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f,delimiter=';'))
            if [int(x['id']) for x in rows]!=list(range(1,73)): raise ValueError('Нужны номера 1–72')
            for r in rows:
                check(r['key'],r['title'],r['info'])
                c.execute('INSERT INTO cards(id,key,title,info) VALUES(?,?,?,?)',tuple(r[k] for k in ('id','key','title','info')))
def check(key,title,info):
    if not re.fullmatch('[a-z0-9-]{1,64}',key) or not title.strip() or not info.strip(): raise ValueError('Проверьте ключ, название и справку')
def rows():
    with closing(conn()) as c:return c.execute('SELECT id,key,title,info,active,qr,direct FROM cards ORDER BY id').fetchall()
def change(action,args):
    with closing(conn()) as c,c:
        if action=='add':
            check(*args)
            print(c.execute('INSERT INTO cards(key,title,info) VALUES(?,?,?)',args).lastrowid)
        else:
            n=int(args[0])
            if action=='edit':
                check('ok',*args[1:])
                cur=c.execute('UPDATE cards SET title=?,info=? WHERE id=? AND active=1',(*args[1:],n))
            else:cur=c.execute('UPDATE cards SET active=0 WHERE id=? AND active=1',(n,))
            if not cur.rowcount:raise ValueError('Нет активной карточки')
def photo(n):return ROOT/'images'/f'{n}.jpg'
def slug(t):return re.sub('[^a-z0-9]+','-',t.lower().translate(str.maketrans(dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя','a b v g d e e zh z i y k l m n o p r s t u f h ts ch sh sch - y - e yu ya'.split()))))).strip('-')[:80] or 'object'
from ui import card,catalog,error
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,status,data=b'',location=None,mime='text/html; charset=utf-8'):
        self.send_response(status)
        if location:self.send_header('Location',location)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; frame-ancestors 'none'")
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(data)
    def do_GET(self):
        url=urlsplit(self.path)
        folder=getattr(self.server,'qr_dir',ROOT.parent/'QR')
        if url.path in ('/','/codes'):
            return self.send(200,catalog(rows(),url,folder))
        qr=re.fullmatch(r'/qr/([1-9][0-9]{0,8})[.]svg',url.path)
        if qr or url.path=='/print.pdf':
            f=folder/'SVG'/f'{int(qr[1]):03}.svg' if qr else folder/'A4.pdf'
            if f.is_file():return self.send(200,f.read_bytes(),mime='image/svg+xml' if qr else 'application/pdf')
        m=re.fullmatch(r'/(o|card|img)/([1-9][0-9]{0,8})(/[a-z0-9-]+|\.jpg)?',url.path)
        if m:
            kind,num,tail=m.groups()
            n=int(num)
            with closing(conn()) as c,c:
                r=c.execute('SELECT title,info,active FROM cards WHERE id=?',(n,)).fetchone()
                if r:
                    t,i,a=r
                    if not a:return self.send(410,error(410))
                    path=f'/card/{n}/'+slug(t)
                    if kind=='o' and not tail:
                        src='qr' if url.query=='src=qr' else 'direct'
                        if self.command=='GET':c.execute(f'UPDATE cards SET {src}={src}+1 WHERE id=?',(n,))
                        return self.send(302,location=path)
                    if kind=='card' and tail!='.jpg':
                        if url.path!=path:return self.send(302,location=path)
                        return self.send(200,card(n,t,i,photo(n).exists()))
                    if kind=='img' and tail=='.jpg' and photo(n).exists():return self.send(200,photo(n).read_bytes(),mime='image/jpeg')
        self.send(404,error(404))
    do_HEAD=do_GET
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',nargs='?',default='serve',choices=['serve','edit','add','retire','stats'])
    p.add_argument('args',nargs='*')
    p.add_argument('--open',action='store_true')
    p.add_argument('--bind',default='127.0.0.1')
    p.add_argument('--port',default=8000,type=int)
    a=p.parse_args()
    init()
    if a.action=='serve':
        print(f'http://{a.bind}:{a.port}',flush=True)
        server=ThreadingHTTPServer((a.bind,a.port),Handler)
        if a.open:
            import webbrowser
            webbrowser.open(f"http://{a.bind}:{a.port}/")
        server.serve_forever()
    elif a.action=='stats':
        for n,k,t,i,s,q,d in rows():print(n,t,'QR',q,'direct',d,'active',s)
    else:change(a.action,a.args)
