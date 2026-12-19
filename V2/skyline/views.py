"""Co-registered views from released layers, independent of original GIS caches."""
import sys,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import study_render as r
r.db=sqlite3.connect('file:delta.sqlite?mode=ro',uri=True)
Path('checks').mkdir(exist_ok=True)
def view(label,layers,point,axis,width,aspect=1.5):
    r.render('checks/'+label,point,axis,width,aspect=aspect,res=1920,include=layers.split())
view('WTC','wtc3 wtc4 oculus aspire',(-1510,-7810,187),(-.96,-.34,.38),800)
view('Terraces','wtc3 wtc4 oculus',(-1450,-7810,155),(-.86,-.28,.61),500,1.28)
view('Wings','oculus',(-1496,-7793,14),(-.58,-.86,.44),155)
view('Fifth','patrick',(1372,-2519,42),(-.94,.23,.36),97)
view('Clock','gct',(1316.2,-3227.4,56.3),(-.48,-.88,.035),25)
view('Castings','haughwout',(-513,-6637,19),(-.864,.52,.16),39)
view('Park','one57 steinway centralpark cps220 west53 park432',(1090,-1780,202),(-.53,1,.17),1690,2.3)
