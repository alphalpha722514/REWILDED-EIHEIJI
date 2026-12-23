// Node のポリゴン観察用。ゲームの照明、動きの等速再生、実機の検収には使わない。
const fs = require('node:fs');
const zlib = require('node:zlib');
const { stem, write } = require('./codex118.cjs');

const column = 220, row = 224;
const views = ['斜め後ろ', '側面', '正面'];
const body = [103,152,173], colors = {body,weapon:[218,224,224],sheath:[175,122,66]};
const fraction = [0,0.20,0.365,0.455,0.51925,0.68,0.945,1];

function crc32(buf) {
  let crc = 0xffffffff;
  for (const value of buf) {
    crc ^= value;
    for (let i=0;i<8;i++) crc = crc&1 ? (crc>>>1)^0xedb88320 : crc>>>1;
  }
  return (crc^0xffffffff)>>>0;
}

function png(w,h,rows) {
  function chunk(name,bytes) {
    const head=Buffer.alloc(4), tail=Buffer.alloc(4), middle=Buffer.concat([Buffer.from(name),bytes]);
    head.writeUInt32BE(bytes.length);
    tail.writeUInt32BE(crc32(middle));
    return Buffer.concat([head,middle,tail]);
  }
  const header=Buffer.alloc(13);
  header.writeUInt32BE(w,0); header.writeUInt32BE(h,4);
  header[8]=8; header[9]=2;
  return Buffer.concat([
    Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',header),
    chunk('IDAT',zlib.deflateSync(rows)),chunk('IEND',Buffer.alloc(0))
  ]);
}

function frame(T, model, origin, cameraDir, put) {
  const V = a=>new T.Vector3(...a), up = V([0,1,0]), z=V(cameraDir).normalize();
  const x=up.clone().cross(z).normalize(), y=z.clone().cross(x);
  const center=V(origin).add(V([0,1.01,0]));
  const project = p => {
    const v=V(p).sub(center);
    return [column/2+77*v.dot(x),row/2-77*v.dot(y),v.dot(z)];
  };
  const floor = Math.round(project(origin)[1]);
  const depth = new Float64Array(column*row).fill(-Infinity);
  for (let i=0;i<column;i++) put(i,floor,[76,87,102]);
  const light=V([.34,.78,.52]).normalize();
  const edge = (a,b,u,v)=>(b[0]-a[0])*(v-a[1])-(b[1]-a[1])*(u-a[0]);
  for (const mesh of model.meshes) {
    const points=mesh.points.map(project);
    for (let i=0;i<mesh.indices.length;i+=3) {
      const ids=mesh.indices.slice(i,i+3), [a,b,c]=ids.map(j=>points[j]);
      const area=edge(a,b,c[0],c[1]);
      if (Math.abs(area)<1e-9) continue;
      const [p,q,r]=ids.map(j=>V(mesh.points[j]));
      const shade=.67+.30*light.dot(q.sub(p).cross(r.sub(p)).normalize());
      const color=colors[mesh.color].map(v=>Math.round(v*shade));
      for (let j=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1])));j<=Math.min(row-1,Math.ceil(Math.max(a[1],b[1],c[1])));j++) {
        for (let k=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0])));k<=Math.min(column-1,Math.ceil(Math.max(a[0],b[0],c[0])));k++) {
          const aa=edge(b,c,k+.5,j+.5)/area, bb=edge(c,a,k+.5,j+.5)/area, cc=1-aa-bb;
          if (aa<0||bb<0||cc<0) continue;
          const d=aa*a[2]+bb*b[2]+cc*c[2], idx=j*column+k;
          if (d<=depth[idx]) continue;
          depth[idx]=d;
          put(k,j,color);
        }
      }
    }
  }
}

function render(env,m,tick,id) {
  const w=column*fraction.length,h=row*views.length,stride=1+w*3;
  const pixels=Buffer.alloc(stride*h), cameras=[[2.9,1.1,-4],[-4,.28,0],[0,.28,4]];
  for (let y=0;y<h;y++) for (let x=0;x<w;x++) {
    const rgb = x%column===0 || y%row===0 ? [65,70,78] : [32,39,50];
    pixels.set(rgb,y*stride+1+x*3);
  }
  for (const [i,u] of fraction.entries()) {
    tick(); const p=m.pose(u).pose;
    env.api.apply(p);
    const model=env.api.polygons();
    cameras.forEach((dir,j)=>frame(env.G.THREE,model,p.hero.p,dir,
      (x,y,rgb)=>pixels.set(rgb,(j*row+y)*stride+1+(i*column+x)*3)));
  }
  const file=stem+id+'-poses.png';
  fs.writeFileSync(file,png(w,h,pixels));
  write(stem+id+'-poses.json',{file,rows:views,columnsSeconds:fraction.map(u=>u*m.duration)});
  return {file,rows:views,columnsSeconds:fraction.map(u=>u*m.duration)};
}

module.exports={render};
