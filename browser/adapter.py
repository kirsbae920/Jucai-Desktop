import asyncio,json,http.client,re
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

class BitBrowserAdapter:
    def __init__(self,port):
        if not str(port).isdigit() or not 1<=int(port)<=65535:raise ValueError('请填写 BitBrowser 本机 API 端口')
        self.port=int(port)
    def _post(self,path,data):
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=15)
        try:
            conn.request('POST',path,json.dumps(data),{'Content-Type':'application/json'})
            resp=conn.getresponse()
            if resp.status!=200:raise ConnectionError()
            result=json.loads(resp.read(4194304))
            if result.get('success') is not True:raise ConnectionError()
            return result.get('data')
        finally:conn.close()
    async def post(self,path,**data):return await asyncio.to_thread(self._post,path,data)
    async def check(self):await self.post('/health')
    async def profiles(self,page):return await self.post('/browser/list',page=page,pageSize=100)
    async def detail(self,i):return await self.post('/browser/detail',id=i)
    async def alive(self):
        data=await self.post('/browser/pids/all')
        if not isinstance(data,dict):raise ConnectionError()
        return data
    async def close(self,i):
        await self.post('/browser/close',id=i)
        for _ in range(8):
            if i not in await self.alive():return
            await asyncio.sleep(.5)
        raise ConnectionError()

def authorize(url,target):
    u=urlsplit(url)
    if not u.hostname or u.username is not None or u.query or u.fragment or chr(92) in url or any(c.isspace() for c in url):
        raise ValueError('请使用不含凭据、参数或片段的授权网址')
    local=u.hostname in ('localhost','127.0.0.1','::1')
    if local!=(target=='LOCAL') or u.scheme not in (('http','https') if local else ('https',)):
        raise ValueError('LOCAL 仅限回环地址，WEB 仅限授权 HTTPS')
    return u

class BrowserExecutor:
    async def read(self,ws,url):
        if not re.fullmatch(r'ws://127\.0\.0\.1:[0-9]+/devtools/browser/[\w-]+',ws):raise ConnectionError()
        authorize(url,self.target)
        async with async_playwright() as driver:
            browser=await driver.chromium.connect_over_cdp(ws,timeout=10000)
            page=await browser.contexts[0].new_page()
            try:
                async def gate(route):
                    req=route.request
                    if req.url.rstrip('/')==url.rstrip('/') and req.method=='GET' and req.resource_type=='document' and not req.redirected_from:
                        await route.continue_()
                    else:await route.abort()
                await page.route('**/*',gate)
                response=await page.goto(url,wait_until='domcontentloaded',timeout=20000)
                if not response or not response.ok or page.url.rstrip('/')!=url.rstrip('/'):raise ConnectionError()
                return (await page.title())[:256]
            finally:await page.close()

class LocalExecutor(BrowserExecutor):target='LOCAL'
class WebExecutor(BrowserExecutor):target='WEB'
