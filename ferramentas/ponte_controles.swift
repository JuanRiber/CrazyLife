// Ponte dos controles da Nintendo para o jogo.
//
// No Mac, o Firefox não recebe os Joy-Con (nem o Pro Controller) ligados por Bluetooth, mas o macOS recebe: o framework
// GameController até junta o Joy-Con esquerdo e o direito num controle só, "Joy-Con (L/R)". Esta ponte lê esses controles
// e entrega o estado ao jogo em http://127.0.0.1:8770/ (Server-Sent Events, um JSON a cada mudança). O jogo (listPads no
// index.html) acrescenta esses controles à lista, já no mapa padrão (por posição, como Xbox e PlayStation).
//
// Cada controle vai com o seu tipo no campo "t": "par" (os dois Joy-Con juntos), "pro" (Pro Controller e parecidos) e
// "jcl" / "jcr" (um Joy-Con sozinho, esquerdo ou direito: a pessoa segura deitado e ele entra como um controle à parte,
// então quatro Joy-Con podem ser quatro jogadores).
//
// Desde 20/12/2026 a ponte também entrega qualquer outro controle que o macOS recebe (tipo "gen": 8BitDo, Xbox,
// PlayStation, genéricos), com o nome que o macOS dá. Motivo: um 8BitDo Ultimate 2 por Bluetooth não entrou no jogo pelo
// Chrome, e o macOS pega alguns controles pelo GameController sem repassar ao navegador. O jogo só usa um controle "gen"
// quando o navegador não recebe aquele mesmo controle (veja PONTE_GEN no index.html), para ninguém entrar em dobro.
//
// Compila e roda sozinha pelo jogar.command:  swiftc -O ferramentas/ponte_controles.swift -o ferramentas/ponte_controles
// Uso à mão:  ferramentas/ponte_controles   (Ctrl+C para parar)
//   --ver         não abre a porta: só mostra, a cada mudança, o que o macOS entrega de cada controle (o nome de cada botão
//                 apertado) e o que a ponte mandaria ao jogo. Serve para conferir um controle novo.
//   --porta N     outra porta (para teste)
//   --autoteste   confere o mapa do Joy-Con sozinho, sem precisar de controle, e sai

import AppKit
import GameController
import Network

setvbuf(stdout, nil, _IOLBF, 0)
let ARGS = CommandLine.arguments
func arg(_ nome: String) -> String? {
    if let i = ARGS.firstIndex(of: nome), i + 1 < ARGS.count { return ARGS[i + 1] }
    return nil
}
let PORTA = NWEndpoint.Port(rawValue: UInt16(arg("--porta") ?? "") ?? 8770)!
let VER = ARGS.contains("--ver")

// Tipo de cada controle que a ponte entrega, pela categoria e pelo nome que o macOS dá a ele (n) e se ele tem o conjunto
// completo de botões; nil: a ponte não entrega (controle sem o conjunto completo que não é um Joy-Con, como o Siri Remote).
func tipoPorNome(_ n0: String, completo: Bool) -> String? {
    let n = n0.lowercased()
    if n.contains("joy-con") || n.contains("switch") || n.contains("nintendo") {
        if n.contains("joy-con (l)") { return "jcl" }
        if n.contains("joy-con (r)") { return "jcr" }
        guard completo else { return nil }
        return n.contains("joy-con") ? "par" : "pro"
    }
    return completo ? "gen" : nil
}
func tipo(_ c: GCController) -> String? {
    tipoPorNome(c.productCategory + " " + (c.vendorName ?? ""), completo: c.extendedGamepad != nil)
}
func solto(_ t: String?) -> Bool { t == "jcl" || t == "jcr" }

// ---------- o par de Joy-Con e o Pro Controller (conjunto completo de botões) ----------
// Mapa padrão do navegador, por posição: 0 baixo, 1 direita, 2 esquerda, 3 cima, 4 L, 5 R, 6 ZL, 7 ZR, 8 −, 9 +,
// 10/11 analógicos apertados, 12-15 direcional (cima, baixo, esquerda, direita), 16 Home.
// O GameController nomeia pelo rótulo (A é o da direita no Switch), então B vai para o 0 e A para o 1.
// Nos outros controles (gen) o A é o de baixo, como no Xbox: A no 0, B no 1, X no 2, Y no 3.
func estado(_ g: GCExtendedGamepad, nintendo: Bool = true) -> (String, [Double]) {
    let frente: [GCControllerButtonInput?] = nintendo ? [g.buttonB, g.buttonA, g.buttonY, g.buttonX] : [g.buttonA, g.buttonB, g.buttonX, g.buttonY]
    let bs: [GCControllerButtonInput?] = frente + [g.leftShoulder, g.rightShoulder,
                                          g.leftTrigger, g.rightTrigger, g.buttonOptions, g.buttonMenu,
                                          g.leftThumbstickButton, g.rightThumbstickButton,
                                          g.dpad.up, g.dpad.down, g.dpad.left, g.dpad.right, g.buttonHome]
    let b = bs.map { ($0?.isPressed ?? false) ? "1" : "0" }.joined()
    let a = [g.leftThumbstick.xAxis.value, -g.leftThumbstick.yAxis.value, g.rightThumbstick.xAxis.value, -g.rightThumbstick.yAxis.value]
    return (b, a.map { (Double($0) * 100).rounded() / 100 })
}

// ---------- um Joy-Con sozinho, deitado ----------
// Os botões vêm pelo nome que o macOS dá a cada um (um Joy-Con sozinho pode não ter o conjunto completo de cima) e vão para
// as mesmas posições do mapa padrão, olhando o Joy-Con deitado: 0 baixo, 1 direita, 2 esquerda, 3 cima, 4 SL, 5 SR,
// 9 pausa (+ ou −), 10 analógico apertado, 12-15 direcional (cima, baixo, esquerda, direita), se ele tiver um, 16 Home ou captura.
// O analógico não vale para nada, como em todo controle do jogo (não entra num lugar, não navega no camarim, não toca):
// só o apertar dele conta, como botão.
// Deitado, o botão de baixo é o A, o da direita o X, o da esquerda o B e o de cima o Y (a mesma leitura que o SDL faz).
// O 8 fica vazio de propósito: no camarim do jogo, o 8 tira a pessoa do lugar.
// Botão com um nome que não está aqui não se perde: vai para as posições 17 em diante (em ordem alfabética), e dá para
// usá-lo no jogo por "Personalizar um controle".
let SOLTO: [[String]] = [
    ["Button A"], ["Button X"], ["Button B"], ["Button Y"],
    ["Left Shoulder"], ["Right Shoulder"], ["Left Trigger"], ["Right Trigger"],
    [], ["Button Menu", "Button Options"],
    ["Left Thumbstick Button", "Right Thumbstick Button"], [],
    ["Direction Pad Up"], ["Direction Pad Down"], ["Direction Pad Left"], ["Direction Pad Right"],
    ["Button Home", "Button Share"]]
let SOLTO_USADOS = Set(SOLTO.joined())

// O macOS entrega o analógico também como quatro "botões" (Left Thumbstick Up, ...): esses ficam de fora de tudo.
func direcaoDoAnalogico(_ n: String) -> Bool { n.contains("Thumbstick ") && !n.hasSuffix("Button") }

// apertados: nomes dos botões apertados agora; todos: nomes de todos os botões que o controle tem
func soltoBotoes(_ apertados: Set<String>, _ todos: [String]) -> String {
    var s = SOLTO.map { $0.contains(where: apertados.contains) ? "1" : "0" }.joined()
    for n in todos.sorted() where !SOLTO_USADOS.contains(n) && !direcaoDoAnalogico(n) { s += apertados.contains(n) ? "1" : "0" }
    return s
}

// comAnalogico: só para mostrar no --ver (aí as direções do analógico contam depois da metade do curso)
func apertados(_ p: GCPhysicalInputProfile, comAnalogico: Bool = false) -> Set<String> {
    var ap = Set<String>()
    for (n, b) in p.buttons {
        if direcaoDoAnalogico(n) { if comAnalogico && b.value > 0.5 { ap.insert(n) } }
        else if b.isPressed { ap.insert(n) }
    }
    return ap
}

func estadoSolto(_ p: GCPhysicalInputProfile) -> (String, [Double]) {
    let st = p.dpads["Left Thumbstick"] ?? p.dpads["Right Thumbstick"] ?? p.dpads["Direction Pad"]
    let a = [Double(st?.xAxis.value ?? 0), -Double(st?.yAxis.value ?? 0), 0, 0]
    return (soltoBotoes(apertados(p), Array(p.buttons.keys)), a.map { ($0 * 100).rounded() / 100 })
}

if ARGS.contains("--autoteste") {
    let todos = SOLTO.joined() + ["Botão Estranho", "Left Thumbstick Up", "Left Thumbstick Left", "Right Thumbstick Down"]
    let casos: [(String, Int)] = [("Button A", 0), ("Button X", 1), ("Button B", 2), ("Button Y", 3), ("Left Shoulder", 4),
        ("Right Shoulder", 5), ("Left Trigger", 6), ("Right Trigger", 7), ("Button Menu", 9), ("Button Options", 9),
        ("Left Thumbstick Button", 10), ("Right Thumbstick Button", 10), ("Direction Pad Up", 12), ("Direction Pad Down", 13),
        ("Direction Pad Left", 14), ("Direction Pad Right", 15), ("Button Home", 16), ("Button Share", 16), ("Botão Estranho", 17)]
    var falhas = 0
    for (nome, pos) in casos {
        let s = Array(soltoBotoes([nome], Array(todos)))
        let ok = s.count == 18 && s.enumerated().allSatisfy { ($0.element == "1") == ($0.offset == pos) }
        if !ok { falhas += 1; print("autoteste: \(nome) devia acender só a posição \(pos), veio \(String(s))") }
    }
    if soltoBotoes([], Array(todos)) != String(repeating: "0", count: 18) { falhas += 1; print("autoteste: nada apertado devia ser tudo 0") }
    if soltoBotoes(["Button A", "Left Shoulder"], ["Button A", "Left Shoulder"]) != "10001000000000000" { falhas += 1; print("autoteste: dois botões juntos") }
    if soltoBotoes(["Left Thumbstick Up", "Right Thumbstick Down"], Array(todos)) != String(repeating: "0", count: 18) { falhas += 1; print("autoteste: o analógico não devia acender nada") }
    let tipos: [(String, Bool, String?)] = [("Joy-Con (L)", false, "jcl"), ("Joy-Con (R)", false, "jcr"), ("Joy-Con (L/R)", true, "par"),
        ("Nintendo Switch Pro Controller Pro Controller", true, "pro"), ("Switch Pro Controller", false, nil),
        ("Gamepad 8BitDo Ultimate 2 Wireless", true, "gen"), ("Xbox One Xbox Wireless Controller", true, "gen"),
        ("DualSense DualSense Wireless Controller", true, "gen"), ("Siri Remote", false, nil)]
    for (n, comp, esperado) in tipos where tipoPorNome(n, completo: comp) != esperado {
        falhas += 1; print("autoteste: \(n) devia ser \(esperado ?? "nil"), veio \(tipoPorNome(n, completo: comp) ?? "nil")")
    }
    print(falhas == 0 ? "autoteste: ok (\(casos.count + 3 + tipos.count) casos)" : "autoteste: \(falhas) falha(s)")
    exit(falhas == 0 ? 0 : 1)
}

// ---------- o que vai para o jogo ----------
var vagas: [ObjectIdentifier: Int] = [:]          // controle -> número fixo (0, 1, ...) enquanto estiver ligado
var clientes: [NWConnection] = []
var sujo = true
var soltos = 0                                    // quantos Joy-Con sozinhos estão ligados
var ultimoJson = ""

func json() -> String {
    var pads: [String] = []
    for c in GCController.controllers() {
        guard let t = tipo(c), let k = vagas[ObjectIdentifier(c)] else { continue }
        let b: String, a: [Double]
        if solto(t) { (b, a) = estadoSolto(c.physicalInputProfile) }
        else if let g = c.extendedGamepad { (b, a) = estado(g, nintendo: t != "gen") }
        else { continue }
        let nome = (c.vendorName ?? (t == "gen" ? "Controle" : "Nintendo")).replacingOccurrences(of: "\"", with: "").replacingOccurrences(of: "\\", with: "")
        pads.append("{\"k\":\(k),\"t\":\"\(t)\",\"nome\":\"\(nome)\",\"b\":\"\(b)\",\"a\":[\(a.map { String($0) }.joined(separator: ","))]}")
    }
    return "{\"pads\":[\(pads.joined(separator: ","))]}"
}

func enviar() {
    ultimoJson = json()
    let msg = "data: \(ultimoJson)\n\n".data(using: .utf8)!
    for c in clientes { c.send(content: msg, completion: .contentProcessed { e in if e != nil { c.cancel() } }) }
    sujo = false
}

func contaSoltos() { soltos = GCController.controllers().filter { solto(tipo($0)) && vagas[ObjectIdentifier($0)] != nil }.count }

func liga(_ c: GCController) {
    guard let t = tipo(c), vagas[ObjectIdentifier(c)] == nil else { return }
    let usadas = Set(vagas.values)
    vagas[ObjectIdentifier(c)] = (0...).first { !usadas.contains($0) }!
    if solto(t) { c.physicalInputProfile.valueDidChangeHandler = { _, _ in sujo = true } }
    else { c.extendedGamepad?.valueChangedHandler = { _, _ in sujo = true } }
    contaSoltos()
    print("ponte: entrou \(c.vendorName ?? "?") como controle \(vagas[ObjectIdentifier(c)]!) (\(t))")
    sujo = true
}

let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
GCController.shouldMonitorBackgroundEvents = true      // o Firefox fica na frente; a ponte lê em segundo plano
NotificationCenter.default.addObserver(forName: .GCControllerDidConnect, object: nil, queue: .main) { n in liga(n.object as! GCController) }
NotificationCenter.default.addObserver(forName: .GCControllerDidDisconnect, object: nil, queue: .main) { n in
    let c = n.object as! GCController
    if vagas.removeValue(forKey: ObjectIdentifier(c)) != nil { print("ponte: saiu \(c.vendorName ?? "?")") }
    contaSoltos()
    sujo = true
}
GCController.controllers().forEach(liga)

if VER {
    // Só olhar: o que o macOS entrega de cada controle, a cada mudança.
    print("ponte (--ver): mostrando os controles que o macOS entrega; Ctrl+C para parar")
    var antes = ""
    Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { _ in
        var linhas: [String] = []
        for c in GCController.controllers() {
            let p = c.physicalInputProfile, t = tipo(c)
            var l = "- \(c.vendorName ?? "?") | categoria: \(c.productCategory) | tipo na ponte: \(t ?? "não entregue")"
            l += " | conjunto completo: \(c.extendedGamepad != nil) | botões: \(p.buttons.keys.sorted().joined(separator: ", "))"
            l += "\n    apertados: \(apertados(p, comAnalogico: true).sorted().joined(separator: ", "))"
            if let t = t {
                if solto(t) { l += "\n    para o jogo: \(estadoSolto(p).0)" }
                else if let g = c.extendedGamepad { l += "\n    para o jogo: \(estado(g, nintendo: t != "gen").0)" }
            }
            linhas.append(l)
        }
        let agora = linhas.isEmpty ? "nenhum controle ligado" : linhas.joined(separator: "\n")
        if agora != antes { print(agora); antes = agora }
    }
    app.run()
}

// Só este computador fala com a ponte (127.0.0.1): ela não fica aberta para a rede.
// Se a porta estiver ocupada (quase sempre é outra ponte que ficou aberta), tenta de novo por uns segundos e desiste avisando,
// em vez de ficar rodando sem servir para nada.
let inicio = Date()
var ouvinte: NWListener?
var abriu = false
func falhou(_ porque: String) {
    if !abriu && Date().timeIntervalSince(inicio) > 8 {
        print("ponte: não consegui abrir a porta \(PORTA) (\(porque)). Deve haver outra ponte aberta: feche-a e abra o jogo de novo.")
        exit(1)
    }
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { abrir() }
}
// Página fechada ou recarregada: a leitura termina, e a conexão é cancelada (sai de clientes pelo stateUpdateHandler).
// Sem isto as conexões fechadas ficavam abertas na ponte para sempre, uma a cada recarga da página (visto em 20/12/2026).
func fimDaPagina(_ con: NWConnection) {
    con.receive(minimumIncompleteLength: 1, maximumLength: 8192) { _, _, fim, erro in
        if fim || erro != nil { con.cancel() } else { fimDaPagina(con) }
    }
}
func abrir() {
    let par = NWParameters.tcp
    par.requiredLocalEndpoint = NWEndpoint.hostPort(host: "127.0.0.1", port: PORTA)
    guard let o = try? NWListener(using: par) else { falhou("não deu para criar a escuta"); return }
    o.newConnectionHandler = { con in
        con.start(queue: .main)
        // lê o pedido (qualquer um) e responde com o fluxo de eventos
        con.receive(minimumIncompleteLength: 1, maximumLength: 8192) { _, _, _, _ in
            let cab = "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-cache\r\nConnection: keep-alive\r\nAccess-Control-Allow-Origin: *\r\n\r\nretry: 2000\n\n"
            con.send(content: cab.data(using: .utf8)!, completion: .contentProcessed { _ in })
            clientes.append(con)
            sujo = true
            fimDaPagina(con)
        }
        con.stateUpdateHandler = { st in
            switch st { case .failed, .cancelled: clientes.removeAll { $0 === con }; default: break }
        }
    }
    o.stateUpdateHandler = { st in
        switch st {
        case .ready:
            if !abriu { abriu = true; print("ponte dos controles da Nintendo em http://127.0.0.1:\(PORTA)/") }
        case .failed(let e), .waiting(let e):
            o.stateUpdateHandler = nil
            o.cancel()
            falhou("\(e)")
        default: break
        }
    }
    ouvinte = o
    o.start(queue: .main)
}
abrir()

var ultimo = Date()
Timer.scheduledTimer(withTimeInterval: 0.004, repeats: true) { _ in
    // Um Joy-Con sozinho nem sempre avisa cada mudança: com algum ligado, a ponte também compara o estado a cada volta.
    if soltos > 0 && !sujo && json() != ultimoJson { sujo = true }
    if sujo || Date().timeIntervalSince(ultimo) > 1 { enviar(); ultimo = Date() }      // a cada mudança, e um sinal por segundo
}
app.run()
