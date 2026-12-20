import asyncio,shutil,threading,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import pytest
from playwright.async_api import async_playwright
from browser.adapter import BitBrowserAdapter,LocalExecutor
from core.scheduler import Scheduler
from database.store import Store

class Site(BaseHTTPRequestHandler):
    ws=None
    active=False
    def log_message(self,*args):pass
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type","text/html")
        self.end_headers()
        self.wfile.write(b'<title>CDP local test</title>')
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        data=None
        if self.path=='/browser/open':
            assert body['id']=='test'
            Site.active=True
            data={'ws':Site.ws}
        elif self.path=='/browser/close':Site.active=False
        elif self.path=='/browser/pids/all':data={'test':999} if Site.active else {}
        elif self.path=='/browser/list':
            assert body=={'page':0,'pageSize':100}
            data=[{'id':'test'}]
        elif self.path!='/health':self.send_error(404);return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(dict(success=True,data=data)).encode())

def test_mock_api_real_chromium(tmp_path):
    binary=shutil.which('chromium')
    if not binary:pytest.skip('测试用 Chromium 未安装')
    async def run():
        server=ThreadingHTTPServer(('127.0.0.1',0),Site)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        port=server.server_port
        store=Store(tmp_path)
        try:
            api=BitBrowserAdapter(port)
            await api.check()
            assert await api.profiles(0)==[{'id':'test'}]
            async with async_playwright() as pw:
                profile=tmp_path/'chromium'
                ctx=await pw.chromium.launch_persistent_context(str(profile),executable_path=binary,args=['--remote-debugging-port=0','--disable-background-networking'],headless=True)
                num,path=(profile/'DevToolsActivePort').read_text().splitlines()
                Site.ws='ws://127.0.0.1:'+num+path
                q=Scheduler(store)
                q.add(dict(profiles='test',target='LOCAL',port=port,url=f'http://127.0.0.1:{port}/',priority=1),True)
                q.start(1)
                await asyncio.gather(*q.running.values())
                row=store.sql('select * from tasks').fetchone()
                assert row['result']=='CDP local test',dict(row)
                assert not Site.active and not store.sql('select * from leases').fetchall()
                await ctx.close()
        finally:
            server.shutdown();server.server_close();store.close()
    asyncio.run(run())
