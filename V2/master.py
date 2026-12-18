from library import *
db=database()
layers=[x for x, in db.execute("select distinct layer from geometry where layer!='flight' order by layer")]
print(layers,flush=True)
assert len(layers)==38
import subprocess
subprocess.run([sys.executable,'export.py','Manhattan-V2.ifc','--layers',','.join(layers)],env={**os.environ,'INDEX':'1'},check=True)
