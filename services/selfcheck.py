"""Run only with --self-test, exclusively against synthetic data in a temporary folder."""
import asyncio,tempfile
from pathlib import Path
from database.store import Store
from services.work import execute
from core.scheduler import Scheduler
from services.brand import verify
from PySide6.QtGui import QImage
import polars as pl

async def check():
    verify()
    from services.brand import logo
    if QImage(str(logo)).width()!=1024:raise ValueError('品牌加载失败')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)/'中文工作区'
        s=Store(folder)
        try:
            file=folder/'合成数据.csv'
            pl.DataFrame({'号码':['01','01','02'],'价格':[20,20,10],'城市':['上海','上海','北京']}).write_csv(file)
            p=dict(id='',other='',key='号码',cols='',search='',offset=0,encoding='utf-8',sep='',map='',name='中文',size='',zip=False,format='csv',target='LOCAL',profiles=','.join(str(i) for i in range(55)),priority='',url='',dir=str(folder),paths=[file.as_uri()],rule='价格>=15,城市=上海',join='AND')
            for op,n in [('导入',3),('去重',2),('筛选',1)]:
                d=execute(s,op,p)
                if len(d['rows'])!=n:raise RuntimeError(op)
                p['id']=d['id']
            for fmt in ('csv','txt','xlsx','json','parquet'):
                p['format']=fmt
                target=Path(execute(s,'导出',p)['msg'])
                if not next(target.glob('*.'+fmt)).stat().st_size:raise RuntimeError(fmt)
            q=Scheduler(s,.01)
            q.add(p);q.start(50)
            while q.running:await asyncio.sleep(.01)
            if q.peak!=50 or s.stats()[3]!=55:raise RuntimeError('调度')
            if s.stats()[0]!=6:raise RuntimeError('数据库')
        finally:s.close()
