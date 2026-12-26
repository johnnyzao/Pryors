// Plan of the ranch, one of the two houses the street owner can choose. Metres. x = 0 is the street gate, +y to the street, +x right seen from the street.
// Plan, plot and look approved on 25/12/2026. Openings 1.6 x 2.4 as in the rest of the game, garage doors 4.4 x 2.6 as in the second house.
export const H=3, DOOR=1.6;
const d=(at,id,w=DOOR)=>({at,w,z0:0,z1:2.4,kind:'door',id}),win=(at,w=1.8,z0=1,z1=2.2)=>({at,w,z0,z1,kind:'window'}),gar=(at,id)=>({at,w:4.4,z0:0,z1:2.6,kind:'garage',id});
const wall=(x0,y0,x1,y1,op=[],h=H)=>({box:[x0,y0,x1,y1],op,h});
const T=(id,name,x0,y0,x1,y1,h,e={})=>({id,name,label:name,box:[x0,y0,x1,y1],h,...e});
const R=(name,...box)=>({name,box});
// Limits of the plot: whole wall bays of 5.32 from the gate pillar (2.8) to the corner pillar centre, 0.15 inside the limit.
export const BAY=5.32, bays={left:7,right:4,deep:9};
// Shared with the brick house, the other choice of the owner. The plan below is written 4 m further back; shift() at the end moves it to the shared axes.
export const DY=4, LOT0=[-(2.8+bays.left*BAY+.15),-23.18,2.8+bays.right*BAY+.15,25].map(v=>+v.toFixed(2));
const F=LOT0[3];
const pillars=[[10.9,-4.3],[10.9,-8.2],[10.9,-12.1],[10.9,-16]].map(([x,y])=>[x,y,x+.7,y+.7]);
const posts=[-30.9,-26,-21.1,-16.2,-11.3,-6.75].map(x=>[x,-3.75,x+.25,-3.5]);
const own={
 key:'rancho',plot:[84,62],lot:LOT0,
 walls:[
  // outside
  wall(-31,-6.4,-6.4,-6.2,[win(-27),d(-24.4,'Quarto grande para o alpendre'),win(-20.6),d(-17.8,'Escritório para o alpendre'),win(-14.4),d(-11.4,'Porta da entrada'),win(-8.4)]),
  wall(-31,-16,5,-15.8,[win(-28),d(-20.6,'Sala dos guardas para o quintal'),win(-23.7,.9,1.4,2.2),win(-18.1,1.2),win(-13.4),d(-8.4,'Cozinha para o quintal'),win(-2.4,1.2,1.6,2.2)]),
  wall(-31,-15.8,-30.8,-6.4,[d(-13.6,'Quarto pequeno para o quintal'),win(-8.8)]),
  wall(-6.4,-3.8,5,-3.6,[gar(-3.4,'Portão esquerdo da garagem'),gar(2,'Portão direito da garagem')]),
  wall(4.8,-15.8,5,-3.8,[win(-14.3,1.2,1.6,2.2),d(-11,'Garagem para o telheiro'),win(-7.2)]),
  wall(-6.4,-15.8,-6.2,-3.8,[d(-14.3,'Cozinha para o armazém'),d(-8.6,'Sala para a garagem')]),
  // inside
  wall(-16.6,-15.8,-16.4,-6.4,[d(-13.6,'Cozinha para a sala dos guardas'),d(-8.8,'Sala para o escritório')]),
  wall(-30.8,-11.4,-6.4,-11.2,[d(-29.4,'Quarto grande para o quarto pequeno'),d(-18.4,'Escritório para a sala dos guardas'),d(-12.4,'Sala para a cozinha',2.4)]),
  wall(-23.4,-11.2,-23.2,-6.4,[d(-8.8,'Quarto grande para o escritório')]),
  wall(-22.2,-15.8,-22,-11.4,[d(-13,'Sala dos guardas para a casa de banho')]),wall(-25.4,-15.8,-25.2,-11.4,[d(-12.6,'Quarto pequeno para a casa de banho')]),
  wall(-6.2,-12.8,4.8,-12.6,[d(-4.6,'Garagem para o armazém')])],
 rooms:[R('Sala',-16.4,-11.2,-6.4,-6.4),R('Cozinha',-16.4,-15.8,-6.4,-11.4),R('Escritório',-23.2,-11.2,-16.6,-6.4),R('Quarto grande',-30.8,-11.2,-23.4,-6.4),R('Quarto pequeno',-30.8,-15.8,-25.4,-11.4),R('Casa de banho',-25.2,-15.8,-22.2,-11.4),R('Sala dos guardas',-22,-15.8,-16.6,-11.4),R('Armazém',-6.2,-15.8,4.8,-12.8),R('Garagem',-6.2,-12.6,4.8,-3.8)],
 roofs:[[-31,-16,-6.4,-3.4],[-6.4,-16,11.6,-3.4]],
 things:[
  T('sofa1','Sofá velho',-15.2,-7.3,-13,-6.45,.85),T('sofa2','Sofá velho',-16.35,-11,-15.5,-9.8,.85),T('mesinha','Mesa baixa',-14.4,-9.1,-13.2,-8.4,.42),T('lareira','Lareira de pedra',-15.35,-11.2,-13.85,-10.6,3),T('tv','Televisão antiga',-10.2,-11.15,-8.6,-10.6,1.2),T('caixas','Caixas de arquivo',-7.3,-7.4,-6.45,-6.5,.7),
  T('balcao','Balcão da cozinha',-15.8,-15.75,-11.2,-15.1,.92),T('frigorifico','Frigorífico',-10.9,-15.75,-10.1,-15,1.8),T('mesa','Mesa',-11,-13.6,-9.3,-12.6,.76),T('bidao','Caixote do lixo',-7.1,-12.2,-6.5,-11.6,.8),
  T('pc','Secretária e computador',-21.9,-11.15,-20,-10.3,.76,{own:1}),T('cofre','Cofre',-23.15,-7.3,-22.45,-6.5,.9,{own:1}),T('estante','Estante com pastas',-23.15,-11.1,-22.7,-9.8,1.9),T('poltrona','Poltrona',-19.7,-7.4,-18.9,-6.5,.9),
  T('cama','Cama grande',-30.75,-9.8,-28.6,-7.9,.55,{own:1}),T('roupeiro','Roupeiro',-25.6,-11.15,-23.9,-10.55,2.1),T('comoda','Cómoda',-28.1,-11.15,-27,-10.6,.9),
  T('cama2','Cama pequena',-27.9,-15.75,-25.9,-14.7,.5),T('roupa','Caixotes de roupa',-30.7,-15.7,-29.7,-14.9,.7),
  T('banheira','Banheira',-25.15,-15.75,-24.4,-14,.55),T('sanita','Sanita',-22.7,-15.75,-22.25,-15.05,.8),T('lavatorio','Lavatório',-23.9,-11.9,-23.2,-11.45,.88),
  T('beliche','Beliche',-18.6,-15.75,-16.7,-14.75,1.8),T('ecras','Mesa dos ecrãs',-21.9,-12.0,-20,-11.45,.8),T('cacifos','Cacifos',-21.95,-15.75,-21.55,-14.85,1.9),
  T('armazem','Armazém',-3.2,-15.75,.6,-15.1,1.9,{own:1}),T('armazem2','Estante metálica',1.2,-15.75,3.2,-15.25,1.9),T('caixotes','Caixotes de madeira',3.6,-13.8,4.75,-12.85,1),
  T('bancada','Bancada',-1.6,-12.55,.8,-11.75,.9,{own:1}),T('ferramentas','Armário das ferramentas',1.2,-12.55,2.6,-11.8,1.45),T('pneus','Pneus',-6.15,-6.4,-5.5,-4.4,1.1),
  T('carro1','Carro',-4.43,-10.5,-2.37,-4.45,1.4,{car:1}),T('carro2','Carro',.97,-10.5,3.03,-4.45,1.4,{car:1}),T('carro3','Carro',6.9,-11,8.96,-4.95,1.4,{car:1}),
  ...pillars.map((b,i)=>T('pilar'+i,'Pilar de tijolo',...b,H)),...posts.map((b,i)=>T('poste'+i,'Pilar do alpendre',...b,2.6))],
 container:[15.55,-21.1,20.45,-8.9],pad:[13,-22,23,-8],vent:[-25.5,16],power:[-25,-16.2],
 slab:[[-31,-6.2,-6.4,-3.4],[-6.4,-3.6,12.2,-1.6],[5,-16,12.2,-3.6]],
 drive:[[-9.5,-1.6,13,12],[-3.6,12,3.6,F],[13,-8,21,8]],
 yard:[...[[-20,2],[-16.4,3.6],[-36,-19],[-37,5],[-33,20],[-20,19],[11,20.5],[21.5,18],[-4,-20.5],[-22,-21]].map(([x,y])=>T('tree','Árvore',x-.3,y-.3,x+.3,y+.3,2.8,{tree:1})),
  ...[[-28,-1,-24,.2],[-23,9,-18,9.8],[-17.4,5.6,-16.2,9],[-9,17.5,-7.8,21.5],[10.6,12.6,11.6,16.6],[-31.5,14,-27.5,15],[14,10,18,11]].map(b=>T('bush','Arbusto',...b,1.5,{green:1})),
  T('low','Fardos de palha',-5.6,16.5,-4.2,19.5,1.1),T('low','Canteiro de pedra',-9.8,5,-8.6,8,.9),T('low','Bebedouro dos cavalos',-13.5,11,-10.5,12,.9),T('low','Fardos de palha',-14.4,.6,-13,2,1.1),T('low','Vedação do cavalo',12.2,12.5,15.5,12.9,1.2),T('low','Fardos de palha',6.4,18.4,7.8,21,1.1),T('low','Canteiro de pedra',12.9,5.4,14.1,8,.9),T('low','Fardos de palha',12.9,-1.6,14.2,-.2,1.1),T('low','Fardos de palha',-9.8,11.2,-8.4,13.2,1.1),T('low','Carroça velha',21.3,1.5,23.1,4.5,1.3),T('low','Lenha',-35,-12,-34,-8,1.1),T('low','Bidões',-14,-19.4,-12,-18.4,1.1),T('low','Pneus',1,-19.6,3,-18.4,1.1),T('low','Vedação do cavalo',-36,-2,-35.6,3,1.2),T('tank','Depósito de água',-39.4,-22.6,-36.8,-20,2.4)],
 devices:[[3.1,F-.8,'Portão'],[-10.2,-5.9,'Porta da entrada'],[15.2,-8.6,'Contentor'],[-.7,-3.3,'Garagem'],[-7,-16.3,'Porta da cozinha'],[-31.4,-12.2,'Porta da esquerda'],[-16.6,-5.9,'Porta do escritório']],
 units:[{id:'A',x:-9.4,y:-20,label:'Atrás da casa'},{id:'B',x:-26.4,y:-16.4,label:'Ao lado da caixa da luz'},{id:'C',x:-36.2,y:-19.4,label:'Junto ao depósito de água'},{id:'D',x:3.4,y:-15.4,label:'Ao lado da estante do armazém'},{id:'E',x:3.2,y:-12.2,label:'Armário das ferramentas'},{id:'F',x:11.2,y:-15,label:'Pilar do telheiro'}],
 // on a wall: [x, y, which way it faces, name]. Own axes, as the rest.
 terminals:[[-6.4,-10.25,'-x','Sala, ao lado da porta da garagem'],[-25.65,-6.4,'-y','Quarto grande, entre a janela e a porta'],[-27,-11.4,'-y','Quarto pequeno, parede do meio']],
 keys:[-10.15,-6.4,'-y','Chaveiro, ao lado da porta da entrada'],siren:[-9,-9.7,'Cumeeira do telhado'],
 cameras:[[-6.6,-3.4,'+y','Canto da garagem, vê o portão da rua'],[11.6,-4,'+x','Pilar do telheiro, vê o contentor']],
 guards:[[-5.2,21.5,'Junto ao portão'],[13.6,-6.4,'Junto ao contentor'],[-19.4,-5,'Alpendre'],[-19.2,-13.6,'Sala dos guardas'],[-11,-9.6,'Sala'],[-.7,-10.4,'Garagem']],
 routes:[
  {name:'Pela entrada',to:'escritório',via:[[0,F+1.4],[-3,16],[-7.2,10.4],[-11.4,-1],[-11.4,-7.6],[-15.4,-8.8],[-18,-8.8],[-21.6,-7.6]]},
  {name:'Pelo alpendre, direto ao escritório',to:'escritório',via:[[0,F+1.4],[-13.6,12],[-17.8,-1],[-17.8,-7.4],[-21.6,-7.6]]},
  {name:'Pela garagem',to:'armazém',via:[[0,F+1.4],[-3,16],[-7,9.6],[-6.4,3],[-1.4,-2],[-1.4,-5],[-.7,-10.8],[-4.6,-11.6],[-4.6,-14],[-1.4,-14.4]]},
  {name:'Pelo telheiro',to:'armazém',via:[[0,F+1.4],[5.4,18.6],[10,13.6],[12.2,6.6],[10,-3],[9.9,-11],[4,-11],[-4.6,-11.4],[-4.6,-14],[-1.4,-14.4]]},
  {name:'Por trás, pela cozinha',to:'armazém',via:[[0,F+1.4],[5.4,18.6],[10,13.6],[12.4,6.6],[12.4,0],[12.3,-14],[8,-18],[-8.4,-18],[-8.4,-14.4],[-5,-14.3],[-1.4,-14.4]]},
  {name:'Pela esquerda, pelos quartos',to:'escritório',via:[[0,F+1.4],[-22,14],[-33,0],[-33,-13.6],[-29.4,-13.4],[-29.4,-10.6],[-26,-8.8],[-21.6,-7.6]]},
  {name:'Direto ao contentor',to:'porão',via:[[0,F+1.4],[5.4,18.6],[12.2,13],[17.5,-4],[18,-9.6]]}]};
const mv=b=>[b[0],+(b[1]+DY).toFixed(3),b[2],+(b[3]+DY).toFixed(3)],pt=q=>[q[0],+(q[1]+DY).toFixed(3),...q.slice(2)],bx=t=>({...t,box:mv(t.box)});
export const house={...own,lot:mv(own.lot),walls:own.walls.map(w=>({...bx(w),op:w.box[2]-w.box[0]>w.box[3]-w.box[1]?w.op:w.op.map(o=>({...o,at:+(o.at+DY).toFixed(3)}))})),rooms:own.rooms.map(bx),things:own.things.map(bx),yard:own.yard.map(bx),roofs:own.roofs.map(mv),slab:own.slab.map(mv),drive:own.drive.map(mv),
 container:mv(own.container),pad:mv(own.pad),vent:pt(own.vent),power:pt(own.power),devices:own.devices.map(pt),guards:own.guards.map(pt),siren:pt(own.siren),keys:pt(own.keys),terminals:own.terminals.map(pt),cameras:own.cameras.map(pt),units:own.units.map(u=>({...u,y:+(u.y+DY).toFixed(3)})),routes:own.routes.map(r=>({...r,via:r.via.map(pt)}))};
export const LOT=house.lot;
const lotWalls=L=>{const [a,b,c,e]=L;return [wall(a,b,c,b+.35),wall(a,b,a+.35,e),wall(c-.35,b,c,e),wall(a,e-.35,c,e,[{at:0,w:5,z0:0,z1:3,kind:'gate',id:'Portão da rua'}])]};
export function solids(p=house,{lot=true}={}){const out=[],r=v=>Math.round(v*1000)/1000;
 for(const w of [...p.walls,...(lot?lotWalls(p.lot):[])]){const [x0,y0,x1,y1]=w.box,X=x1-x0>y1-y0,end=X?x1:y1;let a=X?x0:y0;const push=(s,e,z0,z1,type='wall')=>{if(e-s>1e-6&&z1-z0>1e-6)out.push({b:X?[r(s),y0,r(e),y1]:[x0,r(s),x1,r(e)],z0,z1,type})};
  for(const o of [...w.op].sort((m,n)=>m.at-n.at)){push(a,o.at-o.w/2,0,w.h);push(o.at-o.w/2,o.at+o.w/2,0,o.z0);push(o.at-o.w/2,o.at+o.w/2,o.z1,w.h);if(o.kind==='window')push(o.at-o.w/2,o.at+o.w/2,o.z0,o.z1,'glass');a=o.at+o.w/2}push(a,end,0,w.h)}
 for(const t of [...p.things,...(lot?p.yard:[])])out.push({b:t.box,z0:0,z1:t.h,type:t.car?'car':'thing',tree:t.tree,id:t.id});
 for(const b of p.roofs)out.push({b,z0:H,z1:H+.2,type:'roof'});
 const c=p.container;if(lot)out.push({b:[c[0],c[1],c[0]+.2,c[3]],z0:0,z1:2.9,type:'wall'},{b:[c[2]-.2,c[1],c[2],c[3]],z0:0,z1:2.9,type:'wall'},{b:[c[0],c[1],c[2],c[1]+.2],z0:0,z1:2.9,type:'wall'},{b:c,z0:2.9,z1:3,type:'roof'});
 out.push({b:[-80,-80,80,80],z0:-1,z1:0,type:'floor'});return out}
