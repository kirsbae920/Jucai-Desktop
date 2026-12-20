"""Restore to a new directory, never replace a running database."""
from pathlib import Path
import shutil,sqlite3
import re
import polars as pl

def restore(source,target):
    source=Path(source).resolve()
    target=Path(target)
    db=sqlite3.connect((source/'state.sqlite').as_uri()+'?mode=ro',uri=True)
    try:
        if db.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('索引异常')
        files=list(db.execute('select file,n from batches'))
        for name,n in files:
            f=source/name
            if not re.fullmatch('[a-f0-9]{32}\\.parquet',name) or f.is_symlink() or pl.scan_parquet(f).select(pl.len()).collect().item()!=n:raise ValueError('数据文件异常')
        target.mkdir(exist_ok=False)
        for name,_ in files:shutil.copy2(source/name,target)
        dest=sqlite3.connect(target/'state.sqlite')
        db.backup(dest)
        dest.execute("update tasks set task_status='待确认' where task_status in ('等待','运行中')")
        dest.commit();dest.close()
    finally:db.close()

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source')
    parser.add_argument('target')
    args=parser.parse_args()
    restore(args.source,args.target)
