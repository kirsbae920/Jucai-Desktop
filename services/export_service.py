import re,zipfile,tempfile,shutil
from pathlib import Path
import xlsxwriter
import polars as pl

def export(df,dest,p):
    name=p['name'] or '聚财Bot'
    if not re.fullmatch(r'[\w -]{1,90}',name):raise ValueError('文件名只允许文字、数字、空格、横线与下划线')
    ext=p['format']
    if ext not in ('csv','json','txt','xlsx','parquet'):raise ValueError('格式不支持')
    n=int(p['size'] or 0) or max(len(df),1)
    if n<1:raise ValueError('分片行数须为正')
    dest.mkdir(parents=True,exist_ok=True)
    target=Path(tempfile.mkdtemp(prefix=name+'_',dir=dest))
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        for i in range(0,max(1,len(df)),n):
            f=Path(tmp)/f'{name}_{i//n+1}.{ext}'
            chunk=df.slice(i,n)
            if ext=='parquet':chunk.write_parquet(f)
            elif ext=='json':chunk.write_json(f)
            elif ext=='xlsx':
                if chunk.height>1048575:raise ValueError('请分片导出')
                with xlsxwriter.Workbook(f,{'constant_memory':True,'strings_to_formulas':False,'strings_to_urls':False}) as book:
                    sheet=book.add_worksheet()
                    sheet.write_row(0,0,chunk.columns)
                    for j,row in enumerate(chunk.iter_rows(),1):
                        for k,v in enumerate(row):
                            if sheet.write(j,k,v)!=0:raise ValueError('单元格超出 Excel 限制')
            else:
                with f.open('w',encoding=p['encoding'],newline='') as stream:
                    for piece in chunk.iter_slices(10000):
                        stream.write(piece.write_csv(separator=p['sep'] or ('\t' if ext=='txt' else ','),include_header=stream.tell()==0))
                    if not chunk.height:stream.write(chunk.write_csv(separator=p['sep'] or ('\t' if ext=='txt' else ',')))
        if p['zip']:
            with zipfile.ZipFile(target/(name+'.zip'),'x',zipfile.ZIP_DEFLATED) as z:
                for f in Path(tmp).iterdir():z.write(f,f.name)
        else:
            for f in Path(tmp).iterdir():shutil.move(f,target/f.name)
    return target
