set -e
sha256sum {gct,guggenheim,met,empire,nypl,patrick,aspire}/*.jsonl >inputs.sha256
for l in gct guggenheim patrick empire nypl met; do test -s $l/$l.jsonl; done
CITY_DB=Interiors.sqlite python library.py aspire/aspire.jsonl gct/gct.jsonl guggenheim/guggenheim.jsonl patrick/patrick.jsonl empire/empire.jsonl nypl/nypl.jsonl met/met.jsonl
python export.py Interiors --database Interiors.sqlite --split layer
INDEX=1 python export.py Public-Interiors.ifc --database Interiors.sqlite
python makeinside.py
if test -L InteriorDetail/Skylight.ifc; then unlink InteriorDetail/Skylight.ifc; fi
node inside-smoke.cjs
bash verify.sh InteriorDetail/Skylight.ifc Interiors/*.ifc Public-Interiors.ifc
python insidecheck.py
LP_NUM_THREADS=1 python publicview.py patrick
LP_NUM_THREADS=1 python roomview.py aspire
python deliver.py InteriorDetail Interiors Public-Interiors.ifc Split-Interiors.html
