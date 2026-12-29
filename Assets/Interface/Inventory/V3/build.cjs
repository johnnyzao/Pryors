const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const sharp=require('sharp'),{shadow}=require('./shadow.cjs')
process.chdir(__dirname)
const inventory='Art/HUD/Inventory', equipment='Equipment'
const jobs=[]
pair('Adrenaline',inventory+'/T_Field_22')
pair('Regenerator',inventory+'/T_Field_23')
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
  add(item,inventory+'/Weapons/V3Adaptive/T_Weapon_'+id+'_'+r,r)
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
  const cutout=target.includes('/Hotbar/')
  const width=wide||large||cutout?512:256
  const height=cutout?Math.round(512*dimensions.height/dimensions.width):large?512:256
  const image=await sharp(icon).resize(width,height,{fit:'contain',background:'#00000000'}).png().toBuffer()
  const file='Textures/'+target.split('/').pop()+'.png'
  if(!card)fs.writeFileSync(file,image)
  else{
    const [top,mid,low,edge]=rank<0?['10151d','1c2736','38475a','647990']:palette[rank]
    const svg=`<svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="#${top}"/><stop offset="60%" stop-color="#${mid}"/><stop offset="100%" stop-color="#${low}"/></linearGradient></defs><rect width="100%" height="${height}" fill="url(#g)"/><rect width="100%" y="${height-3}" height="3" fill="#${edge}"/></svg>`
    await sharp(Buffer.from(svg)).composite([{input:image}]).png().toFile(file)
  }
  return {item,target,file,width,height}
}
async function build(){
  fs.mkdirSync('Textures',{recursive:true})
  // Item names on the command line draw only those and leave the other files and textures.json alone.
  const only=process.argv.slice(2)
  const items=new Set(jobs.map(j=>j.item).filter(n=>!only.length || only.includes(n))),output=[]
  assert(only.every(n=>items.has(n)),'Unknown item')
  for(const item of items){
    const {data,info}=await sharp(guns[item] ? '../../../Equipment/Weapons/Icons2D/cutouts/'+guns[item]+'.png' : path.join('Originals',item+'.png')).resize(432,432,{fit:'inside'}).png().toBuffer({resolveWithObject:true})
    const {input}=await shadow(data,info,item)
    let icon
    if(guns[item] || item==='Syringe'){
      // Keep the full shadow crop so the silhouette retains its original size.
      const bounds=await sharp(input).trim({threshold:4}).png().toBuffer({resolveWithObject:true})
      const {width,height,trimOffsetLeft,trimOffsetTop}=bounds.info
      const light=await shadow(data,info,item,true)
      icon=await sharp(light.input).extract({left:-trimOffsetLeft,top:-trimOffsetTop,width,height}).png().toBuffer()
    }else icon=await sharp(input).trim({threshold:4}).png().toBuffer()
    for(const job of jobs.filter(j=>j.item===item))output.push(await render(job,icon))
  }
  assert.equal(new Set(output.map(o=>o.file)).size,output.length)
  if(!only.length)fs.writeFileSync('textures.json',JSON.stringify(output,null,2)+'\n')
  console.log(items.size,'items',output.length,'textures')
}
build().catch(e=>{console.error(e);process.exitCode=1})


