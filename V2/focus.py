from render import *
if 'bay' in sys.argv:
 render('Hudson',(-1103,-1177,2.4),[1,-.9,.42],48,1.8,2800,0,['flight','water'])
 render('Ferry',(-2270,-9472,7.5),[1,-.07,.38],110,1.78,2600,0,['ships','water'])
 render('Lady',(-4266.87,-10299,73),[.61,-1,.25],49,.91,1900,0,['liberty','water'])
 render('Island',(-4317,-10240,19),[.55,-1,.69],531,1.56,2500,0,['liberty','water'])
if 'railway' in sys.argv:
 render('Subway',(492,-2854,2),[.7,-1,.63],390,1.6,2600,0,['metro','stations','portals','sewer-cutaway','water-cutaway'])
 render('Utility',(483,-2895,12),[.4,-1,.8],158,1.6,2200,0,['sewer-cutaway','water-cutaway','waterworks','drainage'])
