set -e
python people.py
python library.py people.jsonl corner.jsonl atelier/atelier.jsonl pavement/pavement.jsonl
python export.py Parts --layers people,corner,atelier,pavement --split layer
python export.py Scenes/Street-Corner.ifc --bbox -73.99998 40.72145 -73.99922 40.7220 --layers people,life,blocks,haughwout,furniture,corner,pavement,atelier,frontage,craft,signs,curbs,sidewalks,streets,shore,markings,drainage,waterworks
bash verify.sh Parts/{people,corner,atelier,pavement}.ifc Scenes/Street-Corner.ifc
