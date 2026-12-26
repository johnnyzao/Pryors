const inkImages={};
for(const name of ['ferry','wardrobe','T_InkLoop']){
 const image=inkImages[name]=new Image();
 image.onload=()=>draw();image.src=name+(name.startsWith('T_')?'.png':'.svg');
}
const motifs={
 bank:['M-11 -5L0 -11 11 -5V-3H-11ZM-9 -2H9V7H11V10H-11V7H-9Z','M-6 -1V6M-2 -1V6M2 -1V6M6 -1V6M-9 7H9M-2 -6H2'],
 gem:['M-11 -4L-6 -9H6L11 -4 0 9Z','M-10 -4H10M-5 -4L0 8 5 -4 0 -9Z M-11 3H-7M-9 1V5'],
 police:['M-11 -6L-2 -11 10 -7V7L1 11 -11 7Z','M-10 -6L1 -2 10 -6M1 -2V10M4 1V5M7 0V4M-5 -1L-4 1 -2 1 -4 3 -3 5 -5 4 -7 5 -6 3 -8 1 -6 1Z','#42b9ef'],
 cross:['M-11 -3H-6V-9H6V-3H11V9H-11Z','M0 -7V-1M-3 -4H3M-8 1V3M-5 1V3M5 1V3M8 1V3M-1 9V5H1V9'],
 screen:['M-11 -8H6V5H0V7H3V9H-8V7H-5V5H-11ZM5 -3H11V9H5Z','M-9 -6H4V2H-9ZM-7 0L-3 -4M7 6H9'],
 shop:['M-10 -2L-7 -9H7L10 -2V1H8V9H-8V1H-10Z','M-5 -7L-6 -2M0 -7V-2M5 -7L6 -2M-9 0H9M-5 9V3H-1V9M2 3H5V5H2Z'],
 pawn:['M-10 -3L-2 -10H8L10 0 1 10Z','M5 -6H6M-4 -1L1 4M-4 3L1 -2'],
 house:['M-10 -1L0 -10 5 -6V-9H8V-3L11 -1V1H8V9H-8V1H-10Z','M-5 1H-2V4H-5ZM2 9V2H5V9'],
 tower:['M-8 -7H-3V-10H4V-7H8V8H10V10H-10V8H-8Z','M-5 -4V-2M0 -4V-2M5 -4V-2M-5 1V3M0 1V3M5 1V3M0 10V6'],
 fuel:['M-9 9V-9H3V9ZM3 -1H6V5Q9 7 9 4V-2L6 -5V-8L11 -3V5Q10 10 5 8L4 2H3Z','M-6 -6H0V-1H-6Z'],
 warehouse:['M-11 -4L0 -10 11 -4V9H-11Z','M-7 9V-2H7V9M-5 1H5M-5 4H5'],
 box:['M-9 -5L0 -10 9 -5V5L0 10 -9 5Z','M-9 -5L0 -1 9 -5M0 -1V9M-5 -7L4 -3V1','#c4f756'],
 entry:['M-8 -9H8V9H-8V6H5V-6H-8ZM-11 -1H-4V-5L2 0 -4 5V1H-11Z','','#206581'],
 cash:['M-1 -11H2V-8Q8 -7 7 -3H3Q1 -7 -3 -5Q-5 -3 1 -2Q12 1 5 7L2 8V11H-1V8Q-7 7 -7 3H-3Q0 7 3 4Q4 2 -1 2Q-13 -2 -5 -7L-1 -8Z','','#c4f756'],
 bag:['M-8 -5H8L10 9H-10ZM-5 -4Q-5 -14 3 -9L5 -4Z','M-4 -5Q-4 -12 3 -7L4 -5M-4 1Q0 7 4 1','#c4f756']
};
function inkMarker(c,a,size,active,marked){
 const icon=({2:'wardrobe',5:'bag',7:'warehouse',9:'pawn',14:'bag',19:'tower',20:'tower'})[a.i]||a.icon;
 const u=size/24*(active?1.17:1)*(icon==='police'||icon==='bank'?1.24:icon==='entry'?.75:1);
 c.scale(u,u);c.lineJoin='round';c.lineCap='round';
 if(active||marked){c.fillStyle=marked?'#ffc01a':'#fff4c2';c.beginPath();c.arc(0,0,15,0,7);c.fill();c.drawImage(inkImages.T_InkLoop,-20,-19,40,38)}
 if(icon==='dock'||icon==='wardrobe'){
 const img=inkImages[icon==='dock'?'ferry':icon];
 if(img.naturalWidth){c.shadowColor='#fff';c.shadowBlur=2;for(let i=0;i<3;i++)c.drawImage(img,-14,-14,28,28)}return;
 }
 const [outline,detail,fill]=motifs[icon],path=new Path2D(outline);
 c.strokeStyle='#fffcf4';c.lineWidth=3.7;c.stroke(path);c.fillStyle=fill||'#11191e';c.fill(path);
 c.strokeStyle='#11191e';c.lineWidth=1.55;c.stroke(path);
 c.strokeStyle=fill?'#11191e':'#fffcf4';c.lineWidth=1.45;c.stroke(new Path2D(detail));
}
function neighbourhoods(c,X,Y){
 const labels=[['Porto',250,-156],['Gaia',739,-258],['Middle Island',642,609],['Ribeira',363,185],['Cathedral',201,151],['Monastery',659,-183],['Cellars',759,34],['Waterfront',635,208],['Tower',266,312],['Square',198,-25],['Garden',621,-142],['Wharf',373,296],['Bridge',354,-28],['Pipes',756,269]];
 c.save();c.lineJoin='round';
 for(let i=0;i<labels.length;i++){
 if(i>=9&&s<1.6||i>=3&&s<.57||i===7&&s<.8||i===8&&s<.8)continue;
 const [name,x,y]=labels[i],large=i<3,px=large?Math.min(49,33*s+9):Math.min(38,12+11*s);
 c.font=large?px+'px G':'italic '+px+'px B';const word=large?name:name.toUpperCase();
 const width=c.measureText(word).width;
 const xx=X(x),yy=Y(y);if(xx+width/2<0||xx-width/2>w||yy<0||yy>h)continue;
 c.lineWidth=large?3:2.6;c.strokeStyle=large?'#14373ca3':'#32292290';c.fillStyle=large?'#fff9e9':'#fffaf0ea';
 c.strokeText(word,xx,yy);c.fillText(word,xx,yy);
 }
 c.restore();
}
