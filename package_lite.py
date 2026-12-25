"""Build a small Windows Connected package without shipping or fetching PoB."""
from pathlib import Path
import argparse,os,re,tempfile
from zipfile import ZipFile,ZIP_DEFLATED
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from package_connected import SOURCE,FILES,PYTHON,BUTTONS,digest,panel

EN="""1. Close PoB and quit older Wayfinder sessions. Extract the entire Lite ZIP to
   a new writable folder. Double-click Start Wayfinder.cmd.
2. Check the detected English PoB 2 folder, or use Browse for .exe to select
   Path of Building-PoE2.exe. You can select the PoB folder from an earlier
   full Wayfinder download. Keep that folder for future sessions.
3. If offered, click Enable Price All and confirm the folder. This backs up
   Classes/TradeQuery.lua under %LOCALAPPDATA%\\WayfinderConnected\\Backups
   and adds the three trading buttons. Recognized 0.27.0 and 0.28.0 panels
   are supported. Update Price All upgrades the old panel. Unknown panels stay unchanged.
4. Start the same PoB, import or open your character, then press Ctrl+S.
   Select Connect to saved build. For custom folders use Browse XML.
5. After a PoB update, click Recheck. To undo, close PoB and close the build
   in Wayfinder, then choose Undo the trade panel change → Restore original
   PoB panel. If the folder is read-only, choose a writable trusted PoB copy.
   Never share Settings.xml or your used application folder."""
ZH="""1. 退出旧版 Wayfinder 并关闭 PoB。将精简版完整解压至新的可写文件夹，
   双击 Start Wayfinder.cmd。
2. 核对检测到的英文 PoB 2，或浏览选择 Path of Building-PoE2.exe。
   可直接选择旧版完整包里的 PoB 文件夹，请保留该文件夹以供后续使用。
3. 如有提示，点击“启用 Price All”并确认路径。仅修改 Classes/TradeQuery.lua，
   原文件备份在 %LOCALAPPDATA%\\WayfinderConnected\\Backups。支持通过校验的
   0.27.0 和 0.28.0 面板。旧版请选择“更新 Price All”，未知面板不会被改写。
4. 重新打开同一份 PoB，导入或打开角色，按 Ctrl+S 保存，返回点击“连接角色存档”。
   自定义存档路径可点击“选择 XML”。
5. 更新后请点“重新检查”。还原时先关闭 PoB 和 Wayfinder 中的构筑，再选择
   “还原交易面板 → 还原原版面板”。目录只读时请选择可写的可信 PoB 副本。
   请勿分享 Settings.xml 或使用过的应用目录。"""

def lite_help(name,data):
    if name=="Read me.txt":
        header=data[:data.index("ONE-TIME SETUP")].replace("WAYFINDER CONNECTED","WAYFINDER CONNECTED LITE")
        body=header+"ONE-TIME SETUP\n"+EN+"\n\n"+data[data.index("BUILD GOALS"):]
        return body[:body.index("首次使用")]+"首次使用\n"+ZH+"\n\n"+body[body.index("构筑目标"):]
    for lang,instructions,title in [('en',EN,'Use your installed PoB'),('zh',ZH,'使用已安装的 PoB')]:
        start=data.index('<h1>',data.index(f'<section id="{lang}2">'))
        end=data.index('<footer>',start)
        parts=re.split(r'(?m)^\d\. ',instructions)[1:]
        steps=''.join(f'<p><span class="n">{i}</span>{text.strip()}</p>' for i,text in enumerate(parts,1))
        data=data[:start]+f'<h1>{title}</h1>'+steps+data[end:]
    # The full package's pricing screenshot refers to launching the bundled PoB.
    data=re.sub(r'<img class="price"[^>]*>', '', data)
    return data.replace('bundled PoB','selected PoB').replace('内置 PoB','所选 PoB').replace('CONNECTED　 β','CONNECTED LITE　 β')

def build(runtime,destination):
    if digest(runtime)!=PYTHON:raise ValueError("Unexpected Python distribution")
    version=re.search(r"^VERSION='([a-z0-9.-]+)'",(SOURCE/"app/server.py").read_text("utf8"),re.M)[1]
    destination.mkdir(exist_ok=True,parents=True)
    output=destination/f"Wayfinder-Connected-Lite-{version}-win-x64.zip"
    prefix="Wayfinder Connected Lite/"
    expected={}
    def add(name,data):
        key=prefix+name
        if key in expected or name.startswith("PoB/"):raise ValueError(name)
        expected[key]=panel.sha(data)
        out.writestr(key,data)
    with tempfile.NamedTemporaryFile(dir=destination,suffix=".partial",delete=False) as temp:
        path=Path(temp.name)
    try:
        with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=9) as out:
            add("app/lite.txt",b"Use an existing installation of PoB 2.\n")
            for name in FILES:
                data=(SOURCE/name).read_bytes()
                if name in ("Read me.txt","app/guide.html"):
                    data=lite_help(name,data.decode("utf8")).encode("utf8")
                add(name,data)
            with ZipFile(runtime) as src:
                for name in src.namelist():
                    data=src.read(name)
                    if name=="python314._pth":data+=b"\r\n..\\app\r\n"
                    add("runtime/"+name,data)
        with ZipFile(path) as check:
            if set(check.namelist())!=set(expected):raise ValueError("Unexpected package contents")
            for name,sha in expected.items():
                if panel.sha(check.read(name))!=sha:raise ValueError(name)
            for name in ["runtime/pythonw.exe","runtime/LICENSE.txt","app/panel.py","app/trade_panel.lua"]:
                if not check.getinfo(prefix+name).file_size:raise ValueError(name)
            if not all(k in check.read(prefix+"app/trade_panel.lua") for k in BUTTONS):
                raise ValueError("Missing trade buttons")
        sha=digest(path)
        os.replace(path,output)
        output.with_suffix(".zip.sha256").write_text(f"{sha}  {output.name}\n",encoding="ascii")
        print(output,output.stat().st_size,sha)
    finally:
        path.unlink(missing_ok=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("python_zip",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    build(args.python_zip,args.destination)
