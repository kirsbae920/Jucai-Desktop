from pathlib import Path
import hashlib,shutil,subprocess,zipfile
from services.brand import verify

def package():
    folder=Path('release/聚财Bot')
    out=Path('publish')
    out.mkdir(exist_ok=True)
    verify()
    verify((folder/'_internal/assets/branding/聚财_logo.png').resolve())
    if not (folder/'聚财Bot.exe').is_file() or (folder/'_internal/ui/Main.qml').read_bytes()!=Path('ui/Main.qml').read_bytes():
        raise RuntimeError('请先重新构建 Windows 包')
    src=out/'JucaiBot-Source.zip'
    app=out/'JucaiBot-Windows-x64.zip'
    subprocess.run(['git','archive','--format=zip','-o',str(src),'HEAD'],check=True)
    with zipfile.ZipFile(app,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and (path.name=='聚财Bot.exe' or '_internal' in path.parts):
                z.write(path,path.relative_to('release'))
        for path in [*Path('.').glob('*.md'),Path('测试结果.txt'),Path('EXE测试.txt')]:
            z.write(path,'聚财Bot/'+path.name)
        z.write(src,'聚财Bot/聚财Bot_源码.zip')
    with (out/'SHA256SUMS.txt').open('w',encoding='ascii',newline='\n') as sums:
        for f in (src,app):
            with zipfile.ZipFile(f) as z:
                if z.testzip():raise RuntimeError('压缩文件校验失败')
            with f.open('rb') as stream:
                sums.write(hashlib.file_digest(stream,'sha256').hexdigest()+'  '+f.name+'\n')
    shutil.copyfile('RELEASE.md',out/'RELEASE.md')

if __name__=='__main__':package()
