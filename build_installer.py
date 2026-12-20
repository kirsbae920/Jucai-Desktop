from pathlib import Path
import subprocess,os
from services.brand import verify
verify()
base=Path('release/聚财Bot')
verify((base/'_internal/assets/branding/聚财_logo.png').resolve())
if (base/'_internal/ui/Main.qml').read_bytes()!=Path('ui/Main.qml').read_bytes():
    raise RuntimeError('QML 不一致')
Path('work').mkdir(exist_ok=True)
Path('publish').mkdir(exist_ok=True)
with Path('work/uninstall-files.nsh').open('w',encoding='utf-8-sig') as out:
    paths=[base/'_internal',*(base/'_internal').rglob('*')]
    for p in sorted(paths,key=lambda x:len(x.parts),reverse=True):
        name=str(p.relative_to(base)).replace('/','\\').replace('$','$$')
        command='RMDir' if p.is_dir() else 'Delete'
        out.write(f'{command} "$INSTDIR\\{name}"\n')
subprocess.run([os.getenv('MAKENSIS','makensis'),'installer.nsi'],check=True)
