import sys,main,os,traceback
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt,QPointF
from pathlib import Path
import polars as pl
base=main.QQmlApplicationEngine
class Check(base):
 def load(self,url):
  super().load(url)
  w=self.rootObjects()[0]
  assert w.property("tab")==0
  w.resize(1050,700)
  def find(item,name):
   if item.objectName()==name:return item
   for child in item.childItems():
    found=find(child,name)
    if found:return found
  def click(name):
   item=find(w.contentItem(),name)
   assert item and item.isVisible() and item.isEnabled(),name
   point=item.mapToScene(QPointF(item.width()/2,item.height()/2)).toPoint()
   QTest.mouseClick(w,Qt.LeftButton,Qt.NoModifier,point)
   QTest.qWait(180)
  def test():
   try:
    f=Path(os.environ['XDG_DATA_HOME'])/'多列数据.csv'
    pl.DataFrame({f'列{i}':list(range(100)) for i in range(200)}).write_csv(f)
    w.setProperty('paths',[f.as_uri()])
    w.jump(1);w.run('导入',False)
    for _ in range(100):
     QTest.qWait(50)
     if not w.property('busy'):break
    assert len(w.property('fields').toVariant())==200,w.property('msg')
    click('dock2')
    for _ in range(100):
     QTest.qWait(50)
     if not w.property("busy"):break
    sheet=find(w.contentItem(),'sheet')
    assert sheet.property('countCol')<15
    sheet.setProperty('contentX',30000)
    QTest.qWait(100)
    assert sheet.property('startCol')>150
    serial=w.property('serial')
    for i in [3,4,2]:
     click('tool'+str(i))
     assert w.property('tab')==i and w.property('serial')==serial
    click('dock-1');click('extra10')
    assert w.property('tab')==10
    click('dock-1');click('extra6')
    for i in [1,2,3,0]:
     click('console'+str(i))
     assert w.property('panel')==i
    w.switchPanel(2)
    find(w.contentItem(),'profiles').setProperty('text','test1,test2')
    w.run('新建模拟任务',False)
    for _ in range(100):
     QTest.qWait(50)
     if not w.property("busy"):break
    assert w.property('panel')==3 and len(w.property('rows').toVariant())==2
    main.QGuiApplication.exit(0)
   except Exception:
    traceback.print_exc();main.QGuiApplication.exit(4)
  QTimer.singleShot(300,test)
main.QQmlApplicationEngine=Check
sys.exit(main.launch())
