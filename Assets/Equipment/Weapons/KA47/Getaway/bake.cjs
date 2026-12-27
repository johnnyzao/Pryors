// Run from the project root. Capture the approved Three.js set without changing the preview.
const fs=require('node:fs'),path=require('node:path');
const base=path.resolve(process.argv[2]||'output/ka47-getaway');
const {chromium}=require(require.resolve('playwright-core',{paths:[process.cwd(),path.resolve('output/flash-confirmation-qa')]}));
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-webgl']});
 try{
  const page=await browser.newPage();
  page.on('console',m=>{if(m.type()==='error')console.error(m.text())});
  page.on('pageerror',console.error);
  await page.route('http://localhost:18677/**',async route=>{
   const name=decodeURIComponent(new URL(route.request().url()).pathname.slice(1))||'index.html';
   const file=path.resolve(base,name);
   if(!file.startsWith(base+path.sep))return route.abort();
   if(name==='special.js')return route.fulfill({contentType:'text/javascript',body:fs.readFileSync(file,'utf8')+'\nexport {common,bodyInk,magInk,art};'});
   if(name==='collection.js')return route.fulfill({contentType:'text/javascript',body:fs.readFileSync(file,'utf8').replace('window.openCollection();','window.pipeline={renderer,get,scene};')});
   return route.fulfill({path:file});
  });
  await page.goto('http://localhost:18677/',{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.pipeline!==undefined);
  await page.exposeFunction('saveSheet',(name,encoded)=>{
   if(!['T_Getaway','T_GetawayORM','T_GetawayFilm'].includes(name))throw Error(name);
   const data=Buffer.from(encoded.split(',')[1],'base64');
   console.log(name,data.length);fs.writeFileSync(path.join(__dirname,name+'.png'),data);
  });
  await page.evaluate(async()=>{
   const T=await import('three'),{art,common,magInk,bodyInk}=await import('./special.js'),{makeFilm}=await import('./cinema.js');
   const {renderer,get,scene}=window.pipeline;
   const [sheet,stern,ka]=await Promise.all([art,get('Stern'),get('KA47')]);
   const film=makeFilm(renderer,stern,scene.environment);
   const mesh=ka.getObjectByName('KA47_body_L0'),mag=ka.getObjectByName('KA47_mag_L0');
   const base=mesh.material.map,orm=mesh.material.roughnessMap;
   if(!base||!orm)throw Error('Missing KA-47 sheets');
   const U={printArt:{value:sheet},picture:{value:film.texture},frameNo:{value:0},strike:{value:0},glint:{value:0},leader:{value:0},sideSign:{value:1},baseTex:{value:base},ormTex:{value:orm},passNo:{value:0}};
   const stage=new T.Scene(),camera=new T.Camera();
   const shader=(ink,flat)=>new T.ShaderMaterial({uniforms:U,side:T.DoubleSide,depthTest:false,depthWrite:false,
    vertexShader:`varying vec3 localP;varying vec3 localN;varying vec2 coord;
    void main(){coord=uv; localP=position;localN=normal;
     gl_Position=vec4(uv*2.-1.,0.,1.);}`,
    fragmentShader:common+`
    varying vec2 coord;
    uniform sampler2D baseTex,ormTex;
    uniform float passNo,sideSign;
    vec3 encodeRGB(vec3 x){return mix(12.92*x,1.055*pow(max(x,vec3(.00001)),vec3(1./2.4))-.055,step(.0031308,x));}
    void main(){
     ivec2 texel=ivec2(coord*2048.);
     vec4 diffuseColor=texelFetch(baseTex,texel,0);
     ${flat?'float u=clamp((coord.x*256.-8.)/240.,0.,1.);float v=clamp((coord.y*512.-12.)/488.,0.,1.);float mask=1.;'+ink.slice(ink.indexOf('vec2 uv=')).replace('localP.z<0.','sideSign<0.').replace('holes);','0.);'):ink}
     vec3 silver=pow(max(ink,vec3(0.)),vec3(1.09))*.87;
     vec3 raw=texelFetch(baseTex,texel,0).rgb;
     vec3 result=mix(raw,silver,mask);
     vec3 packedORM=texelFetch(ormTex,texel,0).rgb;
     packedORM.gb=mix(packedORM.gb,vec2(.46,.10),mask);
     gl_FragColor=vec4(passNo<.5?encodeRGB(result):packedORM,1.);
    }`});
   const target=(w,h)=>new T.WebGLRenderTarget(w,h,{depthBuffer:false});
   renderer.setClearColor(0,0);
   const tile=target(256,512),map=target(2048,2048);
   const flat=new T.Mesh(new T.PlaneGeometry(2,2),shader(magInk,true));flat.frustumCulled=false;stage.add(flat);
   const canvas=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
   const atlas=canvas(2048,4096),ctx=atlas.getContext('2d',{alpha:false});
   const render=(buffer)=>{
    const {width:w,height:h}=buffer,bytes=new Uint8Array(w*h*4);
    renderer.setRenderTarget(buffer);renderer.render(stage,camera);renderer.setRenderTarget(null);
    renderer.readRenderTargetPixels(buffer,0,0,w,h,bytes);
    return new ImageData(new Uint8ClampedArray(bytes.buffer),w,h);
   };
   await new Promise(resolve=>{T.DefaultLoadingManager.onLoad=resolve;setTimeout(resolve,1400)});
   const seen=new Set();
   for(let id=0;id<64;id++){
    const f=id<31?id:id<61?id-30:0;
    U.sideSign.value=id>=31&&id<61?-1:1;
    U.leader.value=id>=61?(63.5-id)/3:0;U.frameNo.value=f;
    film.expose(f);
    const pixels=render(tile);ctx.putImageData(pixels,(id%8)*256,(id>>3)*512);
    let code=0;for(let i=0;i<pixels.data.length;i+=64)code=Math.imul(code+pixels.data[i],16777619);
    seen.add(code);
   }
   if(seen.size!==64)throw Error('Non-unique cells: '+seen.size);
   await window.saveSheet('T_GetawayFilm',atlas.toDataURL());
   stage.clear();U.leader.value=0;U.frameNo.value=0;U.sideSign.value=1;film.expose(0);
   for(const [source,ink] of [[mesh,bodyInk],[mag,magInk]]){
    const baked=new T.Mesh(source.geometry,shader(ink,false));baked.frustumCulled=false;stage.add(baked);
   }
   for(const [name,n] of [['T_Getaway',0],['T_GetawayORM',1]]){
    U.passNo.value=n;
    const image=render(map),data=new Uint32Array(image.data.buffer);
    const w=2048,region=new Uint8Array(data.length);
    // Dilate UV islands one texel at a time for lower mip levels.
    for(let i=0;i<data.length;i++)region[i]=data[i]>>>24?1:0;
    for(let step=1;step<=12;step++){
     for(let i=0;i<region.length;i++){
      if(region[i])continue;
      let j=region[i-1]===step?i-1:region[i+1]===step?i+1:region[i-w]===step?i-w:region[i+w]===step?i+w:-1;
      if(j>=0){data[i]=data[j];region[i]=step+1;}
     }
    }
    const c=canvas(w,w),paint=c.getContext('2d');
    paint.drawImage((n?orm:base).image,0,0);
    const original=new Uint32Array(paint.getImageData(0,0,w,w).data.buffer);
    for(let i=0;i<region.length;i++)if(!region[i])data[i]=original[i]|0xff000000;
    paint.putImageData(image,0,0);
    await window.saveSheet(name,c.toDataURL());
   }
  });
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
