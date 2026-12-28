// Rebuild only the four transparent trial weapons. No inventory catalogue writes.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const crypto = require('node:crypto')
const sharp = require('sharp')
const root = path.resolve(process.cwd())
const v3 = path.join(root, 'Assets/Interface/Inventory/V3')
const {shadow} = require(path.join(v3, 'shadow.cjs'))
assert.equal(sharp.versions.sharp, JSON.parse(fs.readFileSync(path.join(v3, 'package.json'))).dependencies.sharp)
const stage = __dirname
const installed = path.resolve(stage) === path.resolve(v3)
const weapons = path.join(root, 'Assets/Equipment/Weapons/Icons2D')
const src = installed ? path.join(weapons,'TrialSources') : path.join(stage,'TrialSources')
const dst = installed ? path.join(weapons,'cutouts') : path.join(stage,'cutouts')
const textures = path.join(stage,'Textures')
const archive = path.join(root,'Docs/Identity/Reference')
const sha = data => crypto.createHash('sha256').update(data).digest('hex')
const approved = ['R-38','T-45','LB-6','G-200']
const bg = [214,213,210]
sharp.concurrency(2)

async function cutout(name, id) {
  const svg = fs.readFileSync(path.join(src,name+'.svg'),'utf8')
  const png = fs.readFileSync(path.join(archive,name+'.png'))
  const clear = /<rect width="(?:100%|\d+)" height="(?:100%|\d+)" fill="#d6d5d2"\/>/gi
  assert.equal(svg.match(clear)?.length,1)
  assert(!/<script|<foreignObject|<image|\bhref\s*=\s*['"](?:file|http|javascript):/i.test(svg))
  // Only the alpha of the approved drawing is required. Skip expensive texture-only filters.
  const silhouette = svg.replace(clear,'').replace(/ filter="url\(#(?:grain|wash|brush|dust|stain)\)"/g,'')
  const mask = await sharp(Buffer.from(silhouette)).ensureAlpha().extractChannel(3).raw().toBuffer({resolveWithObject:true})
  const {data,info} = await sharp(png).ensureAlpha().raw().toBuffer({resolveWithObject:true})
  const {width:w,height:h} = info
  assert.equal(mask.info.width,w)
  assert.equal(mask.info.height,h)
  let l=w, r=-1, top=h, bottom=-1, body=0, edge=0, diff=0
  for (let i=0;i<w*h;i++) {
    const j=i*4, x=i%w, y=Math.floor(i/w)
    assert.equal(data[j+3],255)
    const d=Math.max(Math.abs(bg[0]-data[j]),Math.abs(bg[1]-data[j+1]),Math.abs(bg[2]-data[j+2]))
    let a=mask.data[i]
    // Preserve native raster grain and resolve the two rasterizers' subpixel edge differences.
    if (!d) a=0
    else if (a<255 || (d<125 && (mask.data[i-1]<252 || mask.data[i+1]<252 || mask.data[i-w]<252 || mask.data[i+w]<252))) {
      if (d<6 && a<128) a=0
      else {
        const sample=Math.min(255,Math.round(255*d/191))
        a=Math.max(Math.min(a,sample+14),Math.max(1,sample-14))
        for(let c=0;c<3;c++) a=Math.max(a,Math.ceil(255*(bg[c]-data[j+c])/bg[c]))
      }
    }
    for (let c=0;c<3;c++) {
      const px=data[j+c]
      if (!a) data[j+c]=0
      else if(a!==255) data[j+c]=Math.max(0,Math.min(255,Math.round(bg[c]+(px-bg[c])*255/a)))
      diff=Math.max(diff,Math.abs(px-Math.round(data[j+c]*a/255+bg[c]*(1-a/255))))
    }
    data[j+3]=a
    if(a>5){
      l=Math.min(l,x);r=Math.max(r,x);top=Math.min(top,y);bottom=Math.max(bottom,y)
      if(a===255)body++
      else edge++
    }
  }
  assert(Math.min(l,top,w-r-1,h-bottom-1)>=12 && body>0.08*w*h)
  assert(diff<7,'Matte reconstruction check '+name+' '+diff)
  const crop={left:l-12,top:top-12,width:r-l+25,height:bottom-top+25}
  const out=await sharp(data,{raw:{width:w,height:h,channels:4}}).extract(crop).png().toBuffer()
  fs.writeFileSync(path.join(dst,id+'.png'),out)
  return {out,source:{name,id,crop,body,edge,maxRecompositeError:diff,svg:sha(svg),approvedPNG:sha(png),cutout:sha(out)}}
}

async function make() {
  fs.mkdirSync(dst,{recursive:true})
  fs.mkdirSync(textures,{recursive:true})
  const result=[],sources=[]
  for(const name of approved){
    const id=name.replace('-','')
    const {out,source}=await cutout(name,id)
    // V3 build.cjs weapon branch. Full shadow is used only to establish bounds.
    const {data,info}=await sharp(out).resize(432,432,{fit:'inside'}).png().toBuffer({resolveWithObject:true})
    const {input}=await shadow(data,info,name)
    const {width,height,trimOffsetLeft,trimOffsetTop}=(await sharp(input).trim({threshold:4}).png().toBuffer({resolveWithObject:true})).info
    const light=await shadow(data,info,name,true)
    const icon=await sharp(light.input).extract({left:-trimOffsetLeft,top:-trimOffsetTop,width,height}).png().toBuffer()
    const bytes=await sharp(icon).resize(512,256,{fit:'contain',background:'#00000000'}).png().toBuffer()
    const leaf='T_Weapon_'+id+'_Trial'
    fs.writeFileSync(path.join(textures,leaf+'.png'),bytes)
    result.push({item:name,target:'Art/Clay/HUD/Inventory/Weapons/V3Adaptive/'+leaf,file:'Textures/'+leaf+'.png',width:512,height:256})
    sources.push({...source,texture:sha(bytes)})
    console.log(leaf,source.crop,'error',source.maxRecompositeError,light.recipe)
  }
  fs.writeFileSync(path.join(stage,'trials.json'),JSON.stringify(result,null,2)+'\n')
  fs.writeFileSync(path.join(src,'manifest.json'),JSON.stringify(sources,null,2)+'\n')
}
make().catch(err=>{console.error(err);process.exitCode=1})
