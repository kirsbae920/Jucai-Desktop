import subprocess,os,sys
def test_navigation(tmp_path):
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',XDG_DATA_HOME=str(tmp_path),XDG_CONFIG_HOME=str(tmp_path),PYTHONPATH='.')
    r=subprocess.run([sys.executable,'tests/nav_check.py'],env=env,capture_output=True,timeout=30)
    assert r.returncode==0 and not r.stderr,(r.stdout,r.stderr)

def test_direct_start():
    from pathlib import Path
    ui=Path("ui/Main.qml").read_text(encoding="utf-8")
    assert 'welcome.open' not in ui and '欢迎使用聚财Bot' not in ui
    assert 'id:confirm' in ui and 'home.currentIndex' in ui
