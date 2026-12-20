import re,json,io
from functools import lru_cache
from pathlib import Path
import polars as pl
import phonenumbers as pn

def read(path,p,preview=False):
    ext=path.suffix.lower()
    n=100 if preview else None
    if ext in ('.csv','.txt'):
        src=path if p['encoding']=='utf-8' else io.BytesIO(path.read_text('gb18030').encode())
        df=pl.read_csv(src,separator=p['sep'] or ('\t' if ext=='.txt' else ','),infer_schema=False,n_rows=n)
    elif ext=='.parquet':df=pl.read_parquet(path,n_rows=n)
    elif ext in ('.xlsx','.xls'):df=pl.read_excel(path,engine='calamine')
    elif ext=='.json':df=pl.read_json(path)
    else:raise ValueError('文件格式不支持')
    mapping=dict(i.split('=',1) for i in p['map'].split(',') if i)
    return (df.head(100) if preview else df).rename(mapping)

@lru_cache(120000)
def normalize(s,region):
    try:
        num=pn.parse(s,region)
        if pn.is_valid_number(num):return pn.format_number(num,pn.PhoneNumberFormat.E164)
    except pn.NumberParseException:pass
    return ''

def phones(df,key,region):
    raw=pl.col(key).cast(pl.String).fill_null('').str.strip_chars()
    df=df.with_columns(raw.map_elements(lambda s:normalize(s,region.upper()),return_dtype=pl.String).alias('标准号码'))
    num=pl.col('标准号码')
    return df.with_columns(
        pl.when(raw=='').then(pl.lit('空值')).when(num=='').then(pl.lit('格式无效')).when(num.is_duplicated()).then(pl.lit('重复')).otherwise(pl.lit('格式有效')).alias('格式'),
        pl.lit('待核验').alias('核验状态'))

def compare(a,b,key,cols,source):
    if not cols or key in cols or b[key].drop_nulls().is_duplicated().any():raise ValueError('请填写核对列，且参考键须唯一')
    clean=lambda k:pl.col(k).cast(pl.String).str.strip_chars().replace('',None)
    a=a.with_columns(clean(key))
    b=b.select(clean(key),*[clean(c).alias('参考_'+c) for c in cols],pl.lit(True).alias('_matched'))
    if set(a.columns)&(set(b.columns)-{key}):raise ValueError('参考列名冲突')
    d=a.join(b,on=key,how='left',validate='m:1')
    missing=pl.any_horizontal([clean(c).is_null()|pl.col('参考_'+c).is_null() for c in cols])
    diff=pl.any_horizontal([clean(c)!=pl.col('参考_'+c) for c in cols])
    return d.with_columns(pl.when(pl.col('_matched').is_null()).then(pl.lit('无匹配记录')).when(missing).then(pl.lit('字段缺失')).when(diff).then(pl.lit('差异')).otherwise(pl.lit('已核验')).alias('核验状态'),pl.lit(str(source)).alias('参考批次')).drop('_matched')

def filter_property(df,rule,join):
    numeric={'价格','房产价格','建筑面积','卧室数量','卫生间数量','建成年份'}
    allowed=numeric|{'房产类型','所在州','城市','邮编','房产状态','房产地址'}
    tests=[]
    for part in rule.split(','):
        match=re.fullmatch(r'([^<>=!]+)(>=|<=|!=|=|>|<)(.+)',part.strip())
        if not match:raise ValueError('条件格式错误')
        k,op,v=[x.strip() for x in match.groups()]
        if k not in allowed or not v:raise ValueError('仅支持指定房产字段')
        col=pl.col(k).cast(pl.String)
        if k in numeric:col,v=col.cast(pl.Float64,strict=False),float(v)
        tests.append({'=':col.eq,'!=':col.ne,'>=':col.ge,'<=':col.le,'>':col.gt,'<':col.lt}[op](pl.lit(v)))
    return df.filter((pl.all_horizontal if join=='AND' else pl.any_horizontal)(tests))
