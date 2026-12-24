// node hudmock.js <background.png> <out.png> [--fix] : the game's 3D HUD (positions/sizes/pictures/fonts read from the game export) drawn over a cockpit view with 50 deg vertical view angle
const fs=require('fs'),{execFileSync}=require('child_process');const [bg,out]=process.argv.slice(2);const FIX=process.argv.includes('--fix');
const R='C:/Users/user/Desktop/NuclearOptionAssetRipperOutput_035/AssetRipper_export_0351/ExportedProject/Assets',T=R+'/Texture2D/';
const W=1920,H=1080,U=H/2/(100*Math.tan(25*Math.PI/180)),G='#80ff83',G2='#33ff66';const X=x=>W/2+x*U,Y=y=>H/2-y*U;let h='';
const img=(f,x,y,w,hh,o={})=>{const aw=Math.abs(w)*U,ah=Math.abs(hh)*U;const st=o.st||[1,1,0,0];const bw=aw/st[0],bh=ah/st[1];const px=-(st[2]*bw),py=-((1-st[3]-st[1])*bh);
 const m=`url(file:///${f.includes(':')?f:T+f}.png)`;h+=`<div style="left:${X(x)-aw/2}px;top:${Y(y)-ah/2}px;width:${aw}px;height:${ah}px;background:${o.c||G};mask-mode:luminance;-webkit-mask:${m} ${px}px ${py}px/${bw}px ${bh}px ${o.st?'repeat-x':'no-repeat'};mask-mode:luminance;${w<0?'transform:scaleX(-1);':''}${o.rot?`transform:rotate(${-o.rot}deg);`:''}${o.fill!=null?`clip-path:inset(${(1-o.fill)*100}% 0 0 0);`:''}"></div>`};
const txt=(s,x,y,rw,al,fs_,c)=>{const l=al===1?X(x-rw/2):al===4?X(x+rw/2):X(x);const tr=al===1?'0':al===4?'-100%':'-50%';h+=`<span style="left:${l}px;top:${Y(y)}px;font-size:${fs_/10*U}px;color:${c||G};transform:translate(${tr},-50%)">${s}</span>`};
const hdg=68,spd=142,thr=.62,fuel=.84;                                          // sample flight: level, 142 km/h, heading 068
img('compass',0,27.8,42,4,{st:[.25,1,((hdg+135)/360)%1,0]});img('compassPoint',0,24.8,1,1);txt(String(hdg).padStart(3,'0')+'°',0,22,20,2,18);
img('pitchCompass',0,0,35,40,{st:[1,.126,0,.437]});img('waterline',0,0,4,2);img('velocityVector',.6,-1.6,3,3);
const MA=process.argv.includes('--safe')?'safe':'arm';if(!FIX)img('gearIcon',21.3,-6,4.5,4.5,{c:G2});else img('C:/Users/user/Desktop/KiowaMod/plugin/hud/master_'+MA,21.3,-6,4.5,4.5,{c:MA==='arm'?G2:'#808080'});
const WC=process.argv.includes('--safe')?'#808080':G2;img('weaponIcon_AGM1',23,-13,8,4,{c:WC});txt('AGM-48',29,-17,20,1,18,WC);txt('4',29,-19,20,1,18,WC);
img('weaponicon_flares',-20.74,-13,6,6,{c:G2});txt('FLARE',-21.03,-17,6.2,4,18);txt('16',-21.03,-19,6.2,4,18);
txt(spd+'km/h',-22,-2,8,4,18);txt('1.0',-20,-4,4,4,18);txt('[1.4]',-20.18,-6,5,4,18);
txt('+0.0m/s',23,2,8,1,18);txt('218m',29,0,20,1,18);txt('R[64m]',29,-2.25,20,1,18);
const arc=(s,frac,ang,file,bar,label)=>{img(file,s*30,0,s*4.838,19.35);img(bar,s*29.92,0,s*4.382,17.528,{fill:frac});const a=ang*Math.PI/180,px=s*(-5.42+40.01*Math.cos(a)),py=40.01*Math.sin(a);img('barPointer',px,py,s*5.625,2.813);txt(Math.round(frac*100)+'%',px+s*1.5,py,5,s<0?4:1,18);txt(label,s*30,-10.5,8,2,16)};
arc(-1,fuel,fuel*28-14,'fuelArc','throttlebar','FUEL');arc(1,thr,thr*26-13,'throttleArc','throttlebar_solid','COLLECTIVE');
txt('Time',-28,29.13,9,2,16);txt('14:20',-28,26.88,9,2,16);txt('Mission',28,29.13,9,2,16);txt('00:12:41',28,26.88,9,2,16);
h+=`<span style="left:${X(20.73+3.27)}px;top:${Y(5.8)}px;font-size:${1.8*U}px;color:${G};transform:translate(-100%,-50%);border:${.1*U}px solid ${G};padding:0 1px;line-height:.95">RPM 395</span>`;
const html=`<html><style>@font-face{font-family:B;src:url(file:///${R}/Font/regular.otf)}body{margin:0;background:#000 url(file:///${bg}) 0 0/${W}px ${H}px;width:${W}px;height:${H}px;overflow:hidden}#h{position:absolute;inset:0;mix-blend-mode:screen;filter:drop-shadow(0 0 3px #30c04a)}#h>*{position:absolute;white-space:pre;font-family:B;line-height:1}</style><div id=h>${h}</div></html>`;
const f=out.replace(/\.png$/,'.html');fs.writeFileSync(f,html);execFileSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--disable-gpu','--allow-file-access-from-files','--hide-scrollbars','--window-size=1920,1080','--virtual-time-budget=4000','--disable-web-security','--user-data-dir='+out+'_prof','--screenshot='+out,'file:///'+f],{timeout:50000,stdio:'ignore'});
