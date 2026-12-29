() => {
 const paper=document.createElement('canvas')
 paper.width=paper.height=512
 const ctx=paper.getContext('2d')
 let seed=127
 function random(){seed=(1664525*seed+1013904223)>>>0;return seed/4294967296}
 const noise=ctx.createImageData(512,512)
 for(let i=0;i<noise.data.length;i+=4){
 const t=80+random()*175
 noise.data.set([t,t,t,random()*38],i)
 }
 ctx.putImageData(noise,0,0)
 for(let i=0;i<2200;i++){
 const x=random()*512,y=random()*512
 ctx.strokeStyle='rgba(64,54,39,'+random()*.12+')'
 ctx.lineWidth=random()*.9;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+random()*7-3,y+random()*4-2);ctx.stroke()
 }
 return paper.toDataURL()
}
