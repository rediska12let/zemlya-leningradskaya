import app,threading,tempfile,sqlite3,urllib.request,urllib.error,sys
from pathlib import Path
def run():
    app.init()
    server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:'+str(server.server_port)
    def get(path,status=200):
        try:r=urllib.request.urlopen(base+path,timeout=5)
        except urllib.error.HTTPError as e:r=e
        assert r.status==status and r.url.startswith(base+'/'),(r.status,path)
        return r.url[len(base):],r.read().decode()
    for i in range(1,73):
        url,body=get(f'/o/{i}?src=qr')
        assert url.startswith(f'/card/{i}/') and f'№ {i:02}' in body
    assert all(r[-2:]==(1,0) for r in app.rows())
    print('72/72 routes, QR counts OK')
    old=get('/o/1?next=https://example.org')[0]
    assert app.rows()[0][-2:]==(1,1)
    for x in ('0','01','73','abc','-1','1/extra'):get('/o/'+x,404)
    app.change('edit',['1','Новое имя','<script>'])
    new,body=get(old)
    assert new!="" and new!=old and new==get('/o/1')[0] and '&lt;script&gt;' in body
    app.change('retire',['1'])
    get('/o/1',410)
    for sql in ('DELETE FROM cards WHERE id=1','UPDATE cards SET id=100 WHERE id=1','UPDATE cards SET active=1 WHERE id=1'):
        try:
            with app.conn() as c:c.execute(sql)
        except sqlite3.IntegrityError:continue
        raise AssertionError(sql)
    app.change('add',['new-key','Новый объект','Тест'])
    get('/o/73')
    print('rename, source, external target ignored, escaping, 6 expected 404, 410, fixed IDs, #73 OK')
    server.shutdown();server.server_close()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        app.DB=Path(tmp)/'test.sqlite'
        run()
