"""Дополнительный замер в Chromium. См. инструкцию."""
import app,tempfile,threading,csv,statistics,os
from playwright.sync_api import sync_playwright
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    app.DB=Path(tmp)/'check.sqlite'
    app.init()
    s=app.ThreadingHTTPServer(('127.0.0.1',8000),app.Handler)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    b=pw.chromium.launch(executable_path=os.environ.get('BROWSER'))
    p=b.new_page(viewport={'width':410,'height':580},device_scale_factor=2)
    base='http://127.0.0.1:8000'
    p.goto(base)
    p.screenshot(path='catalog.png')
    with open('timings.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['run','id','status','load_ms'])
        for j in range(2):
            times=[]
            for i in range(1,73):
                r=p.goto(f'{base}/o/{i}?src=qr')
                assert r.status==200 and f'/card/{i}/' in r.url
                t=p.evaluate("performance.getEntriesByType('navigation')[0].loadEventEnd")
                times.append(t);w.writerow([j+1,i,r.status,round(t,2)])
                if i==1 and j==0:p.screenshot(path='card.png')
            print(b.version,j+1,statistics.median(times),sorted(times)[68],max(times))
    b.close();s.shutdown();s.server_close()
