"""Wine-only rebuild from cached Windows PyInstaller spec after EnumResourceTypesW error 0."""
from PyInstaller.utils.win32 import winresource
from PyInstaller.__main__ import run
from services.brand import verify
from pathlib import Path
original=winresource.win32api.EnumResourceTypes
def enum(handle):
    try:return original(handle)
    except winresource.pywintypes.error as exc:
        if exc.args[0]!=0:raise
        return []
winresource.win32api.EnumResourceTypes=enum
verify()
run(['--noconfirm','--distpath','release','--workpath','work','聚财Bot.spec'])
verify(Path('release/聚财Bot/_internal/assets/branding/聚财_logo.png').resolve())
