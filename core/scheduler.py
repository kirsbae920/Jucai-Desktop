import asyncio,re
from browser.adapter import BitBrowserAdapter,LocalExecutor,WebExecutor,authorize

MAX_ACTIVE_WINDOWS=50
OPTIONS=(1,2,5,10,15,20,30,40,50)
class Scheduler:
    def __init__(self,s,delay=.5):
        self.sql=s.sql
        self.limit=5
        self.delay=delay
        self.pool=asyncio.Semaphore(MAX_ACTIVE_WINDOWS)
        self.running={}
        self.locks={}
        self.peak=0
        self.changed=lambda n:None
        self.paused=True
        self.sql("update tasks set task_status='待确认' where task_status='运行中'")
    def add(self,p,real=False):
        ids=[x.strip() for x in p['profiles'].split(',')]
        if len(ids)>1000 or not all(re.fullmatch(r'[\w-]{1,128}',x) for x in ids):raise ValueError('环境 ID 无效')
        if p['target'] not in ('LOCAL','WEB'):raise ValueError('目标无效')
        port=None
        if real:
            authorize(p['url'],p['target'])
            port=BitBrowserAdapter(p['port']).port
        priority=int(p['priority'] or 0)
        for i in ids:self.sql('insert into tasks(task_type,execution_target,browser_profile_id,target_url,priority,port) values(?,?,?,?,?,?)',('标题读取' if real else '模拟',p['target'],i,p['url'] if real else '',priority,port))
    def start(self,n):
        if n not in OPTIONS or n>MAX_ACTIVE_WINDOWS:raise ValueError('并发超限')
        self.limit=n;self.paused=False
        self.pump()
    def pump(self):
        if self.paused:return
        blocked={r[0] for r in self.sql('select profile from leases')}
        # Count uncertain windows against capacity even after a timeout or restart.
        used=set(self.running)|blocked
        for row in self.sql("select * from tasks where task_status='等待' order by priority desc,task_id"):
            if len(used)>=min(self.limit,MAX_ACTIVE_WINDOWS):break
            i=row['browser_profile_id']
            if i in used:continue
            used.add(i)
            self.sql("update tasks set task_status='运行中',started_at=current_timestamp where task_id=?",(row['task_id'],))
            task=asyncio.create_task(self.run(row))
            self.running[i]=task
            task.add_done_callback(lambda t,i=i:self.finished(i))
            self.peak=max(self.peak,len(self.running))
            self.changed(len(self.running))
    def finished(self,i):
        self.running.pop(i,None)
        self.locks.pop(i,None)
        self.changed(len(self.running))
        self.pump()
    async def real(self,row):
        api=BitBrowserAdapter(row['port']);i=row['browser_profile_id']
        live=await api.alive()
        if i in live or len(live)>=MAX_ACTIVE_WINDOWS:raise RuntimeError()
        self.sql('insert into leases values(?,?)',(i,api.port))
        data=await api.post('/browser/open',id=i)
        try:
            executor=LocalExecutor() if row['execution_target']=='LOCAL' else WebExecutor()
            return await asyncio.wait_for(executor.read(data['ws'],row['target_url']),50)
        finally:
            await api.close(i)
            self.sql('delete from leases where profile=?',(i,))
    async def run(self,row):
        i=row['browser_profile_id'];tid=row['task_id']
        status='完成';result='';error=''
        try:
            async with self.pool,self.locks.setdefault(i,asyncio.Lock()):
                if row['task_type']=='模拟':
                    await asyncio.sleep(self.delay);result='模拟完成，未访问网站'
                else:result=await self.real(row)
        except asyncio.CancelledError:status='已取消'
        except Exception as e:
            status='失败';error=type(e).__name__
        self.sql("update tasks set task_status=?,finished_at=current_timestamp,result=?,error_message=? where task_id=?",(status,result,error,tid))
        self.sql('insert into logs(module,level) values(?,?)',(f"任务 {tid} {row['execution_target']} {status}",'ERROR' if error else 'INFO'))
    async def cancel(self,exit_only=False):
        self.paused=True
        if not exit_only:self.sql("update tasks set task_status='已取消' where task_status in ('等待','待确认')")
        tasks=list(self.running.values())
        for t in tasks:t.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        self.sql("update tasks set task_status=? where task_status='运行中'",('待确认' if exit_only else '已取消',))
    async def command(self,op,p):
        if op in ('新建模拟任务','新建读取任务'):
            self.paused=True
            self.add(p,op=='新建读取任务')
        elif op=='启动':self.start(int(p['limit']))
        elif op=='暂停':self.paused=True
        elif op=='取消全部':await self.cancel()
        elif op=='重试':
            self.paused=True
            self.sql("update tasks set task_status='等待',retry_count=retry_count+1,error_message=null,finished_at=null where task_status in ('失败','待确认')")
        elif op=='模拟环境':return dict(fields=['模拟环境','连接状态'],rows=[[i,'模拟 · 未连接'] for i in p['profiles'].split(',')],msg='模拟模式')
        else:
            api=BitBrowserAdapter(p['port'])
            if op=='检测':
                await api.check()
                return dict(msg='健康检查通过',online=True)
            if op=='活动窗口':
                data=await api.alive()
                return dict(msg='已刷新',fields=['环境','进程 ID'],rows=list(data.items()),online=True)
            data=await (api.profiles(p['offset']//100) if op=='环境列表' else api.detail(p['profiles']))
            # No assumptions about undocumented list wrappers. Display only public identifiers.
            def items(obj):
                if isinstance(obj,dict):
                    if 'id' in obj:yield [str(obj['id']),str(obj.get('name',''))]
                    else:
                        for val in obj.values():yield from items(val)
                if isinstance(obj,list):
                    for val in obj:yield from items(val)
            return dict(fields=['ID','名称'],rows=list(items(data))[:100],msg='仅展示环境标识与名称',online=True)
