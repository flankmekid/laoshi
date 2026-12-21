// Run from the repository root with Playwright installed (or PW pointing to its package).
// The source JPEGs stay in art-inbox. Only the indexed WebP derivatives ship.
import {createRequire} from 'node:module';
import {readFileSync, mkdirSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const {chromium}=createRequire(import.meta.url)(process.env.PW || 'playwright');
const source='art-inbox/v2.5/Final-Art/';
const sha=data=>createHash('sha256').update(data).digest('hex');
const rows=readFileSync(source+'manifest.csv','utf8').trim().split(/\r?\n/).slice(1);
assert.equal(rows.length,49);
const art={backgrounds:{},cast:{},inserts:{}};
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
try {
 const page=await browser.newPage();
 for(const row of rows){
  const [id,,file,focus,digest]=row.slice(1,-1).split('","');
  const data=readFileSync(source+file);
  assert.equal(sha(data),digest.toLowerCase(),file);
  const group=['backgrounds','cast','inserts'][Number(file.slice(0,2))-1];
  const images=await page.evaluate(async ({jpeg,group,focus,id})=>{
   const img=new Image();
   img.src='data:image/jpeg;base64,'+jpeg;
   await img.decode();
   const w=img.width,h=img.height;
   function canvas(width,height){
    const c=document.createElement('canvas');
    c.width=width;c.height=height;
    const ctx=c.getContext('2d',{willReadFrequently:true});
    ctx.imageSmoothingQuality='high';
    return ctx;
   }
   function webp(ctx){
    return ctx.canvas.toDataURL('image/webp',0.91).split(',')[1];
   }
   function scale(width,height,area=w){
    const ctx=canvas(width,height);
    const x=Math.max(0,Math.min(w-area,w*focus/100-area/2));
    ctx.drawImage(img,x,0,area,h,0,0,width,height);
    return webp(ctx);
   }
   if(group==='backgrounds')return {desktop:scale(1920,1080),mobile:scale(960,540),portrait:scale(720,1280,h*9/16)};
   if(group==='inserts')return {full:scale(1200,900),thumb:scale(360,270)};
   const sprites={};
   if(w!==2496 || h!==1664)throw Error('Check sheet alignment: '+id);
   for(let i=0;i<3;i++){
    const ctx=canvas(w/3,h);
    ctx.drawImage(img,-i*w/3,0);
    const pixels=ctx.getImageData(0,0,w/3,h);
    const d=pixels.data;
    let top=h;
    for(let k=0;k<d.length;k+=4){
     const peak=Math.max(d[k],d[k+2]);
     const excess=d[k+1]-peak;
     // Key saturated green only. Preserve the olive overshirt and jade accents.
     const alpha=1-Math.max(0,Math.min(1,(excess-23)/177));
     d[k+3]=Math.round(255*alpha);
     if(excess>20)d[k+1]=Math.min(d[k+1],peak+10);
     if(alpha>.85)top=Math.min(top,Math.floor(k/4/(w/3)));
    }
    ctx.putImageData(pixels,0,0);
    const out=canvas(760,1200);
    const width=id==='lin-xia-B'?754:id==='grandma-B'?699:680;
    out.drawImage(ctx.canvas,(760-width)/2,24-top*width/(w/3),width,width*2);
    sprites[i]=webp(out);
   }
   return sprites;
  },{jpeg:data.toString('base64'),group,focus:Number(focus),id});
  const urls={};
  for(const [kind,base64] of Object.entries(images)){
   const bytes=Buffer.from(base64,'base64');
   assert.equal(bytes.toString('ascii',8,12),'WEBP');
   const dir='/world/v2.5/'+group;
   mkdirSync('web/static'+dir,{recursive:true});
   const url=dir+'/'+id+'-'+kind+'.'+sha(bytes).slice(0,10)+'.webp';
   writeFileSync('web/static'+url,bytes);
   urls[kind]=url;
  }
  if(group==='cast'){
   const name=id.slice(0,-2);
   (art.cast[name]??=[]).push(...Object.values(urls));
  } else art[group][id]=urls;
 }
 for(const faces of Object.values(art.cast))assert.equal(faces.length,6);
 writeFileSync('web/src/lib/winter-art.json',JSON.stringify(art,null,2)+'\n');
} finally {await browser.close()}
