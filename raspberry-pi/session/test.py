import asyncio, json, ssl, runpy, os
from tornado import web, websocket, httpclient
import importlib.util
spec=importlib.util.spec_from_file_location('svc','session.py')
svc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(svc)
svc.API='http://127.0.0.1:17891'
svc.WS='ws://127.0.0.1:17891/websocket'
class Moon(web.RequestHandler):
    def get(self):
        assert not self.request.headers.get('Cookie')
        self.write(self.request.headers.get('Authorization','none'))
    def post(self):
        if self.request.path=='/access/login':
            if json.loads(self.request.body)['password']!='local-test':
                raise web.HTTPError(401)
            self.write({'result':{'token':'test','refresh_token':'refresh'}})
        else:
            assert json.loads(self.request.body)['refresh_token']=='refresh'
            self.write({'result':{'token':'renewed'}})
class Socket(websocket.WebSocketHandler):
    def on_message(self,msg):
        self.write_message(self.request.headers.get('Authorization','none'))
async def main():
    web.Application([(r'/websocket',Socket),(r'/.*',Moon)]).listen(17891,'127.0.0.1')
    task=asyncio.create_task(svc.run(os.path.abspath('test.sock')))
    await asyncio.sleep(.2)
    ctx=ssl.create_default_context(cafile='test.pem')
    # Resolve only the test hostname to the loopback test site.
    import socket
    orig=socket.getaddrinfo
    def resolve(host,*args,**kwargs):
        return orig('127.0.0.1' if host=='printer.test' else host,*args,**kwargs)
    socket.getaddrinfo=resolve
    host='printer.test:18444'
    origin='https://'+host
    client=httpclient.AsyncHTTPClient()
    async def req(path,status,cookie='',body=None,site=origin):
        r=await client.fetch(origin+path,raise_error=False,ssl_options=ctx,method='POST' if body is not None else 'GET',body=body,headers={'Origin':site,'Cookie':cookie,'Content-Type':'application/x-www-form-urlencoded'},follow_redirects=False)
        print(path,r.code,flush=True)
        assert r.code==status,(r.code,r.body[:120])
        return r
    await req('/',303)
    page=await req('/signin',200)
    assert page.headers['Referrer-Policy']=='same-origin'
    await req('/signin',403,body='test',site='null')
    await req('/printer/info',401)
    await req('/_session',404)
    await req('/signin',403,body='test',site='https://other.invalid')
    await req('/signin',401,body='username=test&password=no')
    r=await req('/signin',303,body='username=test&password=local-test')
    c=r.headers['Set-Cookie']
    assert all(x in c.lower() for x in ('secure','httponly','samesite=strict','path=/'))
    c=c.split(';')[0]
    assert b'Mainsail' in (await req('/',200,c)).body
    assert (await req('/printer/info',200,c)).body==b'Bearer test'
    next(iter(svc.sessions.values())).renew=0
    assert (await req('/printer/info',200,c)).body==b'Bearer renewed'
    ws=await websocket.websocket_connect(httpclient.HTTPRequest('wss://'+host+'/websocket',headers={'Origin':origin,'Cookie':c},ssl_options=ctx))
    await ws.write_message('hello')
    assert await asyncio.wait_for(ws.read_message(),3)=='Bearer renewed'
    await req('/signout',303,c,body='')
    assert await asyncio.wait_for(ws.read_message(),3) is None
    await req('/printer/info',401,c)
    print('PASS: redirect, form, CSRF, cookie, dashboard, headers, refresh, WSS, logout, rejection')
asyncio.run(main())
