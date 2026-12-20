import os,subprocess,sys,asyncio,time,zipfile,json,shutil,hashlib
from pathlib import Path
import pytest,polars as pl
from database.store import Store
from services.work import execute
from core.scheduler import Scheduler
from core.data_engine import filter_property,compare,phones,read
from services.brand import verify,logo,seal
from services.export_service import export
from browser.adapter import authorize

def params(**kw):
    return dict(dict(id='',other='',key='号码',cols='',search='',offset=0,encoding='utf-8',sep='',map='',name='中文',size='',zip=False,format='csv',target='LOCAL',profiles='a',priority='',url=''),**kw)

def test_scale(tmp_path):
    s=Store(tmp_path/'工作区')
    path=tmp_path/'源数据.csv'
    df=pl.DataFrame({'号码':[str(i%80000) for i in range(100000)],'价格':range(100000),'城市':['苏州','南京']*50000})
    df.write_csv(path)
    p=params(paths=[path.as_uri()],rule='价格>=50000,城市=苏州',join='AND',dir=str(tmp_path))
    def run(op):
        t=time.perf_counter()
        d=execute(s,op,p)
        print(op,round(time.perf_counter()-t,4),'秒')
        return d
    p['id']=run('导入')['id']
    assert s.stats()[0]==100000
    p['offset']=99900
    assert len(run('浏览')['rows'])==100
    p['offset']=0
    assert len(s.load(run('去重')['id']))==80000
    assert len(s.load(run('筛选')['id']))==25000
    p['search']='苏州'
    assert len(run('浏览')['rows'])==100
    p.update(search='',size='50000')
    run('拆分')
    p.update(id='4',other='5')
    assert s.load(run('合并')['id']).equals(s.load(1))
    p.update(id='1',size='')
    assert len(pl.read_csv(next(Path(run('导出')['msg']).glob('*.csv'))))==100000
    copy=s.backup()
    s.close()
    recovered=Store(copy)
    assert len(recovered.load(1))==100000
    recovered.close()

@pytest.mark.parametrize('fmt',['csv','txt','json','xlsx','parquet'])
def test_export(tmp_path,fmt):
    df=pl.DataFrame({'号码':['012','456','123']})
    p=params(format=fmt,size='2')
    path=export(df,tmp_path,p)
    assert sum(len(read(f,p)) for f in path.iterdir())==3
    p.update(zip=True)
    with zipfile.ZipFile(next(export(df,tmp_path,p).glob('*.zip'))) as z:assert len(z.namelist())==2

def test_rules():
    d=pl.DataFrame({'号码':['+14155552671','4155552671','','xx'],'年龄':[23,23,34,55]})
    assert phones(d,'号码','US')['格式'].to_list()==['重复','重复','空值','格式无效']
    assert compare(d,d.head(2),'号码',['年龄'],1)['核验状态'].to_list()==['已核验']*2+['无匹配记录']*2
    with pytest.raises(ValueError):filter_property(d,'年龄>20','AND')
    for u in ('file:///etc','https://user:pass@site.com','https://localhost','https://example.org/?token=123'):
        with pytest.raises(ValueError):authorize(u,'WEB')

@pytest.mark.parametrize('n',[1,2,5,10,15,20,30,40,50])
def test_queue(tmp_path,n):
    async def run():
        s=Store(tmp_path)
        q=Scheduler(s,.004)
        with pytest.raises(ValueError):q.start(1000)
        q.add(params(profiles=','.join(map(str,range(65)))))
        q.add(params(profiles='1,1,1',priority='2',target='WEB'))
        q.start(n)
        while q.running:await asyncio.sleep(.002)
        assert q.peak==n and s.stats()[3]==68
        q.add(params(profiles='a,a,b,b'))
        q.start(n);q.paused=True
        await asyncio.sleep(.02)
        assert s.stats()[2]>0
        q.start(n)
        await q.cancel()
        await asyncio.sleep(.002)
        assert not q.running and not s.sql("select * from tasks where task_status='运行中'").fetchall()
        s.close()
    asyncio.run(run())

def test_ui(tmp_path):
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',XDG_DATA_HOME=str(tmp_path),XDG_CONFIG_HOME=str(tmp_path))
    for _ in range(2):
        r=subprocess.run([sys.executable,'main.py','--smoke'],env=env,capture_output=True,timeout=20)
        assert r.returncode==0 and not r.stderr,r.stderr

def test_logo():
    if not logo.exists() or not seal.exists():pytest.skip('原图或校验记录缺失')
    assert verify()==logo.as_uri()

def test_hash_reject(tmp_path):
    f=tmp_path/'invalid'
    f.write_bytes(b'RIFF1234WEBP')
    sig=tmp_path/'seal'
    sig.write_text('0'*64)
    with pytest.raises(ValueError):verify(f,sig)

def test_restore(tmp_path):
    from services.recovery import restore
    s=Store(tmp_path/'old')
    s.save(pl.DataFrame({'城市':['深圳']}),'测试')
    Scheduler(s).add(params())
    folder=s.backup()
    s.close()
    restore(folder,tmp_path/'new')
    r=Store(tmp_path/'new')
    assert r.load(1)['城市'][0]=='深圳'
    assert r.sql('select task_status from tasks').fetchone()[0]=='待确认'
    r.close()
    with pytest.raises(FileExistsError):restore(folder,tmp_path/'new')

def test_failure_retry(tmp_path):
    async def run():
        s=Store(tmp_path)
        q=Scheduler(s)
        async def fail(row):raise TimeoutError()
        q.real=fail
        q.add(params(url='http://localhost/',port='1234'),True)
        q.start(5)
        await asyncio.gather(*q.running.values())
        assert s.stats()[4]==1
        await q.command('重试',{})
        assert s.stats()[2]==1 and q.paused
        assert s.sql('select retry_count from tasks').fetchone()[0]==1
        s.close()
    asyncio.run(run())

def test_lease(tmp_path):
    async def run():
        s=Store(tmp_path)
        q=Scheduler(s)
        s.db.executemany("insert into leases values(?,1)",[(str(i),) for i in range(49)])
        q.add(params(profiles='abc,def,ghi'))
        q.start(50)
        assert len(q.running)==1
        await q.cancel()
        s.close()
    asyncio.run(run())

def test_ui_data(tmp_path):
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',XDG_DATA_HOME=str(tmp_path),XDG_CONFIG_HOME=str(tmp_path))
    test="""
import main,sys,os
from pathlib import Path
import polars as pl
from PySide6.QtCore import QTimer
f=Path(os.environ['XDG_DATA_HOME'])/'中文.csv'
pl.DataFrame({'号码':['1','2'],'城市':['北京','上海']}).write_csv(f)
base=main.QQmlApplicationEngine
class TestEngine(base):
    def load(self,url):
        super().load(url)
        w=self.rootObjects()[0]
        w.smokeTest()
        w.jump(1)
        w.setProperty('paths',[f.as_uri()])
        w.run('导入',False)
        def check():
            v=w.property('rows')
            if hasattr(v,'toVariant'):v=v.toVariant()
            print(w.property('msg'),v)
            main.QGuiApplication.exit(0 if v==[['1','北京'],['2','上海']] else 4)
        QTimer.singleShot(1250,check)
main.QQmlApplicationEngine=TestEngine
sys.exit(main.launch())
"""
    r=subprocess.run([sys.executable,'-c',test],env=env,capture_output=True,timeout=15)
    assert r.returncode==0 and not r.stderr,(r.stdout,r.stderr)
