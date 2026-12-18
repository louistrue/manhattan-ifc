set -e
python library.py signs.jsonl cisterns.jsonl street/*.jsonl liberty/liberty.jsonl harbor/ships.jsonl life/life.jsonl flight/flight.jsonl
python focus.py soho bay railway
python export.py Parts --layers signs,cisterns,markings,furniture,sidewalks,liberty,ships,life --split layer
python export.py Scenes/Flight-1549.ifc --layers flight,water --bbox -74.007 40.769 -74.004 40.772
python export.py Scenes/Liberty-Island.ifc --layers liberty,water --bbox -74.05 40.687 -74.04 40.693
python export.py Scenes/SoHo.ifc --bbox -74.0016 40.7206 -73.9986 40.7233
python export.py Scenes/Times-Square-Underground.ifc --layers metro,stations,portals,water-cutaway,sewer-cutaway,waterworks,drainage --bbox -73.993 40.751 -73.981 40.76
python export.py Scenes/Grand-Central.ifc --bbox -73.980 40.750 -73.973 40.755
python export.py Scenes/Ferry.ifc --name 'Michael H. Ollis'
python export.py Scenes/Times-Square.ifc --bbox -73.989 40.755 -73.983 40.76
python export.py Scenes/Utility-Section.ifc --layers sewer-cutaway,water-cutaway
python export.py Scenes/Subway.ifc --layers metro,stations,portals
bash verify.sh Parts/{signs,cisterns,markings,furniture,sidewalks,liberty,ships,life}.ifc Scenes/*.ifc
python deliver.py Parts Scenes
