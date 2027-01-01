const bankPieces=new Set([88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 148, 149, 150, 151, 152, 153, 68, 69, 77, 78])
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const sharp=require('sharp'),shadows=require('./shadow.cjs')
process.chdir(__dirname)
const inventory='Art/HUD/Inventory', equipment='Equipment'
const jobs=[]
pair('Adrenaline',inventory+'/T_Field_22')
pair('Regenerator',inventory+'/T_Field_23')
pair('Monstro',inventory+'/T_Field_24')
add('Armor plate',equipment+'/ArmorPlate/V3Adaptive/T_Field_19')
add('Armor plate',equipment+'/ArmorPlate/T_Supply_ArmorPlate_Card',-1)
function add(item,target,rank=null){
  jobs.push({item,target,rank})
}
function pair(item,target){
  add(item,target)
  add(item,target+'_Card',-1)
}
for(const line of fs.readFileSync('heists.txt','utf8').trim().split(/\r?\n/)){
  const [id,...words]=line.split(' ')
  add(words.join(' '),inventory+'/T_Field_'+id)
}
for(const [id,item] of Object.entries({18:'Cocaine',20:'Syringe',64:'Silk',65:'Watch',66:'Bag'}))
  add(item,inventory+'/T_Field_'+id)
for(const n of ['5k','10k','25k'])add(n,inventory+'/Cash/T_Cash_'+n)
for(const n of ['Pistol','Rifle','Shotgun','SMG','Sniper'])pair(n,equipment+'/Ammo/Icons2D/T_Ammo_'+n)
for(const n of ['Glare','Kelp','Mist','Tremor'])pair(n,'Caldera/Icons2D/T_Grenade_'+n)
for(const [item,target] of Object.entries({'Repair kit':'RepairKit/HD/T_Field_13','Medic kit':'MedicKit/Icons2D/V3Adaptive/T_Supply_MedicKit',Pills:'Pills/Icons2D/T_Supply_Painkillers'}))add(item,equipment+'/'+target)
for(const [item,target] of Object.entries({'Repair kit':'RepairKit/HD/T_Supply_RepairKit_Card',Cocaine:'Cocaine/Icons2D/T_Supply_Cocaine_Card','Medic kit':'Medical/Icons2D/T_Supply_MedicKit_Card',Pills:'Medical/Icons2D/T_Supply_Pills_Card',Syringe:'Medical/Icons2D/T_Supply_Syringe_Card'}))add(item,equipment+'/'+target,-1)
for(const [item,tiers] of Object.entries({Pouch:[3,4,5],Vest:[1,3,4,5],Duffel:[1,3,4,5]})){
  const base=(item==='Pouch'?inventory:equipment)+'/'+item+'/T_'+item
  add(item,base+(item==='Duffel'?'_Icon2D':''))
  for(const tier of tiers)add(item,base+'_'+tier,tier)
}
const guns={'PX9-S':'usps','Desert Hawk':'deagle',MX7:'mp7_MX7','VX-9':'superi_smg','R-880':'pump_shotgun','GR-12':'drum_shotgun','KA-47':'ak47','MK4-A':'m4_MK4A',AWX:'awp'}
Object.assign(guns,{'R-38':'R38','T-45':'T45','LB-6':'LB6','G-200':'G200'})
const grades={'PX9-S':4,'Desert Hawk':4,MX7:3,'VX-9':4,'R-880':3,'GR-12':1,'KA-47':3,'MK4-A':1,AWX:4,'R-38':1,'T-45':3,'LB-6':5,'G-200':5}
for(const [item,r] of Object.entries(grades)){
  const id=item.replace(/[ -]/g,'')
  if(!['R38','T45','LB6','G200'].includes(id))add(item,'Art/HUD/Hotbar/V3Adaptive/T_Hotbar_'+id)
  // The other approved ranks that already have a card, such as the ones of the special finishes.
  for(const rank of [1,3,4,5])if(rank===r||fs.existsSync('Textures/T_Weapon_'+id+'_'+rank+'.png'))
    add(item,inventory+'/Weapons/V3Adaptive/T_Weapon_'+id+'_'+rank,rank)
}
// Weapons with parts for each level, with the height of their frame. One frame and one scale, so the weapon keeps its
// size from level to level. The cutouts are the file of the weapon with _L0, _L1 and _L2.
const levels={'VX-9':234,'R-880':190,'R-38':326,'KA-47':236,'G-200':212,'GR-12':238,'MX7':282,'T-45':212,'MK4-A':262,'AWX':185,'LB-6':238,'Desert Hawk':268,'PX9-S':356}
for(const item of Object.keys(levels))for(const n of [0,1,2]){
  guns[item+' L'+n]=guns[item]+'_L'+n
  add(item+' L'+n,'Art/HUD/Hotbar/V3Adaptive/T_Hotbar_'+item.replace(/[ -]/g,'')+'_L'+n)
}
const palette=[
  ['101418','323d48','7a8b9c','c3d2df'],
  ['0b160b','255717','57d12e','67f835'],
  ['140c1b','4f2a5c','bf63d7','e375ff'],
  ['140c1b','4f2a5c','bf63d7','e375ff'],
  ['16110b','594015','d79928','ffb52e'],
  ['160a0d','592120','d74c44','ff5a4f']
]
async function render({item,target,rank},icon){
  const card=rank!==null,wide=target.includes('/Weapons/')
  const large=target.endsWith('T_Supply_RepairKit_Card')||target.endsWith('T_Supply_ArmorPlate_Card')||target.includes('/Cash/')
  const dimensions=await sharp(icon).metadata()
  const cutout=target.includes('/Hotbar/'),framed=/ L\d$/.test(item)
  const width=wide||large||cutout?512:256
  const height=framed?levels[item.slice(0,-3)]:cutout?Math.round(512*dimensions.height/dimensions.width):large?512:256
  if(framed)assert(dimensions.width<=512&&dimensions.height<=height,item+' needs a frame of '+dimensions.height)
  const image=await sharp(icon).resize(width,height,{fit:'contain',background:'#00000000',withoutEnlargement:framed}).png().toBuffer()
  const file='Textures/'+target.split('/').pop()+'.png'
  // Preserve the tested framing and small-slot contrast of the bank collection.
  const bankId=Number(target.split('/T_Field_')[1])
  if(bankPieces.has(bankId)){
    let result=image
    if([89, 93, 94, 95, 148, 149, 150, 151, 68].includes(bankId)){
      const fine=await sharp(image).blur(1.38).raw().toBuffer()
      const wide=await sharp(image).blur(5).raw().toBuffer()
      for(let i=0;i<fine.length;i+=4){
        for(let k=i;k<i+3;k++)fine[k]=Math.max(0,Math.min(255,Math.round(fine[k]+.48*(fine[k]-wide[k]))))
      }
      result=await sharp(fine,{raw:{width,height,channels:4}}).png().toBuffer()
    }
    fs.writeFileSync(file,result)
  }else if(!card)fs.writeFileSync(file,image)
  else{
    const [top,mid,low,edge]=rank<0?['10151d','1c2736','38475a','647990']:palette[rank]
    const svg=`<svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="#${top}"/><stop offset="60%" stop-color="#${mid}"/><stop offset="100%" stop-color="#${low}"/></linearGradient></defs><rect width="100%" height="${height}" fill="url(#g)"/><rect width="100%" y="${height-3}" height="3" fill="#${edge}"/></svg>`
    await sharp(Buffer.from(svg)).composite([{input:image}]).png().toFile(file)
  }
  return {item,target,file,width,height,...framed&&{framed}}
}
// Level of a weapon: one, two or three dry strokes, 27 units wide in a square of 36.
const strokes=['M3.6 1.2C4.8 1 5.6 1.4 5.5 2.6L4.6 14.6C4.5 16 2.4 16.4 2.3 15Z','M10 .8C11.4 .5 12 1.2 11.8 2.4L10.7 15C10.5 16.6 8.7 16.4 8.7 15Z','M16.4 1.4C17.6 .8 18.6 1.6 18.3 2.8L16.8 14.4C16.6 16 14.6 16.2 14.7 14.7Z']
async function level(n){
  const target=inventory+'/Weapons/Levels/T_Level_'+n,file='Textures/T_Level_'+n+'.png'
  const shapes=(extra)=>`<g ${extra} transform="scale(3.5556) translate(4.35 4.35) scale(1.3)">${strokes.slice(0,n).map(d=>`<path d="${d}"/>`).join('')}</g>`
  await sharp(Buffer.from(`<svg width="128" height="128" xmlns="http://www.w3.org/2000/svg"><defs><filter id="b" filterUnits="userSpaceOnUse" x="-10" y="-10" width="50" height="50"><feGaussianBlur stdDeviation="1.5"/></filter></defs>${shapes('filter="url(#b)" stroke="#000" stroke-width="1.4"')}${shapes('fill="#f2eee6"')}</svg>`)).png().toFile(file)
  return {target,file,width:128,height:128}
}
async function build(){
  fs.mkdirSync('Textures',{recursive:true})
  // Item names on the command line draw only those and leave the other files and textures.json alone.
  const only=process.argv.slice(2)
  const items=new Set(jobs.map(j=>j.item).filter(n=>!only.length || only.includes(n))),output=[]
  assert(only.every(n=>items.has(n)),'Unknown item')
  for(const item of items){
    const {data,info}=await sharp(guns[item] ? '../../../Equipment/Weapons/Icons2D/cutouts/'+guns[item]+'.png' : path.join('Originals',item+'.png')).resize(432,432,{fit:'inside'}).png().toBuffer({resolveWithObject:true})
    const icon=await shadows.icon(data,info,item)
    for(const job of jobs.filter(j=>j.item===item)){
      const id=Number(job.target.split('/T_Field_')[1])
      const framed=bankPieces.has(id)
        ? await sharp(icon).extend({top:2,left:2,bottom:2,right:2,background:'#00000000'}).png().toBuffer()
        : icon
      output.push(await render(job,framed))
    }
  }
  if(!only.length)for(const n of [1,2,3])output.push(await level(n))
  assert.equal(new Set(output.map(o=>o.file)).size,output.length)
  if(!only.length)fs.writeFileSync('textures.json',JSON.stringify(output,null,2)+'\n')
  console.log(items.size,'items',output.length,'textures')
}
build().catch(e=>{console.error(e);process.exitCode=1})


