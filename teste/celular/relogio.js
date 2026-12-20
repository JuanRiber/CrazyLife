// Relógio comum: liga no servidor e estima a diferença entre o relógio daqui e o do servidor.
// hora do servidor = performance.now() + Relogio.desvio
const Relogio = {
  ws: null, desvio: 0, amostras: [], pronto: false, aoMetronomo: null, aoSalvo: null,
  ligar() {
    return new Promise(ok => {
      this.ws = new WebSocket(`ws://${location.host}/ws`);
      this.ws.onopen = () => { this._pingar(); ok(); };
      this.ws.onmessage = e => this._receber(JSON.parse(e.data));
      this.ws.onclose = () => { document.title = 'desligado'; };
    });
  },
  _id: 0,
  _pingar() {
    setInterval(() => {
      if (this.ws.readyState === 1) this.ws.send(JSON.stringify({ t: 'ping', id: ++this._id, c: performance.now() }));
    }, 50);
  },
  _receber(m) {
    if (m.t === 'pong') {
      const agora = performance.now();
      const rtt = agora - m.c;
      // o servidor marcou "s" na chegada; supõe ida = volta
      this.amostras.push({ id: m.id, c: m.c, rtt, des: m.s - (m.c + rtt / 2), em: agora });
      const ult = this.amostras.slice(-100).sort((a, b) => a.rtt - b.rtt).slice(0, 10).map(a => a.des).sort((a, b) => a - b);
      this.desvio = ult[Math.floor(ult.length / 2)];
      if (this.amostras.length >= 40) this.pronto = true;
    } else if (m.t === 'metronomo' && m.inicio != null && this.aoMetronomo) this.aoMetronomo(m);
    else if (m.t === 'salvo' && this.aoSalvo) this.aoSalvo(m.arquivo);
  },
  servidor(tLocal = performance.now()) { return tLocal + this.desvio; },
  enviar(m) { this.ws.send(JSON.stringify(m)); },
};

// Hora do evento no relógio de performance.now (alguns navegadores antigos usam época).
function horaDoEvento(e) {
  const t = e.timeStamp, agora = performance.now();
  return (t > 0 && t <= agora + 5 && t > agora - 1000) ? t : agora;
}

// Notas caindo, uma por batida do metrônomo, iguais nas duas telas.
function desenharNotas(cv, inicio, bpm, acertos) {
  const g = cv.getContext('2d'), W = cv.width, H = cv.height, linha = H * 0.82, queda = 1500, passo = 60000 / bpm;
  g.fillStyle = '#111'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#555'; g.fillRect(0, linha - 3, W, 6);
  if (inicio == null) return;
  const agora = Relogio.servidor();
  const k0 = Math.max(0, Math.floor((agora - inicio - 300) / passo)), k1 = Math.floor((agora - inicio + queda) / passo);
  for (let k = k0; k <= k1; k++) {
    const falta = inicio + k * passo - agora, y = linha - falta / queda * linha;
    if (y > H + 40) continue;
    g.fillStyle = k % 4 === 0 ? '#ffb000' : '#3aa0ff';
    g.beginPath(); g.ellipse(W / 2, y, W * 0.18, 22, 0, 0, 7); g.fill();
  }
  if (acertos.length) {
    const u = acertos[acertos.length - 1];
    g.fillStyle = '#ddd'; g.font = `${Math.round(H * 0.05)}px sans-serif`; g.textAlign = 'center';
    g.fillText(`${u > 0 ? '+' : ''}${Math.round(u)} ms`, W / 2, H * 0.95);
  }
}

function batidaMaisPerto(t, inicio, bpm) {
  const passo = 60000 / bpm, k = Math.round((t - inicio) / passo);
  return { k, erro: t - (inicio + k * passo) };
}
