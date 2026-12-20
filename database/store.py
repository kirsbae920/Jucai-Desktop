import sqlite3,uuid,datetime,shutil,json
from pathlib import Path
import duckdb,polars as pl

class Store:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.root/'state.sqlite',timeout=15,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.sql=self.db.execute
        self.sql('pragma journal_mode=WAL')
        if self.sql('pragma quick_check').fetchone()[0]!='ok':raise RuntimeError('数据库异常')
        if not self.sql('pragma user_version').fetchone()[0]:
            self.db.executescript("""
            begin;
            create table batches(id integer primary key autoincrement,name text,n integer,file text,created default current_timestamp,hidden integer default 0);
            create table logs(time default current_timestamp,module text,level text);
            create index logtime on logs(time);
            create table exports(time default current_timestamp,path text,n int);
            create table prefs(k text primary key,v text);
            create table tasks(task_id integer primary key autoincrement,task_type text,execution_target text,browser_profile_id text,target_url text,task_status text default '等待',priority int,created_at default current_timestamp,started_at,finished_at,retry_count int default 0,result text,error_message text,port int);
            create index queue on tasks(task_status,priority desc,task_id);
            create table leases(profile text primary key,port int);
            pragma user_version=1;
            commit;
            """)
        self.duck=duckdb.connect(config={'threads':4})
    def close(self):
        self.duck.close()
        self.db.close()
    def backup(self):
        folder=self.root/'backups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        folder.mkdir(parents=True)
        with sqlite3.connect(folder/'state.sqlite') as dst:self.db.backup(dst)
        dst.close()
        for row in self.sql('select file from batches'):
            shutil.copy2(self.root/row[0],folder)
        return folder
    def save(self,df,name):
        path=self.root/(uuid.uuid4().hex+'.parquet')
        df.write_parquet(path)
        return self.sql('insert into batches(name,n,file) values(?,?,?)',(name,len(df),path.name)).lastrowid
    def path(self,i):
        row=self.sql('select file from batches where id=? and hidden=0',(i,)).fetchone()
        if not row:raise ValueError('请选择有效批次')
        return self.root/row[0]
    def load(self,i):return pl.read_parquet(self.path(i))
    def page(self,i,offset=0,search='',bad=False):
        rel=self.duck.read_parquet(str(self.path(i)))
        if bad:rel=rel.filter("格式 in ('空值','重复','格式无效')")
        if search:
            names=['"'+c.replace('"','""')+'"' for c in rel.columns]
            rel=self.duck.execute("select * from rel where contains(concat_ws(' ', "+','.join(names)+"),?) limit 100 offset ?",[search,offset])
            return [c[0] for c in rel.description],rel.fetchall()
        return rel.columns,rel.limit(100,offset).fetchall()
    def stats(self):
        return list(self.sql('select coalesce(sum(n),0),count(*) from batches where hidden=0').fetchone())+[self.sql('select count(*) from tasks where task_status=?',(s,)).fetchone()[0] for s in ('等待','完成','失败')]+[0,5,self.sql('select count(*) from exports').fetchone()[0]]
