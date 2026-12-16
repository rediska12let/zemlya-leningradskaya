import socket,ipaddress,webbrowser,app,export,time
if __name__=='__main__':
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',80))
            guess=s.getsockname()[0]
    except OSError: guess=''
    addr=input('LAN IPv4 ['+guess+']: ').strip() or guess
    base='http://'+str(ipaddress.IPv4Address(addr))+':8000'
    export.validate(base)
    server=app.ThreadingHTTPServer((addr,8000),app.Handler)
    dest=app.ROOT/('LAN-'+time.strftime('%Y%m%d-%H%M%S'))
    print(base,flush=True)
    export.export(base,dest)
    server.qr_dir=dest
    webbrowser.open((dest/'A4.pdf').as_uri())
    print('Ctrl+C to stop',flush=True)
    server.serve_forever()
