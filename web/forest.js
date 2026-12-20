"use strict";
// Visual samples only. No generated tree or ember is fed back to the simulation.
function randomStream(seed) {
  return () => ((seed = Math.imul(seed,1664525)+1013904223 >>> 0) / 4294967296);
}

function forestAtlas() {
  const rand = randomStream(34), atlas = document.createElement("canvas");
  atlas.width = 1024; atlas.height = 128;
  const g = atlas.getContext("2d");
  for (let i=0; i<8; i++) {
    g.save();
    g.translate(i*128+64,0);
    if(i===7) {
      for(let j=0;j<120;j++) {
        const y=rand(), x=(rand()-.5)*66*y;
        g.fillStyle=y>.8?"#fff69b":y>.55?"#ffb120":"#ff5d08";
        g.beginPath();g.ellipse(x+9*Math.sin(y*6),18+y*98,2+rand()*6,rand()*16,0,0,7);g.fill();
      }
    } else {
      g.fillStyle="#473422"; g.fillRect(-3,55,6,71);
      const hue=[78,88,97,108,123,84,70][i];
      for(let j=0;j<65;j++) {
        const t=j/65, angle=rand()*6.28, radius=Math.sqrt(rand())*41*Math.sin(.38+t*2.6);
        const x=radius*Math.cos(angle), y=91-t*71+radius*Math.sin(angle)*.28;
        const light=14+t*16-x*.19+rand()*9;
        for(let k=0;k<65;k++) {
          const a=rand()*6.28, r=Math.sqrt(rand())*13, dx=r*Math.cos(a), dy=r*Math.sin(a);
          g.fillStyle='hsl('+hue+', '+(25+rand()*21)+'%, '+(light-(dx+dy)*.64+rand()*9)+'%)';
          g.beginPath();g.arc(x+dx,y+dy,1+rand()*3,0,7);g.fill();
        }
      }
    }
    g.restore();
  }
  return atlas;
}

function woodland(heights) {
  const rand=randomStream(145+map.seed), n=map.size, samples=[], size=2048;
  const mesh=map.terrain?.mesh ?? n;
  const cover=map.terrain && atob(map.terrain.cover);
  const width=map.terrain?.width;
  const kinds={10:4,20:2,30:1,40:5,50:6,60:6,70:6,80:0,90:1,95:4,100:2};
  const land=(x,y)=>kinds[cover.charCodeAt(Math.floor(y*width/n)*width+Math.floor(x*width/n))];
  const surface=document.createElement("canvas");
  surface.width=surface.height=size;
  const g=surface.getContext("2d"), step=size/n;
  const palette=[[44,104,114],[162,154,91],[108,118,58],[85,89,43],[53,74,42],[117,139,66],[142,127,105]];
  // Interpolate on the exact same two triangles as the terrain mesh.
  function height(x,y) {
    x*=mesh/n; y*=mesh/n;
    const c=Math.floor(x),r=Math.floor(y),u=x-c,v=y-r,j=r*(mesh+1)+c;
    const a=heights[j],b=heights[j+1],d=heights[j+mesh+1],e=heights[j+mesh+2];
    return u+v<1 ? a+(b-a)*u+(d-a)*v : e+(d-e)*(1-u)+(b-e)*(1-v);
  }
  const light=heights.map((h,i)=>{
    const east=i%(mesh+1)<mesh?heights[i+1]:h, south=heights[i+mesh+1]??h;
    return Math.max(.52,Math.min(1.38,1+(east+south-2*h)*mesh));
  });
  const pixels=g.createImageData(size,size);
  for(let y=0;y<size;y++) for(let x=0;x<size;x++) {
    const u=x/step,v=y/step, i=(y*size+x)*4;
    const jitter=rand()*.35+.22*Math.sin(u*3+v*4)+.09*Math.cos(v*14)+.15*Math.sin(v*7-u*4);
    const k=Math.min(n-1,Math.max(0,Math.floor(v+jitter)))*n+Math.min(n-1,Math.max(0,Math.floor(u+jitter)));
    const color=palette[cover?land(u,v):map.fuel[k]];
    const mx=u*mesh/n,my=v*mesh/n,j=Math.floor(my)*(mesh+1)+Math.floor(mx);
    const a=mx%1,b=my%1;
    const shade=(1-b)*((1-a)*light[j]+a*light[j+1])+b*((1-a)*light[j+mesh+1]+a*light[j+mesh+2]);
    const grain=.78+rand()*.36+.09*Math.sin(u*3+Math.sin(v*6))+.045*Math.sin(v*28+u*6);
    for(let h=0;h<3;h++) pixels.data[i+h]=color[h]*shade*grain;
    pixels.data[i+3]=255;
  }
  g.putImageData(pixels,0,0);
  // Small tufts break up the grass without changing the mapped fuel boundaries.
  for(let i=0;i<160000;i++){
    const x=rand()*n,y=rand()*n;
    if((cover?land(x,y):map.fuel[Math.floor(y)*n+Math.floor(x)])!==1) continue;
    g.fillStyle=rand()<.5?"#fff4ac36":"#43391444";
    g.fillRect(x*step,y*step,rand()*3+1,rand()*1.5);
  }
  for(let k=0;k<n*n;k++) {
    const fuel=map.fuel[k], density=map.density?.[k]??.7;
    const count=cover?65:Math.round([0,1,15,42,65,64,0][fuel]*density);
    for(let j=0;j<count;j++) {
      const x=k%n+rand(),y=Math.floor(k/n)+rand();
      const vegetation=cover?land(x,y):fuel;
      if(cover && (vegetation!==4 && vegetation!==2 || rand()>(vegetation===2?.18:.7+.3*density))) continue;
      const metres=(vegetation===2?5:14)*(rand()*.9+.65);
      const kind=vegetation===3?5+Math.floor(rand()*2):Math.floor(rand()*5);
      samples.push(x/n,y/n,height(x,y),kind+metres/100);
      g.fillStyle="rgba(12,24,13,.38)";
      g.beginPath();g.ellipse(x*step+2,y*step+1,metres*.29,metres*.13,.5,0,7);g.fill();
    }
  }
  return {surface,trees:new Float32Array(samples),height};
}

function drawForest(view,name,minute,lens) {
  const {gl,trees,program}=view,side=state[name];
  const flames=[],rand=randomStream(721);
  side.ignition.forEach((time,k)=>{
    if(time<0 || minute<time || minute-time>=map.burn_min[map.fuel[k]]) return;
    for(let j=0;j<36;j++) {
      const x=k%64+rand(),y=Math.floor(k/64)+rand();
      flames.push(x/64,y/64,map.forest.height(x,y),7.12+rand()*.23);
    }
  });
  gl.uniform1f(gl.getUniformLocation(program,"pointScale"),lens*view.canvas.height/12800);
  gl.bindBuffer(gl.ARRAY_BUFFER,trees);
  gl.vertexAttribPointer(0,4,gl.FLOAT,false,0,0);
  gl.drawArrays(gl.POINTS,0,map.forest.trees.length/4);
  if(flames.length) {
    gl.bindBuffer(gl.ARRAY_BUFFER,view.flames);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(flames),gl.DYNAMIC_DRAW);
    gl.vertexAttribPointer(0,4,gl.FLOAT,false,0,0);
    gl.drawArrays(gl.POINTS,0,flames.length/4);
  }
  gl.uniform1f(gl.getUniformLocation(program,"pointScale"),0);
  gl.bindBuffer(gl.ARRAY_BUFFER,view.mesh);
  gl.vertexAttribPointer(0,4,gl.FLOAT,false,0,0);
}
