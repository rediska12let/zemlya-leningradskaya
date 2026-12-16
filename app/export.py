import re,ipaddress,csv,sys,shutil,tempfile
from pathlib import Path
from urllib.parse import urlsplit
import qrcode,fitz,zxingcpp
import app
mm=72/25.4
def validate(base):
    u=urlsplit(base)
    if not u.hostname or base!=f'{u.scheme}://{u.netloc}' or not re.fullmatch(r'[A-Za-z0-9.-]+(:[0-9]{1,5})?',u.netloc):raise ValueError('Нужен адрес без пути')
    if u.port==0:raise ValueError('port')
    if u.scheme=='http':
        ip=ipaddress.IPv4Address(u.hostname)
        if not any(ip in ipaddress.ip_network(x) for x in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','127.0.0.0/8']):raise ValueError('HTTP только для локальной сети')
    elif u.scheme!='https':raise ValueError('HTTPS')
def decode(p,dpi=150):
    pix=p.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY)
    from PIL import Image
    return sorted(x.text for x in zxingcpp.read_barcodes(Image.frombytes('L',(pix.width,pix.height),pix.samples)))
def export(base,dest):
    validate(base)
    app.init()
    cards=[r for r in app.rows() if r[4]]
    if not cards:raise ValueError('Нет карточек')
    dest=Path(dest)
    if dest.exists():raise FileExistsError('Укажите новую папку')
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out=Path(tmp)/'out'
        for folder in ('SVG','PDF'):(out/folder).mkdir(parents=True)
        sheet=fitz.open()
        urls=[]
        with (out/'registry.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f,delimiter=';');w.writerow(['id','key','title','url','image','SVG','PDF'])
            for j,(n,k,title,*_) in enumerate(cards):
                url=f'{base}/o/{n}?src=qr'
                urls.append(url)
                code=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q,border=4)
                code.add_data(url);code.make(fit=True)
                mat=code.get_matrix();size=len(mat)
                path=''.join(f'M{x} {y}h1v1h-1z' for y,row in enumerate(mat) for x,v in enumerate(row) if v)
                svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="35mm" height="35mm" viewBox="0 0 {size} {size}"><rect width="{size}" height="{size}" fill="white"/><path d="{path}"/></svg>'
                (out/f'SVG/{n:03}.svg').write_text(svg,encoding='utf8')
                src=fitz.open(stream=svg.encode(),filetype='svg')
                pdf=fitz.open(stream=src.convert_to_pdf(),filetype='pdf')
                file=out/f'PDF/{n:03}.pdf'
                pdf.save(file,deflate=True)
                if decode(src[0],300)!=[url] or decode(fitz.open(file)[0],300)!=[url]:raise ValueError(n)
                if j%12==0:
                    p=sheet.new_page(width=210*mm,height=297*mm)
                    p.insert_text((16*mm,16*mm),f'QR   /   TEST PRINT     {j//12+1:02}      {base}',fontsize=11)
                    p.insert_text((16*mm,285*mm),'Print at 100%     /     35 mm     /     Check the destination before use',fontsize=10)
                x=(27.5+60*(j%3))*mm;y=(29+63*((j%12)//3))*mm
                p.show_pdf_page(fitz.Rect(x,y,x+35*mm,y+35*mm),pdf,0)
                p.insert_textbox(fitz.Rect(x,y+37*mm,x+35*mm,y+44*mm),f'/o/{n}',fontsize=12,align=1)
                w.writerow([n,k,("'"+title if title[0] in '=+-@' else title),url,app.photo(n).exists(),'OK','OK'])
        sheet.save(out/'A4.pdf',deflate=True,garbage=4)
        for j,p in enumerate(fitz.open(out/'A4.pdf')):
            if decode(p)!=sorted(urls[j*12:j*12+12]):raise ValueError('A4 '+str(j+1))
        shutil.move(out,dest)
        print('SVG, PDF, A4 OK:',len(cards),dest)
if __name__=='__main__':export(sys.argv[1],sys.argv[2])
