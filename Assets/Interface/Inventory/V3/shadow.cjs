const sharp=require('sharp'),assert=require('assert')
const sizes=require('./sizes.json')
// How large an item is drawn in the field inventory, against an item of one cell. The shadow divides by it, so
// every icon shows the same shadow in screen pixels. Exceptions carry their own number in sizes.json.
const drawn={'1x1':1,'2x1':1.28,'1x2':1.28,'2x2':2.57,'3x2':2.92,worn:1.97,weapon:3.26}
function drawnSize(item){
 const size=sizes[item],value=typeof size==='number'?size:drawn[size]
 assert(value>0,item+' needs its grid size in sizes.json')
 return value
}
const samples=[]
async function shadow(data,info,n,times=1){
 const {width:w,height:h}=info,D=Math.max(w,h),p=Math.ceil(D*.16),W=w+2*p,H=h+2*p
 const alpha=await sharp(data).ensureAlpha().extractChannel(3).raw().toBuffer()
 const dist=new Float32Array(W*H).fill(1e5)
 for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(alpha[y*w+x]>=96)dist[(y+p)*W+x+p]=0
 for(const sign of [1,-1]){
  const v=sign*W
  for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){
   const j=y*W+x,i=sign===1?j:W*H-1-j
   dist[i]=Math.min(dist[i],dist[i-v]+1,dist[i-sign]+1,dist[i-v-sign]+1.414,dist[i-v+sign]+1.414)
  }
 }
 const rgba=Buffer.alloc(W*H*4)
 const recipe={contact:.92,cast:.90},span=D/times
 const offset=Math.round(.038*span)*W+Math.round(.005*span)
 for(let i=0;i<dist.length;i++){
  const d=dist[i],q=dist[i-offset]??1e5
  const rim=Math.max(0,Math.min(1,span*.021+.5-d))
  const contact=recipe.contact*Math.exp(-1*Math.max(0,d-span*.016)**2/(2*(span*.016)**2))
  const cast=recipe.cast*Math.exp(-1*Math.max(0,q-span*.012)**2/(2*(span*.032)**2))
  const a=Math.round(255*(1-(1-rim)*(1-contact)*(1-cast)))
  if(a>2)rgba[i*4+3]=a
 }
 const result=await sharp(rgba,{raw:{width:W,height:H,channels:4}}).composite([{input:data,left:p,top:p}]).png().toBuffer()
 for(const size of [32,64]){
  const tile=await sharp(result).resize(size,size,{fit:'contain',background:'#00000000'}).png().toBuffer()
  const a=await sharp(tile).extractChannel(3).raw().toBuffer()
  assert(a.some(v=>v>200),n)
  samples.push({input:tile,left:(samples.length>>1)%9*126+(size===32?6:48),top:Math.floor(samples.length/18)*82+(82-size)/2})
 }
 return {input:result,p,recipe}
}
// The finished icon. The crop of the one-cell shadow keeps the object at the same size and place in every texture.
async function icon(data,info,item){
 const {input}=await shadow(data,info,item)
 const {width,height,trimOffsetLeft,trimOffsetTop}=(await sharp(input).trim({threshold:4}).png().toBuffer({resolveWithObject:true})).info
 const own=await shadow(data,info,item,drawnSize(item))
 return sharp(own.input).extract({left:-trimOffsetLeft,top:-trimOffsetTop,width,height}).png().toBuffer()
}
module.exports={shadow,icon,samples}


