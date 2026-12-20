from pathlib import Path
import struct
from PySide6.QtCore import QRect
from services.window_state import fit
from services.brand import verify

def test_fit():
    for area in [QRect(-1920,0,1920,1040),QRect(0,0,1280,680),QRect(0,0,3840,2100)]:
        for rect in [QRect(7000,4500,1440,900), QRect(-100,-30,2100,1400)]:
            result=fit(rect,area)
            assert area.contains(result)
            assert result.top()>=area.top()+38
    r=QRect(130,100,1200,820)
    assert fit(r,QRect(0,0,1920,1080))==r

def test_icon_sizes():
    verify()
    ico=Path("assets/icons/JucaiBot.ico").read_bytes()
    assert struct.unpack_from("<HHH",ico)==(0,1,10)
    assert {ico[6+16*i] or 256 for i in range(10)}=={16,20,24,32,40,48,64,96,128,256}
