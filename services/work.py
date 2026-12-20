from core.data_engine import read,phones,compare,filter_property
from services.export_service import export
from pathlib import Path
from PySide6.QtCore import QUrl
import polars as pl
import json

def local(u):
    url=QUrl(u)
    if url.isLocalFile() and not url.host():return Path(url.toLocalFile())
    if '://' in u or u.startswith(('//',chr(92)*2)):raise ValueError('请使用本地文件')
    return Path(u)

def execute(s,op,p):
    i=p['id'];other=p['other'];k=p['key'];offset=p['offset']
    cols=[c.strip() for c in p['cols'].split(',') if c.strip()]
    result={'msg':op+'完成'}
    def grid(fields,rows,view=None):
        result.update(fields=fields,rows=[list(r) for r in rows])
        if view:result.update(view=view)
        return result
    def query(fields,sql,params=(),view=None):
        return grid(fields,s.sql(sql+' limit 100 offset ?',(*params,offset)),view)
    def show(n):
        result.update(id=str(n))
        return grid(*s.page(n),'浏览')
    search='%'+p['search']+'%'
    if op=='备份':result['msg']=str(s.backup());return result
    if op=='批次' or op=='统计':
        return query(['批次 ID','名称','行数','时间 UTC'],'select id,name,n,created from batches where hidden=0 and name like ? order by id desc',(search,))
    if op=='日志':return query(['时间 UTC','聚财Bot 操作','级别'],"select * from logs where time||module||level like ? order by rowid desc",(search,))
    if op=='导出历史':return query(['时间 UTC','保存目录','行数'],'select * from exports order by rowid desc')
    if op=='队列':return query(['任务 ID','模式','目标','环境','状态','优先级','开始 UTC','结束 UTC','重试','结果','错误'],"select task_id,task_type,execution_target,browser_profile_id,task_status,priority,started_at,finished_at,retry_count,result,error_message from tasks where task_id||task_status||browser_profile_id like ? order by task_id desc",(search,))
    if op=='删除批次':
        s.path(i);s.backup();s.sql('update batches set hidden=1 where id=?',(i,))
        return execute(s,'批次',p)|{'view':'批次','id':''}
    if op in ('导入','预览'):
        paths=[local(u) for u in p['paths']]
        if not paths:raise ValueError('请先选择文件')
        if op=='预览':
            df=read(paths[0],p,True)
            result['msg']='首个文件预览，确认映射后点击导入'
            return grid(df.columns,df.rows())
        ids=[s.save(read(f,p),f.name) for f in paths]
        result['msg']='已导入批次 '+str(ids)
        return show(ids[-1])
    if op in ('浏览','异常号码'):return grid(*s.page(i,offset,p['search'],op=='异常号码'))
    if op=='保存条件':
        s.sql('insert or replace into prefs values(?,?)',('filter',json.dumps([p['rule'],p['join']])))
        return result
    if op=='加载条件':
        row=s.sql("select v from prefs where k='filter'").fetchone()
        if row:result['rule'],result['join']=json.loads(row[0])
        return result
    if op in ('导出','导出日志'):
        df=s.load(i) if op=='导出' else pl.read_database('select * from logs',s.db)
        if cols and op=='导出':df=df.select(cols)
        dest=export(df,local(p['dir']) if p['dir'] else s.root/'exports',p)
        s.sql('insert into exports(path,n) values(?,?)',(str(dest),len(df)))
        return {'msg':str(dest)}
    df=s.load(i)
    if op=='清洗':df=df.with_columns(pl.col(pl.String).str.strip_chars().replace('',None))
    elif op=='去重':df=df.unique(subset=k or None,maintain_order=True)
    elif op=='合并':df=pl.concat([df,s.load(other)],how='diagonal_relaxed')
    elif op=='拆分':
        size=int(p['size'])
        if size<=0 or len(df)>size*500:raise ValueError('每次拆分为 1 至 500 批')
        for j,part in enumerate(df.iter_slices(size)):s.save(part,f'{i} 拆分 {j+1}')
        return execute(s,'批次',p)|{'view':'批次'}
    elif op=='号码分析':df=phones(df,k,p['region'])
    elif op=='标记':df=df.with_columns(pl.lit(p['tag']).alias('标签'))
    elif op=='核对':df=compare(df,s.load(other),k,cols,other)
    elif op=='筛选':df=filter_property(df,p['rule'],p['join'])
    elif op=='分组':
        d=df.group_by(k).len().sort('len',descending=True)
        return grid(d.columns,d.slice(offset,100).rows())
    else:raise ValueError('未知操作')
    result['msg']=f'{op}完成，共 {len(df)} 行'
    return show(s.save(df,op+' · '+i+(' + '+other if op in ('合并','核对') else '')))
