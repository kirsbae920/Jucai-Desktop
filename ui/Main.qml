import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Effects
import QtCore
ApplicationWindow {
 id:w
 visible:false; width:1440;height:900;minimumWidth:1050; minimumHeight:700;title:"聚财Bot"
 font.pixelSize:15
 Settings {
  property alias themeMode:mode.currentIndex
  property alias teamName:team.text
  property alias tint:w.tint
  property alias glass:alpha.value
  property alias radiusValue:curve.value
  property alias wallpaper:wall.source
  property alias collapsed:w.small
  property alias sidebar:w.side
  property alias cardConfig:w.cards
  property alias menuConfig:w.custom
  property alias teamLogo:teamIcon.source
  property alias userPic:avatar.source
  property alias apiPort:port.text
  property alias concurrencyIndex:limit.currentIndex
  property alias homeIndex:home.currentIndex
  property alias autoPoll:autoPoll.checked
  property alias blur:blurLevel.value
 }
 property string cards:"[0,1,2,3,4,5,6,7]"
 property var cardNames:["批次总行数","批次数","排队中","已完成","失败","活动执行窗口","并发设置","导出次数"]
 function cardChange(i,move){
  let a=JSON.parse(cards),pos=a.indexOf(i)
  if(pos>=0)a.splice(pos,1)
  if(move)a.unshift(i)
  cards=JSON.stringify(a)
 }
 property string custom:"{}"
 property var config:JSON.parse(custom)
 readonly property var pages:[0,1,2,5,6,7,8,9]
 readonly property var order:(config.order||pages).filter(i=>pages.includes(i))
 readonly property var primary:order.slice(0,4)
 readonly property var extras:order.slice(4).concat([10])
 readonly property bool task:tab>=2&&tab<=4
 property int tool:2
 property int panel:0
 property bool mock:true
 property string checkedAt:""
 property string checkedPort:""
 property var consoleTips:["填写本机 API 端口并检测连接，点击环境行可带入任务。","从 BitBrowser 查询正在运行的环境及进程 ID。点击刷新获取最新状态。","仅使用已授权且未打开的环境。真实读取会打开页面、读取标题并关闭环境。","此处显示统一队列的全部任务，启动前请核对真实读取任务。"]
 property var consoleActions:[["检测","环境列表","环境详情"],["活动窗口"],mock?["新建模拟任务","模拟环境"]:["新建读取任务"],["队列","启动","暂停","重试","取消全部"]]
 function switchPanel(i){
  panel=i;rows=[];fields=[];offset=0;serial++;busy=false;lastOp="";search.clear()
  msg=consoleTips[i]
  if(i===3)run("队列")
  if(i===1&&online)run("活动窗口")
 }
 function selectEnvironment(value){
  profiles.text=String(value)
  mock=fields[0]==="模拟环境"
  switchPanel(2)
 }
 
 function label(i){return i===10?"设置与外观":(i===2?(config.taskName||"任务"):(config[i]||names[i]))}
 function go(i){jump(i===2?tool:i)}
 
 
 property int tab:0
 function changeMenu(action){
  let c=JSON.parse(custom),i=pages[editPage.currentIndex],a=order.slice(),j=a.indexOf(i)
  if(action==="reset"){custom="{}";return}
  if(action==="up"&&j>0){a.splice(j,1);a.splice(j-1,0,i)}
  if(action==="top"){if(j>=0)a.splice(j,1);a.unshift(i)}
  if(action==="hide"&&i!==10&&j>=0)a.splice(j,1)
  if(action==="rename")c[i===2?"taskName":i]=newName.text.trim()
  c.order=a
  custom=JSON.stringify(c)
 }
 property bool small:false
 property bool side:true
 property color tint:"#285adc"
 property bool night:mode.currentIndex===1 || (mode.currentIndex===2 && Qt.styleHints.colorScheme===Qt.Dark)
 property color ink:night?"#eff5ff":"#132b50"
 property color accent:mode.currentIndex===3?tint:night?"#92bcff":"#265bc8"
 property var names:["总控台","数据中心","号码管理","数据核对","房产筛选","任务调度","BitBrowser 控制台","导出中心","统计报表","日志中心","系统设置"]
 property var actions:[["批次","备份"],["选择文件","预览","导入","批次","浏览","清洗","去重","合并","拆分","删除批次"],["号码分析","异常号码","标记","浏览"],["核对","浏览"],["筛选","分组","保存条件","加载条件","清空"],["新建模拟任务","队列","启动","暂停","取消全部","重试"],["检测","环境列表","环境详情","活动窗口","新建读取任务","模拟环境","新建模拟任务","队列"],["浏览","选择目录","导出","导出历史"],["统计","分组"],["日志","导出日志"],[]]
 property var tips:["选择下方批次，或前往数据中心导入文件","映射填 原字段=新字段，多组用英文逗号。合并时填第二批次，拆分填每批行数","国家填 CN 或 US 等地区代码。号码格式不代表可用性、身份或归属","以指定字段匹配第二批次，核对列用英文逗号分隔，请仅使用已授权数据","例如 价格>=100000,城市=上海  ·  仅支持房产属性。筛选会保存为新批次","启动将执行所有等待任务，包括真实读取。环境用英文逗号分隔，优先级数值越大越先执行","请填写本机端口及专用环境 ID。真实任务仅限授权网址，会自动关闭打开的环境","默认导出当前批次全部字段。按填写顺序导出，分片填 0 表示不拆分","按当前批次的指定字段分组，或查看各批次的行数","可按操作名称或时间片段查询，导出日志使用导出中心的目录",""]
 property var rows:[]
 property var fields:[]
 property var stats:[0,0,0,0,0,0,0,0]
 property string msg:"准备就绪"
 property string lastOp:"浏览"
 property int offset:0
 property var paths:[]
 property string pending:""
 property string shownBatch:""
 property string lastQueue:""
 
 property int serial:0
 property bool busy:false
 property bool refreshQueue:false
 property string meter:""
 property var cpuSeries:[]
 property var memSeries:[]
 property int active:0
 property bool online:false
 palette.windowText:ink; palette.text:ink;palette.buttonText:ink;palette.highlight:accent
 palette.window:night?"#223451":"#f4f8ff";palette.button:night?"#223451":"#f4f8ff";palette.base:night?"#162641":"#ffffff"
 background:Rectangle {
  gradient:Gradient {
   GradientStop {position:0;color:night?"#11213d":"#dceeff"}
   GradientStop {position:0.55;color:night?"#1f3355":"#e8eaff"}
   GradientStop {position:1;color:night?"#102538":"#d3f2ee"}
  }
  Image {id:wall;objectName:"wall";asynchronous:true;smooth:true;mipmap:true;retainWhileLoading:true;anchors.fill:parent;fillMode:Image.PreserveAspectCrop;layer.enabled:blurLevel.value>0&&source.toString()!=="";layer.effect:MultiEffect{blurEnabled:true;blur:blurLevel.value}}
 }
 component Glass:Rectangle {
  color:night?Qt.rgba(.09,.16,.28,alpha.value):Qt.rgba(1,1,1,alpha.value)
  radius:curve.value;border.color:night?"#405270":"#ddffffff"
 }
 component Portrait:Image {
  asynchronous:true;smooth:true;mipmap:true;retainWhileLoading:true
  sourceSize.width:Math.ceil(68*Screen.devicePixelRatio)
 }
 component Brand:Image {source:brandUrl;fillMode:Image.PreserveAspectFit;sourceSize.width:180}
 component Txt:Label {textFormat:Text.PlainText;color:w.ink;elide:Text.ElideRight}
 component Field:TextField {
  id:field
  implicitWidth:192;implicitHeight:38;leftPadding:12;rightPadding:10
  selectionColor:accent;color:ink;placeholderTextColor:night?"#b7c6da":"#61748a"
  background:Rectangle{radius:11;color:night?"#5511233e":"#baffffff";border.width:field.activeFocus?2:1;border.color:field.activeFocus?accent:"#355d8aba"}
 }
 component Btn:Button {
  id:b
  implicitHeight:38;implicitWidth:Math.max(70,contentItem.implicitWidth+26)
  contentItem:Label {textFormat:Text.PlainText;text:b.text;color:b.highlighted?"white":ink;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;font.bold:b.highlighted}
  background:Rectangle {radius:11;color:b.highlighted?(night?"#305eb6":accent):b.hovered?"#385789ff":"#185789ff";Behavior on color{ColorAnimation{duration:135}}}
 }
 function run(op,more=false) {
  if(op==="分组"&&tab===4&&!groupKey.text.trim()){msg="请输入分组列，如城市";return}
  if(op==="选择文件"){files.open();return}
  if(op==="选择目录"){folder.open();return}
  if(op==="清空"){rule.clear();return}
  if(more&&!["浏览","异常号码","日志","批次","导出历史","统计","分组","环境列表","队列"].includes(op))return
  if(!more){offset=0;lastOp=op;sheet.contentX=0;lastQueue=""}
  if(op!=="浏览")shownBatch=""
  busy=true
  if(op==="启动")refreshQueue=true
  if(["检测","环境列表","环境详情","活动窗口"].includes(op))checkedPort=port.text
  if(op==="检测")online=false
  msg="正在处理 · "+op
  api.submit(++serial,op,JSON.stringify({port:port.text,id:batch.text,other:other.text,paths:paths,key:tab===4?groupKey.text:key.text,region:region.text,cols:tab===3?checkCols.text:cols.text,rule:rule.text,join:join.currentText,map:mapping.text,size:sizeBox.text,dir:out.text,format:fmt.currentText,zip:zip.checked,search:search.text,offset:offset,profiles:profiles.text,limit:limit.currentText,url:url.text,target:target.currentText,priority:priority.text,sep:sep.text,encoding:encoding.currentText,name:filename.text,tag:tag.text}))
 }
 function jump(i){
  if((task||tab===1)&&i>=2&&i<=4&&!busy&&((lastOp==="浏览"&&shownBatch===batch.text&&fields.length)||(lastOp==="批次"&&fields.length))){
   tool=i;tab=i;return
  }
  search.clear()
  if(i===6){tab=6;switchPanel(0);return}
  if(i>=2&&i<=4)tool=i
  tab=i;busy=false;rows=[];fields=[];serial++;offset=0
  if([2,3,4].includes(i)&&!batch.text){run("批次");return}
  if(i!==10&&i!==6)run(["批次","批次","浏览","浏览","浏览","队列","检测","导出历史","统计","日志"][i])
 }
 Connections {
  target:api
  function onDone(n,json){
   let d=JSON.parse(json)
   if(d.online!==undefined&&checkedPort===port.text&&n===serial){
    online=d.online
    checkedAt=Qt.formatTime(new Date(),"hh:mm:ss")
   }
   if(d.stats)stats=d.stats
   if(n!==serial)return
   busy=false;msg=d.msg
   if(lastOp==="队列"&&lastQueue===json&&fields.length)return
   lastQueue=lastOp==="队列"?json:""
   if(d.fields&&fields.join("\u001f")!==d.fields.join("\u001f"))fields=d.fields
   if(d.rows)rows=d.rows
   else if(!["保存条件","加载条件","备份","导出","导出日志"].includes(lastOp)){rows=[];fields=[]}
   if(d.id!==undefined)batch.text=d.id
   if(d.rule!==undefined){rule.text=d.rule;join.currentIndex=d.join==="OR"?1:0}
   if(tab===6&&d.view==="队列")panel=3
   if(d.view)lastOp=d.view
   if(lastOp==="浏览"&&d.rows)shownBatch=batch.text
  }
  function onPulse(s,count){
   meter=s
   let v=s.match(/[0-9.]+/g)
   if(plot.visible&&v&&v.length===2){cpuSeries=cpuSeries.slice(-29).concat([Number(v[0])]);memSeries=memSeries.slice(-29).concat([Number(v[1])]);plot.requestPaint()}
   if(w.visibility!==Window.Minimized&&!busy&&(tab===5||(tab===6&&panel===3))&&lastOp==="队列"&&(active||count||refreshQueue))run("队列",true)
   refreshQueue=count>0
   active=count
  }
 }
 Timer {interval:10000;repeat:true;running:autoPoll.checked&&online&&tab===6&&panel===1&&w.visibility!==Window.Minimized;onTriggered:if(!busy)run("活动窗口")}
 Component.onCompleted:{jump(Math.max(0,home.currentIndex))}
 function smokeTest(){
  for(let i=0;i<4;i++)mode.currentIndex=i
  mode.currentIndex=0
  editPage.currentIndex=2
  changeMenu("top")
  changeMenu("reset")
  jump(0)
 }
 Dialog {id:confirm;anchors.centerIn:parent;modal:true;title:"确认"+pending+"？";
  Label{textFormat:Text.PlainText;width:420;wrapMode:Text.Wrap;text:pending==="删除批次"?"将备份并隐藏批次 "+batch.text:pending==="取消全部"?"停止派发并取消队列，已发送的页面请求无法撤回。":pending==="新建读取任务"?"仅限已授权专用环境，读取后关闭窗口。环境 "+profiles.text+"\n"+url.text:"将处理全部相应任务，可能包含真实浏览器访问。请核对队列和授权。"}
  standardButtons:Dialog.Yes|Dialog.No;onAccepted:run(pending)}
 FileDialog {id:files;fileMode:FileDialog.OpenFiles;onAccepted:{paths=selectedFiles.map(u=>u.toString());run("预览")}}
 FolderDialog {id:folder;onAccepted:out.text=selectedFolder.toString()}
 property int photoSlot:0
 FileDialog {id:photo;nameFilters:["图片 (*.png *.jpg *.webp)"];onAccepted:{if(photoSlot===0){wall.source=selectedFile;blurLevel.value=0}else if(photoSlot===1)teamIcon.source=selectedFile;else avatar.source=selectedFile}}
 ColorDialog {id:picker;onAccepted:{tint=selectedColor;mode.currentIndex=3}}
 DropArea {anchors.fill:parent;onDropped:drop=>{if(drop.hasUrls){jump(1);paths=drop.urls.map(u=>u.toString());run("预览")}}}
 ColumnLayout {anchors.fill:parent;anchors.margins:w.height<740?10:20;spacing:w.height<740?7:14
  Glass {Layout.fillWidth:true;Layout.preferredHeight:76
   RowLayout {anchors.fill:parent;anchors.margins:14;spacing:14
    Brand{visible:brandUrl!=="";Layout.preferredWidth:48;Layout.preferredHeight:48}
    Txt{text:"聚财Bot";font.bold:true;font.pixelSize:23}
    Portrait{id:teamIcon;visible:source.toString()!=="";Layout.preferredWidth:34;Layout.preferredHeight:34;fillMode:Image.PreserveAspectFit}
    Txt{text:team.text;Layout.maximumWidth:130}
    Field{id:search;Layout.fillWidth:true;Layout.minimumWidth:90;enabled:tab!==10&&(tab!==6||panel===3);placeholderText:"搜索当前列表，回车查询";onAccepted:run(lastOp==="日志"?"日志":tab===5||tab===6?"队列":tab===0||tab===1||lastOp==="批次"?"批次":"浏览")}
    Txt{text:online?"●  API 检测通过":"●  BitBrowser 离线";color:night?"#ffc480":"#a35917"}
    Txt{visible:w.width>1150;text:"执行窗口  "+active+" / 50"}

    Portrait{id:avatar;visible:source.toString()!=="";Layout.preferredWidth:34;Layout.preferredHeight:34;fillMode:Image.PreserveAspectFit}
    Btn{text:"详情";onClicked:side=!side}
   }
  }
  RowLayout {Layout.fillHeight:true;Layout.fillWidth:true;spacing:14
   ColumnLayout {Layout.fillHeight:true;Layout.fillWidth:true;spacing:12
    RowLayout {Txt{text:label(task?2:tab);font.pixelSize:26;font.bold:true;Layout.fillWidth:true}
     Rectangle {
      visible:task;Layout.preferredWidth:362;Layout.preferredHeight:44;radius:22;color:night?"#49354763":"#202f527b"
      Rectangle {width:118;height:36;y:4;x:4+(tool-2)*118;radius:18;color:night?"#455e80":"white"
       Behavior on x{NumberAnimation{duration:180;easing.type:Easing.OutCubic}}}
      Row {x:4;y:4
       Repeater {model:[2,3,4]
        AbstractButton {
         required property int modelData
         objectName:"tool"+modelData;width:118;height:36;enabled:!busy
         contentItem:Txt{text:names[modelData];font.bold:tool===modelData;color:tool===modelData?accent:ink;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}
         onClicked:jump(modelData)
        }
       }
      }
     }
     Item{Layout.fillWidth:true;visible:task}
     Btn{visible:tab!==6&&tab!==10;text:"导入数据";onClicked:{jump(1);files.open()}}
     Btn{visible:tab!==6&&tab!==10;text:"导出结果";onClicked:jump(7)}
     Btn{visible:tab===6;text:"任务调度";onClicked:jump(5)}
     Btn{visible:tab===6;text:"查看日志";onClicked:jump(9)}
     Btn{text:"紧急停止";onClicked:{pending="取消全部";confirm.open()}}}
    GridLayout {visible:tab===0;columns:4;Layout.fillWidth:true;columnSpacing:10;rowSpacing:10
     Repeater {model:JSON.parse(cards)
      Glass {required property int modelData;Layout.fillWidth:true;Layout.preferredHeight:w.height<800?70:88
       Column {x:17;y:w.height<800?4:12;spacing:5;Txt{text:cardNames[modelData]} Txt{text:modelData===5?active:modelData===6?limit.currentText:stats[modelData];font.pixelSize:25;color:accent;font.bold:true}}
      }
     }
    }
    Glass {visible:tab!==10;Layout.fillWidth:true;Layout.preferredHeight:form.implicitHeight+30
     ColumnLayout {id:form;anchors.fill:parent;anchors.margins:15;spacing:9
      RowLayout {visible:tab===6;Layout.fillWidth:true
       Rectangle {Layout.preferredWidth:516;Layout.preferredHeight:44;radius:22;color:"#253b75b9"
        Rectangle{x:4+127*panel;y:4;width:127;height:36;radius:18;color:night?"#455e80":"white";Behavior on x{NumberAnimation{duration:160}}}
        Row {x:4;y:4
         Repeater {model:["连接与环境","窗口状态","任务创建","执行记录"]
          AbstractButton{required property string modelData;required property int index;objectName:"console"+index;width:127;height:36
           contentItem:Txt{text:modelData;font.bold:index===panel;color:index===panel?accent:ink;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}
           onClicked:switchPanel(index)}
         }
        }
       }
       Item{Layout.fillWidth:true}
       Txt{text:online?"●  检测通过   "+checkedAt:"○  未连接";color:online?(night?"#79dfc8":"#007965"):ink}
       Txt{text:"执行中  "+active+" / 50";font.bold:true}
      }
      Txt{text:tab===6?(panel===2&&mock?"模拟模式仅验证调度，不会打开浏览器。每个环境 ID 创建一个任务。":consoleTips[panel]):task&&!batch.text?"从下方选择一个批次，或点击右上角导入数据。":tips[tab];Layout.fillWidth:true;wrapMode:Text.Wrap}
      Flow {Layout.fillWidth:true;spacing:6
       Txt{visible:task;text:"当前批次";height:36;verticalAlignment:Text.AlignVCenter}
       Field{id:batch;objectName:"batch";width:105;onAccepted:run("浏览");placeholderText:"批次 ID";visible:[1,2,3,4,7,8].includes(tab)}
       Btn{text:"切换批次";visible:task;onClicked:{search.clear();run("批次")}}
       Field{id:other;width:108;placeholderText:"第二批次";visible:tab===1||tab===3}
       Field{id:groupKey;placeholderText:"分组列";visible:tab===4;width:134}
       Field{id:key;width:120;placeholderText:"匹配/分组列";text:"号码";visible:[1,2,3,8].includes(tab)}
       Field{id:mapping;placeholderText:"映射 phone=号码";visible:tab===1}
       Field{id:sizeBox;width:120;placeholderText:"分片行数";visible:tab===1||tab===7}
       Field{id:sep;width:90;placeholderText:"分隔符";visible:tab===1||tab===7}
       ComboBox{id:encoding;model:["utf-8","gb18030"];visible:tab===1||tab===7}
       Field{id:region;width:90;text:"CN";visible:tab===2}
       Field{id:tag;placeholderText:"标签";visible:tab===2}
       Field{id:checkCols;placeholderText:"核对字段，用英文逗号分隔";width:248;visible:tab===3}
       Field{id:cols;placeholderText:"字段，用英文逗号分隔";width:230;visible:tab===7}
       Field{id:rule;placeholderText:"房产条件";width:360;visible:tab===4}
       ComboBox{id:join;model:["AND","OR"];visible:tab===4}
       Txt{visible:tab===6&&panel!==3;text:"127.0.0.1  :";height:36;verticalAlignment:Text.AlignVCenter}
       Field{id:port;objectName:"apiPort";onTextChanged:{online=false;checkedAt=""} placeholderText:"API 端口";validator:IntValidator{bottom:1;top:65535} width:110;visible:tab===6&&panel!==3}
       CheckBox{id:autoPoll;visible:tab===6&&panel===1;text:"每 10 秒刷新"}
       Btn{visible:tab===6&&panel===2;text:mock?"模拟模式 ✓":"模拟模式";highlighted:mock;onClicked:mock=true}
       Btn{visible:tab===6&&panel===2;text:mock?"真实读取":"真实读取 ✓";highlighted:!mock;onClicked:mock=false}
       Field{id:profiles;objectName:"profiles";width:226;placeholderText:"环境 ID（逗号分隔）";visible:tab===5||tab===6&&(panel===0||panel===2)}
       ComboBox{id:target;model:["LOCAL","WEB"];visible:tab===5||tab===6&&panel===2}
       Field{id:url;width:270;placeholderText:"已授权目标 URL";visible:tab===5||tab===6&&panel===2&&!mock}
       Field{id:priority;width:90;placeholderText:"优先级";visible:tab===5||tab===6&&panel===2}
       Txt{visible:tab===5||tab===6&&panel===3;text:"并发数";height:36;verticalAlignment:Text.AlignVCenter}
       ComboBox{id:limit;objectName:"limit";model:[1,2,5,10,15,20,30,40,50];currentIndex:2;visible:tab===5||tab===6&&panel===3}
       Field{id:out;placeholderText:"导出目录";visible:tab===7}
       Field{id:filename;placeholderText:"文件名";visible:tab===7}
       ComboBox{id:fmt;model:["csv","xlsx","txt","json","parquet"];visible:tab===7}
       CheckBox{id:zip;text:"ZIP";visible:tab===7}
      }
      Flow {Layout.fillWidth:true;spacing:6
       Repeater {model:tab===6?consoleActions[panel]:actions[tab];Btn{required property string modelData;required property int index;text:modelData;highlighted:index===0
        enabled:!busy&&(tab!==6||((!["检测","环境列表","环境详情","活动窗口"].includes(text)||port.acceptableInput)&&
         (text!=="环境详情"||(profiles.text.trim()!==""&&!profiles.text.includes(",")))&&
         (panel!==2||profiles.text.trim()!==""&&(mock||online&&url.text.trim()!==""))))
        onClicked:{if(["删除批次","取消全部","启动","重试","新建读取任务"].includes(text)){pending=text;confirm.open()}else run(text)}}}
      }
     }
    }
    Glass {visible:tab!==10;Layout.fillWidth:true;Layout.fillHeight:true
     ColumnLayout {anchors.fill:parent;anchors.margins:14
      Flickable {id:sheet;objectName:"sheet";
       onWidthChanged:clampScroll.restart()
       Timer{id:clampScroll;interval:90;onTriggered:sheet.contentX=Math.max(0,Math.min(sheet.contentX,sheet.contentWidth-sheet.width))}
       Layout.fillWidth:true;boundsBehavior:Flickable.StopAtBounds
       readonly property int startCol:Math.max(0,Math.floor(contentX/174)-1)
       readonly property int countCol:Math.max(0,Math.min(fields.length-startCol,Math.ceil(width/174)+3))
       Layout.fillHeight:true;clip:true;contentWidth:Math.max(width,fields.length*174);contentHeight:height
       ScrollBar.horizontal:ScrollBar{}
       Column {width:sheet.contentWidth
        Row {x:sheet.startCol*174;height:35;Repeater {model:sheet.countCol;Txt{required property int index;width:174;height:35;font.bold:true;color:accent;text:fields[index+sheet.startCol]??""}}}
        ListView {width:parent.width;height:Math.max(0,sheet.height-48);clip:true;model:rows;reuseItems:true
         delegate:Rectangle {required property var modelData;required property int index;id:itemRow;width:ListView.view.width;height:41;radius:7;color:mouse.containsMouse?"#255289ff":index%2?"#105289ff":"transparent"
          Row {x:sheet.startCol*174;anchors.verticalCenter:parent.verticalCenter;Repeater {model:sheet.countCol;Txt{required property int index;width:174;rightPadding:10;text:String(itemRow.modelData[index+sheet.startCol]??"")}}}
          MouseArea {id:mouse;anchors.fill:parent;hoverEnabled:true;onClicked:{if(tab===6&&["ID","环境","模拟环境"].includes(fields[0]))selectEnvironment(itemRow.modelData[0]);else if(fields[0]==="批次 ID"){batch.text=String(itemRow.modelData[0]);search.clear();if(!task)tab=1;run("浏览")}}}
         }
        }
       }
       Txt {x:sheet.contentX+(sheet.width-width)/2;anchors.verticalCenter:parent.verticalCenter;visible:rows.length===0;text:busy?"正在处理…":tab===6?["连接后点击「环境列表」","点击「活动窗口」刷新","填写环境 ID，再创建任务","暂无执行记录"][panel]:"暂无记录";opacity:.65}
      }
      RowLayout {Txt{text:"第 "+(offset/100+1)+" 页    ·    本页 "+rows.length+" 行";Layout.fillWidth:true}
       Btn{text:"上一页";enabled:!busy&&offset>0;onClicked:{offset-=100;run(lastOp,true)}}
       Btn{text:"下一页";enabled:!busy&&rows.length===100&&lastOp!=="预览";onClicked:{offset+=100;run(lastOp,true)}}}
     }
    }
    Glass {visible:tab===10;Layout.fillHeight:true;Layout.fillWidth:true
     ScrollView {anchors.fill:parent;anchors.margins:16;contentWidth:availableWidth;clip:true
     ColumnLayout {width:parent.width;spacing:9
      RowLayout {
       Txt{text:"画面风格";font.pixelSize:18;font.bold:true}
       Repeater {model:["#2369ce","#00796e","#8054bc","#b64954"]
        AbstractButton{required property string modelData;required property int index
         Layout.preferredWidth:84;Layout.preferredHeight:32;onClicked:{tint=modelData;mode.currentIndex=3}
         contentItem:Label{text:["蓝湾","松绿","紫藤","莓红"][index];color:"white";verticalAlignment:Text.AlignVCenter;horizontalAlignment:Text.AlignHCenter}
         background:Rectangle{radius:16;color:parent.modelData;border.width:mode.currentIndex===3&&tint.toString()===parent.modelData?2:0;border.color:ink}
        }
       }
       CheckBox{text:"精简导航";checked:small;onClicked:small=checked}
      }
      RowLayout {Txt{text:"团队名称"} Field{id:team;text:"本地工作区"} Txt{text:"首页"} ComboBox{id:home;model:names}}
      RowLayout {Txt{text:"主题模式"} ComboBox{id:mode;objectName:"theme";model:["白天","黑夜","跟随系统","自定义"]} Btn{text:"强调色";onClicked:picker.open()}}
      RowLayout {Txt{text:"玻璃浓度"} Slider{id:alpha;from:.3;to:1;value:.77} Txt{text:"卡片圆角"} Slider{id:curve;from:0;to:34;value:20}}
      RowLayout {Txt{text:"背景模糊"} Slider{id:blurLevel;objectName:"blurLevel";value:0} Btn{text:"清晰显示";onClicked:blurLevel.value=0} Btn{text:"背景图片";onClicked:{photoSlot=0;photo.open()}} Btn{text:"移除背景";onClicked:wall.source=""}}
      RowLayout {
       Btn{text:"团队标识";onClicked:{photoSlot=1;photo.open()}}
       Btn{text:"用户头像";onClicked:{photoSlot=2;photo.open()}}
       Btn{text:"移除团队图与头像";onClicked:{teamIcon.source="";avatar.source=""}}
      }
      RowLayout {
       ComboBox{id:editPage;model:pages.map(i=>i===2?"任务":names[i])}
       Field{id:newName;placeholderText:"菜单别名";maximumLength:12}
       Btn{text:"改名";onClicked:changeMenu("rename")}
       Btn{text:"上移";onClicked:changeMenu("up")}
       Btn{text:"置顶显示";onClicked:changeMenu("top")}
       Btn{text:"隐藏";enabled:editPage.currentIndex!==10;onClicked:changeMenu("hide")}
      }
      RowLayout {
       ComboBox{id:cardChoice;model:cardNames}
       Btn{text:"卡片置顶";onClicked:cardChange(cardChoice.currentIndex,true)}
       Btn{text:"隐藏卡片";onClicked:cardChange(cardChoice.currentIndex,false)}
       Btn{text:"恢复卡片";onClicked:cards="[0,1,2,3,4,5,6,7]"}
      }
      RowLayout {
       Btn{text:"恢复菜单";onClicked:changeMenu("reset")}
       Btn{text:"恢复外观";onClicked:{alpha.value=.77;curve.value=20;mode.currentIndex=0;wall.source="";blurLevel.value=0;tint="#285adc"}}}
      }
     }
    }
   }
   Glass {visible:side&&w.width>1220&&w.height>=735&&tab!==10;Layout.preferredWidth:218;Layout.fillHeight:true
    ColumnLayout {anchors.fill:parent;anchors.margins:18;spacing:15
     Txt{text:"工作区详情";font.bold:true;font.pixelSize:18}
     Txt{text:"当前批次   "+(batch.text||"未选择")}
     Txt{text:"已选文件   "+paths.length}
     Txt{text:"队列完成率"}
     ProgressBar{Layout.fillWidth:true;value:stats[3]/Math.max(1,stats[2]+stats[3]+stats[4]+active)}
     Btn{text:"任务调度";Layout.fillWidth:true;onClicked:jump(5)}
     Btn{text:"比特控制台";Layout.fillWidth:true;onClicked:jump(6)}
     Btn{text:"数据任务";Layout.fillWidth:true;onClicked:go(2)}
     Btn{text:"查看日志";Layout.fillWidth:true;onClicked:jump(9)}
     Item{Layout.fillHeight:true}
     Txt{text:"CPU  /  内存  ·  近期";visible:w.height>750}
     Canvas{id:plot;Layout.fillWidth:true;Layout.preferredHeight:75;visible:w.height>750
      onPaint:{
       let c=getContext("2d");c.clearRect(0,0,width,height)
       for(let i=0;i<2;i++){
        let a=i===0?cpuSeries:memSeries
        c.strokeStyle=i===0?w.accent:"#289f8e";c.lineWidth=2;c.beginPath()
        for(let j=0;j<a.length;j++){let x=j*width/30,y=height-3-(height-6)*a[j]/100;if(j===0)c.moveTo(x,y);else c.lineTo(x,y)}
        c.stroke()
       }
      }
     }
     Txt{text:"仅本地存储";color:accent}
     Txt{text:"API 状态见顶栏"}
    }
   }
  }
  Glass {
   Layout.alignment:Qt.AlignHCenter;Layout.preferredHeight:small?50:70;Layout.preferredWidth:nav.implicitWidth+16
   radius:height/2
   Row {id:nav;anchors.centerIn:parent;spacing:4
    Repeater {model:primary.concat([-1])
     AbstractButton {id:dockItem;required property int modelData;objectName:"dock"+modelData
      width:small?84:Math.min(134,(w.width-80)/5);height:small?38:58
      property bool selected:modelData===-1?(more.visible||extras.includes(task?2:tab)):modelData===(task?2:tab)
      background:Rectangle{radius:height/2;color:dockItem.selected?Qt.alpha(accent,.16):dockItem.hovered?"#187597cd":"transparent";Behavior on color{ColorAnimation{duration:150}}}
      contentItem:Column {
       anchors.centerIn:parent;spacing:1
       Canvas {
        id:glyph;anchors.horizontalCenter:parent.horizontalCenter;width:26;height:26
        property color stroke:dockItem.selected?accent:ink
        onStrokeChanged:requestPaint()
        onPaint:{
         let c=getContext("2d");c.clearRect(0,0,26,26);c.strokeStyle=stroke;c.fillStyle=stroke;c.lineWidth=1.9;c.lineCap="round";c.lineJoin="round"
         function line(points){c.beginPath();c.moveTo(points[0],points[1]);for(let k=2;k<points.length;k+=2)c.lineTo(points[k],points[k+1]);c.stroke()}
         let i=dockItem.modelData
         if(i===0)line([3,12,13,3,23,12,21,12,21,22,16,22,16,15,10,15,10,22,5,22,5,12,3,12])
         else if(i===1){for(let y of [4,14]){c.strokeRect(3,y,20,8);line([7,y+4,9,y+4])}}
         else if(i===2){for(let y of [6,13,20]){line([3,y,5,y+2,9,y-2]);line([13,y,22,y])}}
         else if(i===5){c.beginPath();c.arc(13,13,10,0,Math.PI*2);c.stroke();line([13,7,13,13,17,16])}
         else if(i===-1){for(let x of [5,13,21]){c.beginPath();c.arc(x,13,2.2,0,Math.PI*2);c.fill()}}
         else {c.strokeRect(3,4,20,18);line([4,10,22,10]);line([10,11,10,21])}
        }
       }
       Txt{visible:!small;anchors.horizontalCenter:parent.horizontalCenter;width:124;horizontalAlignment:Text.AlignHCenter;font.pixelSize:13;font.bold:dockItem.selected;color:glyph.stroke;text:dockItem.modelData===-1?"更多":label(dockItem.modelData)}
      }
      ToolTip.visible:hovered&&small;ToolTip.text:modelData===-1?"更多":label(modelData)
      onClicked:if(modelData===-1)more.open();else go(modelData)
     }
    }
   }
   Popup {id:more;objectName:"moreMenu";x:parent.width-width;y:-height-8;width:246;height:moreList.implicitHeight+24;padding:12
    background:Rectangle{radius:22;color:night?"#23344f":"#f9fbff";border.color:"#407ba6dc"}
    contentItem:Column {id:moreList;spacing:5
     Repeater{model:extras
      Btn{required property int modelData;objectName:"extra"+modelData;width:222;text:label(modelData);highlighted:modelData===tab;onClicked:{more.close();go(modelData)}}
     }
    }
   }
  }
  RowLayout{Txt{text:msg;Layout.fillWidth:true;ToolTip.visible:hint.containsMouse;ToolTip.text:msg;MouseArea{id:hint;anchors.fill:parent;hoverEnabled:true}} Txt{text:meter}}
 }
}
