// Roteiro dos controles: liga vários controles simulados ao mesmo tempo e confere que cada um entra num lugar só dele, toca,
// pausa, cai e volta.
//  - Controles do navegador: a página troca navigator.getGamepads por uma lista própria e dispara os mesmos avisos de um
//    controle de verdade (gamepadconnected / gamepaddisconnected); cada controle ganha o menor número livre, como no Firefox.
//    Isto testa o JOGO com muitos controles. Não testa quantos controles o Firefox entrega: o simulador de controles do
//    próprio Firefox (navigator.requestGamepadServiceTest) só funciona na automação da Mozilla; fora dela dá NS_ERROR_UNEXPECTED.
//  - Controles da ponte (Joy-Con no Mac): por uma ponte falsa (ponte_falsa.py), que fala como ferramentas/ponte_controles.
// parâmetros: pads=N (controles do navegador) · ponte=<porta>&cena=<letras> (controles da ponte, uma letra por controle:
//   P par de Joy-Con, L Joy-Con esquerdo sozinho, R direito sozinho, O Pro Controller, p par mandado por uma ponte antiga,
//   sem o campo "t") · duelo=1 · toca=25 (segundos de música) · musica=<trecho do nome>
// (o parâmetro controles=N é outro teste, do teste_jogo.js: mede o desempenho com N controles tocando)
(()=>{
const q=new URLSearchParams(location.search);if(!q.has('pads'))return;
const NC=+q.get('pads')||0,PP=+q.get('ponte')||0,CENA=PP?(q.get('cena')||''):'',DUELO=q.get('duelo')==='1',TOCA=+(q.get('toca')||25),DEV=+(q.get('dev')||'0.03'),MUS=new RegExp(q.get('musica')||'Not There','i');
const R={ua:navigator.userAgent,pedido:{navegador:NC,ponte:CENA,duelo:DUELO},passos:[],err:[]};
const log=o=>fetch('/__log',{method:'POST',body:JSON.stringify(o)}).catch(()=>{});
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],esp=ms=>new Promise(r=>setTimeout(r,ms));
const passo=(nome,ok,d)=>R.passos.push({nome,ok:!!ok,...d});
addEventListener('error',e=>{R.err.push('erro: '+e.message+' @'+e.lineno)});
addEventListener('unhandledrejection',e=>{R.err.push('promessa: '+(e.reason&&e.reason.message||e.reason))});
for(const k of['error','warn']){const o=console[k];console[k]=function(...a){R.err.push(k+': '+a.map(x=>x&&x.message||String(x)).join(' ').slice(0,300));return o.apply(this,a)}}

// Mudo: o que iria para a saída de som passa antes por um volume zero.
const con=AudioNode.prototype.connect,mudos=new WeakMap();
AudioNode.prototype.connect=function(d,...r){
 if(d instanceof AudioDestinationNode&&d.context instanceof AudioContext){let m=mudos.get(d.context);
  if(!m){m=d.context.createGain();m.gain.value=0;con.call(m,d);mudos.set(d.context,m)}
  con.call(this,m,...r);return d}
 return con.call(this,d,...r)};

async function ate(f,ms,p=40){const t=performance.now();while(performance.now()-t<ms){const v=f();if(v)return v;await esp(p)}return null}
let J=null;const PADS=[];
// ---- controles do navegador (simulados na página) ----
const NAV=[];navigator.getGamepads=()=>NAV.slice();
function padNav(id){const o={nome:id,tipo:'navegador',kind:'std',g:null,
 liga:async()=>{let i=0;while(NAV[i])i++;
  o.g={id,index:i,connected:true,mapping:'standard',timestamp:performance.now(),axes:[0,0,0,0],buttons:Array.from({length:17},()=>({pressed:false,touched:false,value:0}))};
  NAV[i]=o.g;dispatchEvent(Object.assign(new Event('gamepadconnected'),{gamepad:o.g}))},
 desliga:async()=>{const g=o.g;if(!g)return;g.connected=false;NAV[g.index]=null;o.g=null;dispatchEvent(Object.assign(new Event('gamepaddisconnected'),{gamepad:g}))},
 bot:(b,on)=>{if(!o.g)return;o.g.buttons[b]={pressed:on,touched:on,value:on?1:0};o.g.timestamp=performance.now()},
 idx:()=>o.g?o.g.index:null};return o}
// ---- controles da ponte (ponte falsa): o estado inteiro vai a cada mudança, um envio por vez, para nunca chegar fora de ordem ----
const pEst={pads:[]};let pSujo=false,pVoo=false;
async function pBomba(){if(pVoo)return;pVoo=true;
 try{while(pSujo){pSujo=false;await fetch(`http://127.0.0.1:${PP}/estado`,{method:'POST',mode:'no-cors',body:JSON.stringify(pEst)})}}
 catch(e){R.err.push('ponte falsa: '+e)}finally{pVoo=false}}
const pMuda=()=>{pSujo=true;pBomba()},pPronto=()=>ate(()=>!pVoo&&!pSujo,3000,5);
function padPonte(k,letra){const t={P:'par',p:null,L:'jcl',R:'jcr',O:'pro'}[letra],nome={P:'Joy-Con (L/R)',p:'Joy-Con (L/R)',L:'Joy-Con (L)',R:'Joy-Con (R)',O:'Pro Controller'}[letra];
 const e={k,nome,b:'0'.repeat(17),a:[0,0,0,0]};if(t)e.t=t;
 const o={nome:`${nome}${t?'':' (ponte antiga)'} [ponte ${k}]`,tipo:'ponte',kind:t==='jcl'||t==='jcr'?'jc1':'std',
 liga:async()=>{e.b='0'.repeat(17);pEst.pads.push(e);pMuda();await pPronto();await esp(60)},
 desliga:async()=>{pEst.pads=pEst.pads.filter(x=>x!==e);pMuda();await pPronto();await esp(60)},
 bot:(b,on)=>{const a=[...e.b];a[b]=on?'1':'0';e.b=a.join('');if(pEst.pads.includes(e))pMuda()},
 idx:()=>pEst.pads.includes(e)?16+k:null};return o}
const toque=async(o,b,ms=90)=>{o.bot(b,true);await esp(ms);o.bot(b,false);await esp(70)};
const dono=o=>{const i=o.idx();return i==null?null:J.players.find(p=>p.pad===i)||null};
const BL={std:[6,4,5,7,0],jc1:[2,4,5,1,0]},START=9;       // botões das 5 pistas no mapa padrão e no Joy-Con sozinho (deitado)
const quem=p=>p?p.ins.name+(J.duel?' (time '+(p.team+1)+')':''):null;
const aviso=()=>$('#hint').textContent.slice(0,200);

// Jogador automático de cada controle: aperta o botão da pista de cada nota, com o mesmo atraso. O jogo lê os controles uma
// vez por quadro, então o botão fica solto pelo menos dois quadros antes de ser apertado de novo.
let jog=[];
function tick(){if(!J||J.state!=='play')return;const s=J.songAt(performance.now());
 for(const x of jog){
  for(let k=x.solta.length-1;k>=0;k--)if(x.solta[k][0]<=s){x.o.bot(x.solta[k][1],false);x.livre[x.solta[k][1]]=s+.04;x.solta.splice(k,1)}
  while(x.i<x.N.length&&x.N[x.i].t+DEV<=s){const n=x.N[x.i],b=x.map[n.lane];
   if(b==null){x.i++;continue}
   const k=x.solta.findIndex(y=>y[1]===b);if(k>=0){x.o.bot(b,false);x.livre[b]=s+.04;x.solta.splice(k,1)}
   if((x.livre[b]||0)>s)break;   // espera o botão ficar solto dois quadros
   x.i++;x.o.bot(b,true);x.apert++;x.solta.push([Math.max(s,n.t+DEV)+Math.max(.06,n.d||0),b])}}}
setInterval(tick,2);
const placar=()=>jog.map(x=>{const s=J.songAt(performance.now()),n=x.N.filter(n=>n.t<s-.3).length;return{controle:x.o.nome,lugar:quem(x.p),notas:n,toques:x.apert,acertos:x.p.hits,perdidas:x.p.miss,fora:x.p.over}});

addEventListener('load',async()=>{try{
 J=await ate(()=>window.__J,15000);if(!J)throw new Error('a página veio sem os ganchos do teste');
 const b=await ate(()=>$$('button.song').find(b=>MUS.test(b.textContent)),30000);if(!b)throw new Error('não achei a música na lista');
 b.click();const pr=await ate(()=>{const p=J.PREP[J.songIdx-J.PI0];return p&&p.data?p:null},300000,200);if(!pr)throw new Error('a música não carregou');
 R.musica=b.querySelector('b').textContent;
 if(DUELO){$('#mode button[data-m="1"]').click();await esp(200)}
 R.duelo=J.duel;const cap=J.players.filter(p=>J.cabe(p)).length;R.lugaresNestaMusica=cap;
 for(let i=0;i<NC;i++)PADS.push(padNav('Controle de teste '+(i+1)));
 [...CENA].forEach((l,k)=>PADS.push(padPonte(k,l)));
 // 1. cada controle liga e aperta um botão: tem de cair num lugar só dele (enquanto houver lugar)
 R.entrada=[];
 for(const o of PADS){await o.liga();await esp(150);let n=0,p=null;
  while(n<2&&!p){n++;await toque(o,0);p=await ate(()=>dono(o),600)}
  R.entrada.push({controle:o.nome,numeroNoJogo:o.idx(),toques:n,lugar:quem(p),tipoNoJogo:p?p.padKind:null,id:p?p.padId:null,aviso:aviso()})}
 let sentados=PADS.filter(o=>dono(o));const lug=sentados.map(o=>dono(o).s);
 R.vistosPeloJogo=J.listPads().filter(g=>g&&g.connected).map(g=>g.index+': '+g.id);
 R.cartoes=$$('.card.on').map(c=>({nome:c.querySelector('h3').textContent,pistas:[...c.querySelectorAll('.caps kbd')].map(k=>k.textContent).join(' '),poder:(c.querySelector('.pwk kbd')||{}).textContent,estado:(c.querySelector('.st')||{}).textContent.slice(0,70)}));
 passo('cada controle num lugar só dele',sentados.length===Math.min(PADS.length,cap)&&new Set(lug).size===lug.length,{controles:PADS.length,lugares:cap,sentados:sentados.length});
 passo('sem o aviso de que 4 controles é o máximo',!R.entrada.some(e=>/máximo/.test(e.aviso)),{aviso:(R.entrada.find(e=>/máximo/.test(e.aviso))||{}).aviso});
 if(PADS.length>cap){const s=R.entrada.filter(e=>!e.lugar);passo('quem ficou sem lugar recebe uma explicação',s.length&&s.every(e=>/lugar/i.test(e.aviso)),{avisos:[...new Set(s.map(e=>e.aviso))]})}
 // 1b. no camarim, um controle que cai deixa o lugar vago; quando volta e aperta um botão, entra de novo
 {const o=sentados[sentados.length-1],p=dono(o);await o.desliga();const vago=await ate(()=>!p.joined&&p.pad==null,1500);
  const est=(($$('.card').find(c=>c.querySelector('h3').textContent===p.ins.name)||{querySelector:()=>null}).querySelector('.st')||{}).textContent||'';
  await o.liga();await esp(150);let de=null;for(let k=0;k<2&&!de;k++){await toque(o,0);de=await ate(()=>dono(o),600)}
  passo('no camarim, controle que cai libera o lugar e pode entrar de novo',vago&&de,{controle:o.nome,lugarFicouVago:!!vago,cartaoDepoisDaQueda:est.slice(0,60),entrouDeNovoEm:quem(de)})}
 sentados=PADS.filter(o=>dono(o));
 // 2. o Start do primeiro controle começa o show (uma vez só: apertar de novo durante a carga começaria outro)
 await toque(sentados[0],START);await ate(()=>J.state==='play',40000,100);
 passo('Start do controle começa o show',J.state==='play',{estado:J.state,aviso:aviso()});
 if(J.state!=='play')throw new Error('o show não começou');
 // 3. cada controle mexe só no lugar dele: aperta a 3ª pista e olha quem ficou com a pista apertada
 R.rotas=[];
 for(const o of sentados){const p=dono(o),bt=BL[o.kind][2];o.bot(bt,true);const ok=await ate(()=>p.held[2],400,10);
  const outros=J.players.filter(x=>x!==p&&x.joined&&x.held.some(v=>v)).map(quem);o.bot(bt,false);await ate(()=>!p.held[2],400,10);
  R.rotas.push({controle:o.nome,lugar:quem(p),apertouNoLugarDele:!!ok,mexeuEmOutros:outros})}
 passo('cada controle mexe só no lugar dele',R.rotas.every(r=>r.apertouNoLugarDele&&!r.mexeuEmOutros.length),{falhas:R.rotas.filter(r=>!r.apertouNoLugarDele||r.mexeuEmOutros.length)});
 // 4. todos tocam ao mesmo tempo
 const s0=J.songAt(performance.now());
 jog=sentados.map(o=>{const p=dono(o),N=p.notes.filter(n=>n.t>s0+.4).sort((a,b)=>a.t-b.t);return{o,p,N,i:0,solta:[],livre:{},map:BL[o.kind],apert:0,h0:p.hits}});
 await ate(()=>J.songAt(performance.now())>=TOCA,(TOCA+20)*1000,100);
 R.tocando=placar().map((x,i)=>({...x,acertos:x.acertos-jog[i].h0}));
 const fraco=R.tocando.filter(x=>x.notas>=5&&x.acertos<.85*x.notas);
 passo('todos os controles acertam notas ao mesmo tempo',!fraco.length&&R.tocando.some(x=>x.notas>=5),{comNotas:R.tocando.filter(x=>x.notas>=5).length,semNotasAinda:R.tocando.filter(x=>x.notas<5).map(x=>x.lugar),abaixoDe85:fraco});
 // 5. qualquer controle pausa (o último) e qualquer um volta (o primeiro); a volta tem uma contagem de 3
 const ult=sentados[sentados.length-1];await toque(ult,START);const pausou=await ate(()=>J.state==='pause',2500);
 await esp(400);await toque(sentados[0],START);const voltou=await ate(()=>J.state==='play',9000);
 passo('qualquer controle pausa e volta',pausou&&voltou,{pausou:!!pausou,voltou:!!voltou});
 // 6. um controle cai no meio da música (um do navegador e um da ponte, se houver): o show pausa e avisa; quando ele volta,
 //    vai sozinho para o mesmo lugar, e o Start dele continua o show
 R.quedas=[];
 for(const tipo of['navegador','ponte']){const o=sentados.slice(1).find(x=>x.tipo===tipo)||sentados.find(x=>x.tipo===tipo);if(!o||J.state!=='play')continue;
  const p=dono(o),lugar=p.s;await esp(1200);await o.desliga();
  const caiu=await ate(()=>J.state==='pause',4000),msg=($('#overlay .padmsg')||{}).textContent||'';
  await esp(600);await o.liga();const de=await ate(()=>dono(o),1500),msg2=($('#overlay .padmsg')||{}).textContent||'';
  await toque(o,START);const seguiu=await ate(()=>J.state==='play',9000);const a0=p.hits,n0=placar().find(x=>x.controle===o.nome).notas;await esp(7000);
  const n1=placar().find(x=>x.controle===o.nome).notas;
  const q={controle:o.nome,lugar:quem(p),pausou:!!caiu,aviso:msg.slice(0,120),voltouSozinhoPara:quem(de),mesmoLugar:!!de&&de.s===lugar,avisoDepois:msg2.slice(0,90),seguiu:!!seguiu,notasDepois:n1-n0,acertosDepois:p.hits-a0};
  R.quedas.push(q);
  passo('controle '+(tipo==='ponte'?'da ponte':'do navegador')+' que cai pausa o show e volta para o mesmo lugar',q.pausou&&q.mesmoLugar&&q.seguiu&&(q.notasDepois<3||q.acertosDepois>=.7*q.notasDepois),q);
  if(J.state==='pause'){await toque(sentados[0],START);await ate(()=>J.state==='play',9000)}}
 R.fimTocando=placar();
 window.QETEST.fim();const fim=await ate(()=>J.state==='end',8000,100);await esp(1200);
 R.cartoesDoFim=$$('.rc').map(x=>x.querySelector('h3').textContent);
 passo('tela do fim com um cartão por pessoa',fim&&R.cartoesDoFim.length===sentados.length,{cartoes:R.cartoesDoFim.length,pessoas:sentados.length});
 R.ok=R.passos.every(p=>p.ok)&&!R.err.length;
 await log({fim:true,controles:R})}
catch(e){R.falha=String(e&&e.message||e)+' | '+String(e&&e.stack||'').slice(0,300);R.ok=false;await log({fim:true,controles:R})}});
})();
