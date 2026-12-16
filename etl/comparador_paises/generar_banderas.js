// Rasteriza las banderas SVG de flag-icons (MIT) a PNG 48x36 y guarda iso3 -> base64
const fs=require('fs'),{chromium}=require('playwright');
const [dir,csv,out]=process.argv.slice(2);
const filas=fs.readFileSync(csv,'utf8').trim().split('\n').slice(1).map(l=>l.split(','));
const pares=filas.map(f=>[f[0],(f[1]||'').toLowerCase()]).filter(([a,b])=>b&&fs.existsSync(`${dir}/${b}.svg`));
(async()=>{const b=await chromium.launch();const p=await b.newPage();
const res={};
for(const [iso3,iso2] of pares){
  const svg=fs.readFileSync(`${dir}/${iso2}.svg`).toString('base64');
  res[iso3]=await p.evaluate(async s=>{const img=new Image();img.src='data:image/svg+xml;base64,'+s;await img.decode();
    const c=document.createElement('canvas');c.width=48;c.height=36;const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(img,0,0,48,36);
    return c.toDataURL('image/png').split(',')[1];},svg);
}
fs.writeFileSync(out,JSON.stringify(res));console.log(Object.keys(res).length,'banderas',fs.statSync(out).size,'bytes');await b.close();})();
