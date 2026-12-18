from base import *
import detailrender as render
render.db=d
targets=[
 ('Access',(203,-2799,10),[-.75,-1,.56],48,['portals','access','stations','metro']),
 ('Branch',(515,-2845,15),[-.4,-1,.6],21,['utility','waterworks','water-cutaway']),
 ('Lower-Manhattan',(-1520,-7800,135),[.35,-1,.54],1430,[]),
 ('Midtown',(1080,-2740,150),[-.38,-1,.55],1830,[]),
 ('Oculus',(-1496,-7793,8),[.68,-1,.98],187,['shore','sidewalks','streets','parks','markings','visitors','oculus','downtown','trees','furniture','waterworks','drainage','people']),
 ('Dey-Street',(-1460,-7820,-2),[.49,-1,1.48],630,['oculus','downtown','visitors','concourse','stations','access','portals']),
 ('Vanderbilt',(1290,-3170,8),[.46,-1,1.21],345,['midtown','stations','access','portals','concourse']),
 ('Penn',(-70,-3430,3),[-.35,-1,1.86],620,['penn','midtown','concourse','stations','portals','access']),
 ('Utilities',(474,-2893,14),[.5,-1,.55],19,['water-cutaway','sewer-cutaway','utility','waterworks','drainage']),
 ('Transfers',(494,-2935,3),[-.66,-1,.79],395,['metro','stations','portals','access'])]
for key,c,eye,w,l in targets:
 if len(sys.argv)>1 and key not in sys.argv[1:]:continue
 render.render(str(out/'Views'/key),c,np.array(eye),w,1.65,1056,include=l)
