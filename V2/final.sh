set -e
bash newest.sh
python reconcile.py
python export.py Parts --layers life --split layer
python export.py Scenes/Grand-Central.ifc --bbox -73.980 40.750 -73.973 40.755
bash verify.sh Parts/life.ifc Scenes/Grand-Central.ifc
python focus.py soho
python export.py Parts --layers signs --split layer
python export.py Scenes/SoHo.ifc --bbox -74.0016 40.7206 -73.9986 40.7233
python export.py Scenes/Times-Square.ifc --bbox -73.989 40.755 -73.983 40.76
python export.py Scenes/Flight-1549-overlay.ifc --layers flight
bash verify.sh Parts/signs.ifc Scenes/{Flight-1549-overlay,Times-Square,SoHo}.ifc
python export.py Parts --split layer --layers blocks,shore,upper
bash verify.sh Parts/{blocks,shore,upper}.ifc
python master.py
python assemble.py
node smoke.cjs
bash verify.sh Scenes/Haughwout.ifc
node validate.mjs Scenes/SoHo.ifc >validation.json
python deliver.py Parts Scenes Manhattan-V2.ifc Split-Manhattan.html
