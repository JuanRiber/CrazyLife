// Roteiro do teste: escolhe a música, entra na guitarra, começa o show e aperta as notas sozinho, sempre com o mesmo atraso.
// Só mede e aperta teclas; o som passa por um volume zero no fim do caminho para não tocar nas caixas.
(()=>{
const q=new URLSearchParams(location.search);if(!q.has('teste'))return;
const INT=q.get('inteiro')==='1',DEV=+(q.get('dev')||'0.045'),MUS=new RegExp(q.get('musica')||'Not There','i'),ATE=+(q.get('ate')||0),CHAVE=q.get('chave')==='1',CALIB=q.get('calib')==='1',TREINO=q.get('treino')==='1';let segura=false;
try{if(INT)localStorage.setItem('qe-som-inteiro','1');else localStorage.removeItem('qe-som-inteiro')}catch{}
// tocam=N: N controles simulados (no mapa padrão, como Xbox), cada um entra num lugar e toca as próprias notas.
const CTRL=+(q.get('tocam')||0),PADS=Array.from({length:CTRL},()=>({held:new Set()})),LBTN=[6,4,5,7,0];
if(CTRL)navigator.getGamepads=()=>PADS.map((P,i)=>({id:'045e-02ea-Controle de teste '+(i+1),index:i,connected:true,mapping:'standard',timestamp:performance.now(),axes:[0,0,0,0],
 buttons:Array.from({length:17},(_,k)=>({pressed:P.held.has(k),value:P.held.has(k)?1:0}))}));
let PJ=[];   // por controle: {pad,N,ni,soltar:[[s,botão]]}
const T=window.__T={ua:navigator.userAgent,modo:INT?'inteira':'pedacos',dev:DEV,starts:[],dec:[],err:[],lentos:[],seg:[],cont:0,hist:[0,0,0,0,0,0],picoMB:0,apert:0};
const log=o=>fetch('/__log',{method:'POST',body:JSON.stringify(o)}).catch(()=>{});
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],esp=ms=>new Promise(r=>setTimeout(r,ms));
addEventListener('error',e=>{T.err.push('erro: '+e.message+' @'+e.lineno)});
addEventListener('unhandledrejection',e=>{T.err.push('promessa: '+(e.reason&&e.reason.message||e.reason))});
for(const k of['error','warn']){const o=console[k];console[k]=function(...a){T.err.push(k+': '+a.map(x=>x&&x.message||String(x)).join(' ').slice(0,300));return o.apply(this,a)}}

// Mudo: o que iria para a saída de som passa antes por um volume zero (o resto do caminho do som fica igual).
const con=AudioNode.prototype.connect,mudos=new WeakMap();
AudioNode.prototype.connect=function(d,...r){
 if(d instanceof AudioDestinationNode&&d.context instanceof AudioContext){let m=mudos.get(d.context);
  if(!m){m=d.context.createGain();m.gain.value=0;con.call(m,d);mudos.set(d.context,m)}
  con.call(this,m,...r);return d}
 return con.call(this,d,...r)};

// Cada faixa (ou pedaço de faixa) posta para tocar: quando, de que ponto, e que horas eram.
const st=AudioBufferSourceNode.prototype.start;let vivos=0;
AudioBufferSourceNode.prototype.start=function(w,o){const b=this.buffer;
 if(b&&b.duration>5){const by=b.length*b.numberOfChannels*4;vivos+=by;T.picoMB=Math.max(T.picoMB,vivos/1048576);
  T.starts.push([+(w||0).toFixed(5),+(o||0).toFixed(5),+b.duration.toFixed(4),+this.context.currentTime.toFixed(4),this.playbackRate.value,Math.round(performance.now())]);
  this.addEventListener('ended',()=>{vivos-=by})}
 return st.apply(this,arguments)};

// Cada MP3 (inteiro ou pedaço) aberto: quanto tempo levou.
const dd=BaseAudioContext.prototype.decodeAudioData;
BaseAudioContext.prototype.decodeAudioData=function(ab,...r){const t=performance.now(),kb=Math.round(ab.byteLength/1024),p=dd.call(this,ab,...r);
 const reg=(ok,b)=>T.dec.push([Math.round(t),Math.round(performance.now()-t),kb,ok?1:0,b?+b.duration.toFixed(2):0]);
 if(p&&p.then)p.then(b=>reg(true,b),()=>reg(false,null));return p};

// Quanto som o jogo devolveu na mão (só conta blocos grandes, que são som).
const tr0=ArrayBuffer.prototype.transfer;T.devolv=0;T.devolvMB=0;
if(tr0)ArrayBuffer.prototype.transfer=function(...a){if(this.byteLength>1e6){T.devolv++;T.devolvMB+=this.byteLength/1048576}return tr0.apply(this,a)};

// Quadros da tela e relógio do som, durante o show.
let J=null,ult=0,sN=0,sMax=0,relMin=1e9,relMax=-1e9,dif0=null;
const tempo=()=>J&&J.ac?(J.ac.currentTime-J.t0)*J.RATE+J.SEEK:0;
let N=null,ni=0,cod=null;const soltar=[];
const tecla=(tipo,c)=>window.dispatchEvent(new KeyboardEvent(tipo,{code:c,key:c,bubbles:true,cancelable:true}));
function tick(){if(!J||J.state!=='play')return;const s=J.songAt(performance.now());
 for(const X of PJ){const P=PADS[X.pad];for(let k=X.soltar.length-1;k>=0;k--)if(X.soltar[k][0]<=s){P.held.delete(X.soltar[k][1]);X.soltar.splice(k,1)}
  while(X.ni<X.N.length&&X.N[X.ni].t+DEV<=s){const n=X.N[X.ni++],b=LBTN[n.lane];if(b==null)continue;const k=X.soltar.findIndex(x=>x[1]===b);
   if(k>=0){P.held.delete(b);X.soltar.splice(k,1);continue}P.held.add(b);T.apert++;X.soltar.push([n.t+DEV+Math.max(.07,n.d||0),b])}}
 if(!N)return;
 for(let k=soltar.length-1;k>=0;k--)if(soltar[k][0]<=s){tecla('keyup',soltar[k][1]);soltar.splice(k,1)}
 while(ni<N.length&&N[ni].t+DEV<=s){const n=N[ni++],c=cod[n.lane];if(!c)continue;
  const k=soltar.findIndex(x=>x[1]===c);if(k>=0){tecla('keyup',c);soltar.splice(k,1)}
  tecla('keydown',c);T.apert++;soltar.push([n.t+DEV+Math.max(.07,n.d||0),c])}}
function quadro(t){const toca=J&&J.state==='play';
 if(toca){
  if(ult){const d=t-ult;sN++;if(d>sMax)sMax=d;T.hist[d<12?0:d<20?1:d<34?2:d<50?3:d<100?4:5]++;if(d>=34)T.lentos.push([+tempo().toFixed(2),Math.round(d),Math.round(t)])}
  const dif=J.ac.currentTime*1000-performance.now();if(dif0==null)dif0=dif;const rel=dif-dif0;if(rel<relMin)relMin=rel;if(rel>relMax)relMax=rel;
  tick()}
 ult=toca?t:0;requestAnimationFrame(quadro)}
requestAnimationFrame(quadro);
setInterval(tick,2);
setInterval(()=>{if(!J)return;
 if(J.state==='pause'){if(segura)return;const b=!$('#overlay').hidden&&$$('#overlay button').find(b=>/^Continuar/.test(b.textContent.trim()));if(b){T.cont++;b.click()}return}
 if(J.state!=='play')return;const s=tempo();
 T.seg.push([+s.toFixed(1),sN,Math.round(sMax),Math.round(vivos/1048576),Math.round(relMin),Math.round(relMax),Math.round(Date.now()/100)/10]);sN=0;sMax=0;relMin=1e9;relMax=-1e9;
 if(CTRL&&window.QETEST){T.custo=T.custo||[];const k=T.custo.length;if(k<3&&s>=[4,25,50][k]){const x=window.QETEST.partes(10);x.s=+s.toFixed(1);T.custo.push(x);log({passo:'custo do desenho (ms por quadro)',custo:T.custo})}}
 if(ATE&&s>=ATE&&window.QETEST)window.QETEST.fim();
 if(T.seg.length%10===0)log({passo:'tocando',s:+s.toFixed(1),ultimos:T.seg.slice(-10),erros:T.err.length,lentos:T.lentos.length,pedidos:T.starts.length})},1000);

async function ate(f,ms,passo=100){const t=performance.now();while(performance.now()-t<ms){const v=f();if(v)return v;await esp(passo)}return null}
addEventListener('load',async()=>{try{
 J=await ate(()=>window.__J,15000);if(!J)throw new Error('a página veio sem os ganchos do teste');
 T.origem=performance.timeOrigin;T.tela=`${innerWidth}x${innerHeight} @${devicePixelRatio}`;T.oculta=document.hidden;T.foco=document.hasFocus();
 if(CALIB){   // a calibração: toques automáticos 80 ms depois de cada clique e 50 ms depois de a bolinha cruzar a linha
  const R={};$('#calib').click();
  if(!await ate(()=>J.state==='calib'&&!$('#cal').hidden,10000,50))throw new Error('a calibração não abriu');
  const parte=async(k,dev)=>{if(!await ate(()=>J.CAL.step===k,20000,20))return-1;const t0=J.CAL.t0,gap=J.CAL.gap;let n=0;
   for(let i=0;i<J.CAL.max;i++){const alvo=k===1?t0+i*gap+dev:t0+(i*gap+dev)*1000;
    await ate(()=>J.CAL.step!==k||J.CAL.t0!==t0||(k===1?J.ac.currentTime:performance.now())>=alvo,6000,2);
    if(J.CAL.step!==k||J.CAL.t0!==t0)break;tecla('keydown','KeyA');n++}
   return n};
  const ini=performance.now();R.titulo1=$('#calt').textContent;R.toques1=await parte(1,.08);R.titulo2=$('#calt').textContent;R.toques2=await parte(2,.05);
  R.chegouAoResultado=!!await ate(()=>J.CAL.step===3,10000,50);R.segundos=+((performance.now()-ini)/1000).toFixed(1);
  R.titulo3=$('#calt').textContent;R.resultado=$('#calr').innerText.replace(/\s+/g,' ');R.desenhoEscondido=getComputedStyle($('#calc')).display==='none';
  await esp(900);tecla('keydown','KeyA');await esp(150);R.fechouComOutraTecla=$('#cal').hidden;
  tecla('keydown','Enter');await esp(300);R.fechouComEnter=$('#cal').hidden;R.estado=J.state;R.som=J.offset;R.telaMs=J.voffset;
  R.guardado=[localStorage.getItem('qe-offset'),localStorage.getItem('qe-voffset')];R.aviso=$('#hint').textContent;
  await log({fim:true,calib:R,err:T.err,ua:T.ua});return}
 const b=await ate(()=>$$('button.song').find(b=>MUS.test(b.textContent)),30000);if(!b)throw new Error('não achei a música na lista');
 T.musica=b.querySelector('b').textContent;const tc=performance.now();b.click();
 const carregou=()=>{const p=J.PREP[J.songIdx-J.PI0];return p&&p.data?p:null};
 let pr=await ate(carregou,300000,200);if(!pr)throw new Error('a música não carregou: '+b.textContent.slice(0,200));
 const foto=()=>({inteiras:pr.data.stems.filter(Boolean).length,pedacos:pr.data.ped.filter(Boolean).length});
 T.carga=Math.round(performance.now()-tc);T.dur=pr.data.len;T.faixas=pr.data.stems.length;T.abertas=foto();
 T.ped=pr.data.ped.map(S=>S?{nc:S.nc,L:S.L,N:S.N,n:S.n}:null);T.lag=J.PED.lag;T.taxa=J.ac.sampleRate;T.somint=J.SOMINT;
 log({passo:'carregada',musica:T.musica,carga:T.carga,abertas:T.abertas,lag:T.lag,taxa:T.taxa,decs:T.dec.length,tela:T.tela,oculta:T.oculta,foco:T.foco,erros:T.err});
 if(CHAVE){   // a chave dos ajustes: liga, espera recarregar, confere; desliga, confere de novo
  const cx=$('#somint'),troca=async v=>{cx.checked=v;cx.dispatchEvent(new Event('change',{bubbles:true}));await esp(150);const t=performance.now();pr=await ate(carregou,300000,200);return{marcada:v,...(pr?foto():{falhou:true}),ms:Math.round(performance.now()-t),guardado:localStorage.getItem('qe-som-inteiro'),somint:J.SOMINT}};
  T.chave=[{marcada:cx.checked,...foto()}];T.chave.push(await troca(true));T.chave.push(await troca(false));
  log({passo:'chave',chave:T.chave})}
 if(q.get('depois')){const re=new RegExp(q.get('depois'),'i'),k1=J.songIdx-J.PI0,b2=$$('button.song').find(b=>re.test(b.textContent));if(!b2)throw new Error('não achei a segunda música');
  const d0=T.devolv,t2=performance.now();b2.click();pr=await ate(()=>{const p=J.PREP[J.songIdx-J.PI0];return J.songIdx-J.PI0!==k1&&p&&p.data?p:null},300000,200);if(!pr)throw new Error('a segunda música não carregou');
  const carga=Math.round(performance.now()-t2);await esp(2500);
  T.troca={primeira:T.musica,segunda:b2.querySelector('b').textContent,carga,primeiraLargada:!J.PREP[k1].data,canaisDevolvidos:T.devolv-d0,abertas:foto()};T.dur=pr.data.len;
  log({passo:'troca',troca:T.troca})}
 if(CTRL){for(const P of PADS){P.held.add(0);await esp(120);P.held.delete(0);await esp(200)}}
 else{const j=$('#cards .card')[0].querySelector('button.join');if(j&&/^Entrar/.test(j.textContent.trim()))j.click();await esp(300)}
 for(let k=0;k<30&&J.state!=='play';k++){$('#start').click();await esp(500)}
 if(J.state!=='play')throw new Error('o show não começou; aviso na tela: '+($('#hint')?$('#hint').textContent:''));
 const p=J.players.find(p=>p.joined&&!p.bot);
 if(CTRL){PJ=J.players.filter(q=>q.joined&&q.pad!=null).map(q=>({pad:q.pad,N:q.notes.slice().sort((a,b)=>a.t-b.t),ni:0,soltar:[]}));T.controles=PJ.length;T.insts=J.players.filter(q=>q.joined).map(q=>q.ins.name)}
 else{cod=J.KEYSETS[p.ks].codes;N=p.notes.slice().sort((a,b)=>a.t-b.t)}
 T.inst=p.ins.name;T.dif=p.diff;T.notas=(N||(PJ[0]&&PJ[0].N)||[]).length;T.t0=J.t0;T.agora0=J.ac.currentTime;
 log({passo:'comecou',inst:T.inst,dif:T.dif,notas:T.notas,t0:T.t0,agora:T.agora0,teclas:cod});
 if(TREINO){const R=T.treino={},pega=k=>T.starts.slice(k).map(s=>[s[0],s[1],s[4],s[3]]);
  await ate(()=>tempo()>=14,60000,100);R.antes={pedidos:T.starts.length,somAbertoMB:Math.round(vivos/1048576),devolvidos:T.devolv};
  segura=true;tecla('keydown','Escape');await ate(()=>J.state==='pause',3000,50);R.pausou=J.state;const n0=T.starts.length;await esp(1500);R.pedidosNaPausa=T.starts.length-n0;
  const tr=$('#treinar');if(!tr)throw new Error('a pausa não tem o botão de treinar');tr.click();
  await ate(()=>J.state==='play',8000,50);R.treino={estado:J.state,veloc:J.RATE,de:+J.SEEK.toFixed(2),aviso:$('#tutmsg').textContent.slice(0,90)};
  await esp(24000);R.noTreino=pega(n0);R.devolvidosNoTreino=T.devolv;
  tecla('keydown','Escape');await ate(()=>J.state==='pause',3000,50);R.opcoes=$$('#overlay button').map(b=>b.textContent.trim());
  const b2=$$('#overlay button').find(b=>/^Tocar a música inteira/.test(b.textContent.trim()));if(!b2)throw new Error('o treino não tem "Tocar a música inteira"');
  const n1=T.starts.length;b2.click();segura=false;await ate(()=>J.state==='play'&&J.RATE===1,8000,50);R.depois={estado:J.state,veloc:J.RATE,de:+J.SEEK.toFixed(2)};
  await ate(()=>tempo()>=15,60000,100);R.naInteira=pega(n1);R.devolvidosNoFim=T.devolv;R.somAbertoMB=Math.round(vivos/1048576);
  window.QETEST.fim()}
 const fim=await ate(()=>J.state==='end',((ATE||T.dur)+120)*1000,250);
 T.estadoFinal=J.state;T.tempoFinal=+tempo().toFixed(2);await esp(1500);
 T.jog={hits:p.hits,miss:p.miss,perf:p.perf,over:p.over,max:p.max,score:p.score,tn:p.tn,media:p.tn?Math.round(p.ts/p.tn*1000):null};
 T.cartoes=$$('.rc').map(x=>x.innerText.replace(/\s+/g,' ').slice(0,700));T.botoes=$$('.row button').map(b=>b.textContent.trim());
 const bf=$('#fixoff');T.fixoff=bf?bf.textContent:null;T.offAntes=J.offset;
 if(bf){bf.click();await esp(300);T.fixoffDepois=bf.textContent;T.offDepois=J.offset;try{T.offGuardado=localStorage.getItem('qe-offset')}catch{}}
 T.vivosFimMB=Math.round(vivos/1048576);
 await log({fim:true,terminou:!!fim,...T})}
catch(e){await log({fim:true,falha:String(e&&e.stack||e),...T})}});
})();
