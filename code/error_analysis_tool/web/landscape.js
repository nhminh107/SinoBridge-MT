// A local ink landscape for the manuscript panel, drawn without remote assets.
function paintLandscape(canvas) {
  const box = canvas.getBoundingClientRect();
  if (!box.width || !box.height) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(box.width * dpr);
  canvas.height = Math.round(box.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.scale(canvas.width / 600, canvas.height / 220);
  let seed = 1973;
  function noise() {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function shape(points, fill) {
    ctx.beginPath();
    points.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
  }
  function ridge(anchors, top, bottom, ink) {
    const points = [];
    for (let i = 1; i < anchors.length; i++) {
      const [x, y] = anchors[i-1], [xx, yy] = anchors[i];
      for (let k = x; k < xx; k += 3) {
        points.push([k, y + (yy - y) * (k - x) / (xx - x) + noise() * 4]);
      }
    }
    const wash = ctx.createLinearGradient(0, top, 0, 220);
    wash.addColorStop(0, ink); wash.addColorStop(1, bottom);
    shape([...points, [603,222], [-2,222]], wash);
    for (let i = 1; i < points.length; i += 2) {
      const [x, y] = points[i];
      ctx.strokeStyle = "rgba(43,75,64,.10)";
      ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x-2,y+4,x-4-noise()*12,y+6+noise()*15); ctx.stroke();
    }
  }
  ctx.fillStyle = "#c88565"; ctx.globalAlpha = .63;
  ctx.beginPath(); ctx.arc(424, 49, 17, 0, 2*Math.PI); ctx.fill(); ctx.globalAlpha = 1;
  ridge([[0,164],[75,139],[107,147],[196,83],[211,88],[242,60],[258,75],[274,72],[302,99],[319,87],[340,102],[396,75],[427,96],[475,58],[510,84],[537,73],[600,111]],55,"#ede9d8","#bac6b6");
  ridge([[0,188],[80,157],[107,165],[170,114],[199,132],[228,110],[252,128],[290,87],[309,95],[331,64],[349,91],[366,94],[401,130],[434,125],[480,89],[500,102],[534,69],[560,88],[600,62]],62,"#d5daca","#93a999");
  ridge([[0,209],[68,192],[98,201],[158,176],[190,181],[233,152],[247,155],[281,126],[305,145],[326,151],[349,168],[396,150],[435,165],[470,145],[496,148],[523,133],[548,140],[600,116]],115,"#b4c2af","#728e7f");
  const river = ctx.createLinearGradient(0,172,0,220);
  river.addColorStop(0,"#d7d9c6"); river.addColorStop(1,"#e8e3cc");
  shape([[0,187],[110,182],[205,184],[302,173],[394,175],[472,165],[600,164],[600,220],[0,220]],river);
  ctx.strokeStyle = "#83988966"; ctx.lineWidth = .65;
  for(let i=0;i<70;i++){const x=noise()*600,y=179+noise()*42;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+4+noise()*27,y);ctx.stroke();}
  ridge([[326,221],[389,208],[439,201],[472,187],[481,185],[492,173],[508,170],[520,160],[539,164],[553,151],[576,146],[600,133]],133,"#698373","#4f7062");
  // A riverside pavilion gives the hills a sense of scale.
  ctx.fillStyle="#405d50"; ctx.fillRect(510,146,2,16);ctx.fillRect(521,146,2,16);
  shape([[501,146],[508,144],[516,137],[524,143],[532,144],[526,148],[506,149]],"#405d50");
  shape([[506,161],[526,159],[529,162],[504,165]],"#405d50");
  for(let i=0;i<19;i++){const x=547+i*3,y=152-(x-547)*.32+noise()*7;const h=7+noise()*12;ctx.fillStyle="#496b58";ctx.fillRect(x,y-h,1,h);for(let j=0;j<3;j++)shape([[x,y-h+j*3],[x-3-j,y-h+j*3+5],[x+3+j,y-h+j*3+4]],"#567661");}
  for(let i=0;i<2300;i++){ctx.fillStyle=noise()>.5?"#32483a0b":"#ffffff24";ctx.fillRect(noise()*600,noise()*220,1.3,1);}
  ctx.globalCompositeOperation="destination-in";
  const fade=ctx.createLinearGradient(0,0,170,0);fade.addColorStop(0,"transparent");fade.addColorStop(1,"black");
  ctx.fillStyle=fade;ctx.fillRect(0,0,600,220);
}
const art = document.querySelector("#mountains");
new ResizeObserver(() => paintLandscape(art)).observe(art);
