from services.brand import verify
from pathlib import Path
import sys,subprocess
if __name__=='__main__':
    verify()
    if sys.platform!='win32':sys.exit('请使用 Windows Python 3.12')
    args=['--noconfirm','--distpath','release','--workpath','work','--specpath','.','--onedir','--windowed','--name','聚财Bot','--icon','assets/icons/JucaiBot.ico','--add-data','assets/icons;assets/icons','--add-data','ui;ui','--add-data','assets/branding;assets/branding','--add-data','config/brand.sha256;config','--collect-submodules','phonenumbers.data','--exclude-module','pytest','--exclude-module','phonenumbers.geocoder','--hidden-import','fastexcel','--hidden-import','pyarrow','--hidden-import','PySide6.QtQuick','--hidden-import','PySide6.QtWidgets','--hidden-import','PySide6.QtQuickControls2','main.py']
    subprocess.run([sys.executable,'-X','utf8','-m','PyInstaller',*args],check=True)
    verify(Path('release/聚财Bot/_internal/assets/branding/聚财_logo.png').resolve())
