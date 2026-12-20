import sys,os,json,asyncio,threading,time,concurrent.futures
from pathlib import Path
import psutil
from PySide6.QtCore import QObject,Signal,Slot,QTimer,QLockFile,QStandardPaths,QUrl
from PySide6.QtGui import QGuiApplication,QIcon
from services.window_state import WindowState
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from services.brand import root,logo,seal,verify
from services.work import execute
from database.store import Store
from core.scheduler import Scheduler

commands={'新建模拟任务','新建读取任务','启动','暂停','取消全部','重试','模拟环境','检测','环境列表','环境详情','活动窗口'}
class Bridge(QObject):
    done=Signal(int,str)
    pulse=Signal(str,int)
    def __init__(self,path):
        super().__init__()
        self.path=path
        self.count=0
        self.loop=asyncio.new_event_loop()
        self.pool=concurrent.futures.ThreadPoolExecutor(1)
        self.thread=threading.Thread(target=self.loop.run_forever)
        self.thread.start()
        self.init=asyncio.run_coroutine_threadsafe(self.open(),self.loop)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.monitor)
        self.timer.start(800)
    async def open(self):
        self.state=Store(self.path)
        self.scheduler=Scheduler(self.state)
        self.scheduler.changed=lambda n:setattr(self,"count",n)
        self.control=asyncio.Lock()
        self.data=await self.loop.run_in_executor(self.pool,Store,self.path)
        self.state.sql("insert into logs(module,level) values('聚财Bot 启动','INFO')")
        if self.state.sql('select count(*) from batches').fetchone()[0]:
            backups=self.path/'backups'
            if not backups.exists() or time.time()-backups.stat().st_mtime>86400:
                await self.loop.run_in_executor(self.pool,self.data.backup)
    def monitor(self):
        self.pulse.emit(f'CPU  {psutil.cpu_percent()}%     内存  {psutil.virtual_memory().percent}%',self.count)
    @Slot(int,str,str)
    def submit(self,n,op,p):
        asyncio.run_coroutine_threadsafe(self.process(n,op,json.loads(p)),self.loop)
    async def process(self,n,op,p):
        try:
            await asyncio.wrap_future(self.init)
            if op in commands:
                async with self.control:
                    result=await self.scheduler.command(op,p)
                    if result is None:
                        result=execute(self.state,'队列',p)|{'view':'队列','msg':op+'完成'}
            else:result=await self.loop.run_in_executor(self.pool,execute,self.data,op,p)
            result.update(stats=self.state.stats())
            level='INFO'
        except Exception as e:
            level='ERROR'
            info=str(e) if type(e)==ValueError and str(e)[:1] and '\u4e00'<=str(e)[0]<='\u9fff' else type(e).__name__
            result={'msg':op+'失败 · '+info}
            if op in commands:result['online']=False
        if hasattr(self,'state'):self.state.sql('insert into logs(module,level) values(?,?)',(op,level))
        self.done.emit(n,json.dumps(result,default=str,ensure_ascii=False))
    async def finish(self):
        await asyncio.gather(*(t for t in asyncio.all_tasks() if t!=asyncio.current_task() and t.get_coro().__name__=='process'),return_exceptions=True)
        if hasattr(self,'scheduler'):await self.scheduler.cancel(True)
        if hasattr(self,'data'):await self.loop.run_in_executor(self.pool,self.data.close)
        if hasattr(self,'state'):self.state.close()
        await self.loop.shutdown_default_executor()
    def close(self):
        self.timer.stop()
        concurrent.futures.wait([self.init])
        try:asyncio.run_coroutine_threadsafe(self.finish(),self.loop).result()
        finally:
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join();self.pool.shutdown();self.loop.close()

def launch():
    if sys.platform=="win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JucaiBot.Desktop")
    app=QGuiApplication(sys.argv)
    app.setOrganizationName('聚财Bot测试' if '--smoke' in sys.argv else '聚财Bot')
    app.setApplicationName('聚财Bot')
    QQuickStyle.setStyle('Basic')
    path=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    path.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(path/'run.lock'))
    if not lock.tryLock(0):return 2
    brand=verify() if seal.exists() or getattr(sys,'frozen',False) else ''
    app.setWindowIcon(QIcon(str(root/"assets/icons/JucaiBot.ico")))
    bridge=Bridge(path)
    engine=QQmlApplicationEngine()
    engine.rootContext().setContextProperty('api',bridge)
    engine.rootContext().setContextProperty('brandUrl',brand)
    try:
        engine.load(QUrl.fromLocalFile(str(root/'ui/Main.qml')))
        if not engine.rootObjects():return 1
        window_state=WindowState(engine.rootObjects()[0])
        if '--smoke' in sys.argv:
            win=engine.rootObjects()[0]
            QTimer.singleShot(220,win.smokeTest)
            if os.getenv("BOT_CAPTURE"):QTimer.singleShot(320,lambda:win.grabWindow().save(os.environ["BOT_CAPTURE"]))
            for i in range(11):QTimer.singleShot(350+i*130,lambda i=i:win.jump(i))
            QTimer.singleShot(2200,app.quit)
        return app.exec()
    finally:bridge.close()

if __name__=='__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    if '--self-test' in sys.argv:
        try:
            from services.selfcheck import check
            asyncio.run(check())
        except Exception:
            import traceback,tempfile
            with tempfile.NamedTemporaryFile(mode='w',suffix='.log',prefix='bot-check-',delete=False,encoding='utf8') as f:traceback.print_exc(file=f)
            sys.exit(3)
        sys.argv.append('--smoke')
    sys.exit(launch())
