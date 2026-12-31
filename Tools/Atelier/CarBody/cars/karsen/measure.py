import subprocess
import sys
import police_fleet as g
import police_source as source
import police_atlas as atlas

g.init('karsen')
subprocess.run([sys.executable,'-B',str(g.TOOLS/'intake.py'),str(source.DATA/g.rank/'Original.glb'),'.','--length',str(g.L)],check=True)
source.measure(g.car)
atlas.maps()
