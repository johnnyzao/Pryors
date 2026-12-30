"""Reproject the previous joinery for the extended modules. Do not copy the old service duct."""
import sys
from pathlib import Path
HERE=Path(__file__).parent.resolve()
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))
import author
from fittings import Parts

class Expanded(Parts):
    def tavern(self):
        super().tavern()
        # The relocated duct travels with the new bar in the main mesh.
        self.groups.pop('Back bar extraction',None)

    def vilar(self):
        super().vilar()
        self.begin('West shade')
        self.shade(-2359,-2060,80)
        self.begin('Outer bay')
        self.box('Plinth',-1569,-1250,-1.7,1.3,2,35.6)
        self.mould('Granite',-1569,-1250,[(1.35,35),(-2.2,35),(-3.1,38),(-6,39),(-6,44),(1.35,46)])
        self.box('Steel',-1568,-1251,-2.8,-1.5,4,7)
        if self.lod<2:
            for i in range(3):
                x=-1570+(i+.5)*107
                for sign in (-1,1):
                    for z in (249,293):
                        self.rod('Iron',(x,16.9,z),(x+sign*35,16.9,271),1.6,4)
                    self.rod('Iron',(x+sign*34,16.9,271),(x+sign*53.5,16.9,271),1.45,4)
            self.mould('Iron',-1569,-1250,[(31.7,305),(40,305),(44,310),(44,316),(31.7,316)])

author.Parts=Expanded
author.HERE=HERE
author.HOSTS={name:(tag,'/Game/Pryors/Art/PortoGaia/CafeDetail/Expanded/'+path.split('/')[-1])
              for name,(tag,path) in author.HOSTS.items()}
author.main()
