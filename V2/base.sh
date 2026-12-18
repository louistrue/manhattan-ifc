set -e
python integrate.py
python library.py util/*.jsonl
python export.py Parts --layers banks,blocks,bridges,canopy,grove,neighbors,parks,places,shore,streets,times,towers,trees,water,craft,upper,haughwout,waterworks,sewer,drainage,sewer-cutaway,water-cutaway --split layer
python export.py Parts/Frontages --layers frontage --split size --mb 67
