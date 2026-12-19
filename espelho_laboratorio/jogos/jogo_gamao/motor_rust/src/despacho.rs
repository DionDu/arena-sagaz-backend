//! O despachante: um pedido JSON entra, uma resposta JSON sai (research.md R-02;
//! `contracts/motor-gamao.md` §2).
//!
//! É **a mesma função** para o app (pela borda C, `ffi.rs`), para os scripts do
//! PC e para o executável do servidor (uma linha por pedido). Assim "o que o app
//! pergunta" e "o que o servidor pergunta" são literalmente o mesmo código.
//!
//! As doze operações do contrato: `rolar` (§2.1), `abertura` (§2.2),
//! `movimentos` (§2.3), `aplicar` (§2.4), `recusa` (§2.5), `estado` (§2.6),
//! `jogadas` e `contar` (§2.7), `buscar` (§2.8), `jogada_ideal` e
//! `jogada_automatica` (§2.9), e `padrao` (§2.11, a escrita padrão
//! internacional para o log e o banco). Todas levam no pedido o **texto do contrato** e o
//! nome da modalidade: os dados dependem do domínio do contrato, e as regras, do
//! tamanho da reta final da modalidade.
//!
//! Toda resposta é `{"ok": true, ...}` ou `{"ok": false, "erro": "<código>",
//! "detalhe": "<texto>"}`. Nenhum caminho daqui entra em pânico de propósito; se
//! entrar por acidente, a borda C transforma o pânico em `"erro": "panico"`.
//!
//! ⚠️ **O que a CPU nunca vê** (RF-GAM-041; contrato §3): `buscar` e
//! `jogada_ideal` recusam um pedido que traga a semente da partida, o número de
//! uma rolada ou as roladas da abertura. Com eles a CPU poderia calcular os dados
//! que ainda vão sair; sem eles, não há como.

use serde::Deserialize;
use serde_json::{json, Map, Value};

use crate::aleatorio::SplitMix64;
use crate::busca::{escolher, Escolha};
use crate::meta::{ler_meta, Meta};
use crate::niveis::escolher_no_nivel;
use crate::padrao::{gnubg_id, jogada_padrao, lugar_padrao};
use crate::contrato::{Contrato, Modalidade};
use crate::corrida::{estado, vencedor};
use crate::dados::{abertura, rolada_valida, rolar, Rolada};
use crate::fatos::{aplicar, ErroAplicar, Marcada};
use crate::gerador::{contar, jogadas, sequencias_legais};
use crate::posicao::{Jogador, Lugar, Movimento, Posicao};
use crate::recusa::{recusar, ErroDaRecusa, Recusa};
use crate::vez::{que_continuam, retratar, FeitoIlegal};

/// A maior semente aceita: 2³¹−1, a máscara `& 0x7FFFFFFF` da derivação em
/// `semente_da_partida.dart` (contrato §3). Cabe sem perda em JSON, Dart e Python.
pub const SEMENTE_MAXIMA: u64 = 0x7FFF_FFFF;

/// O maior número de rolada aceito. Uma partida de gamão leva algumas dezenas de
/// vezes; o teto só impede um número absurdo de atravessar a fronteira.
pub const NUMERO_MAXIMO: u64 = 0x7FFF_FFFF;

/// Os campos que dariam à CPU os dados que ainda vão sair (contrato §3).
const CAMPOS_DE_DADO_FUTURO: [&str; 4] = ["numero", "semente_da_partida", "roladas", "proxima_rolada"];

/// O pedido, como chega. Todo campo além de `operacao` é opcional AQUI, e cada
/// operação confere os que precisa: assim a mensagem de erro diz qual faltou.
/// Os números chegam como `Value` cru, lidos à mão, para que um número negativo,
/// grande demais ou com vírgula vire `pedido_invalido` (ou `dados_invalidos`), e
/// não `json_invalido`.
#[derive(Debug, Deserialize)]
struct Pedido {
    operacao: String,
    modalidade: Option<String>,
    /// O texto do contrato (o app o manda; o executável o põe, R-02).
    contrato: Option<String>,
    posicao: Option<String>,
    dados: Option<Value>,
    feitos: Option<Vec<String>>,
    movimentos: Option<Vec<String>>,
    marcadas: Option<Vec<String>>,
    de: Option<String>,
    para: Option<String>,
    quem: Option<Value>,
    nivel: Option<String>,
    semente: Option<Value>,
    numero: Option<Value>,
    meta: Option<Value>,
}

/// A resposta de erro, no formato do contrato.
pub fn erro(codigo: &str, detalhe: impl Into<String>) -> String {
    json!({"ok": false, "erro": codigo, "detalhe": detalhe.into()}).to_string()
}

/// Atende um pedido. Nunca devolve texto vazio nem JSON inválido.
pub fn despachar(pedido: &str) -> String {
    // O pedido é lido duas vezes: como valor cru (para ver os campos proibidos,
    // que a struct não declara) e como `Pedido`.
    let cru: Value = match serde_json::from_str(pedido) {
        Ok(v) => v,
        Err(e) => return erro("json_invalido", e.to_string()),
    };
    let Some(campos) = cru.as_object() else {
        return erro("pedido_invalido", "o pedido tem de ser um objeto JSON");
    };
    let pedido: Pedido = match serde_json::from_value(cru.clone()) {
        Ok(p) => p,
        Err(e) => return erro("pedido_invalido", e.to_string()),
    };
    // Cada operação devolve `Result<Value, String>`: no `Ok` o corpo da resposta
    // de sucesso (sem o `ok`), no `Err` a resposta de erro já pronta.
    let resposta = match pedido.operacao.as_str() {
        "rolar" => operacao_rolar(&pedido),
        "abertura" => operacao_abertura(&pedido),
        "movimentos" => operacao_movimentos(&pedido),
        "aplicar" => operacao_aplicar(&pedido),
        "recusa" => operacao_recusa(&pedido),
        "estado" => operacao_estado(&pedido),
        "jogadas" => operacao_jogadas(&pedido),
        "contar" => operacao_contar(&pedido),
        "buscar" => operacao_buscar(&pedido, campos),
        "jogada_ideal" => operacao_jogada_ideal(&pedido, campos),
        "jogada_automatica" => operacao_jogada_automatica(&pedido),
        "padrao" => operacao_padrao(&pedido),
        outra => Err(erro("operacao_desconhecida", format!("operacao desconhecida: {outra}"))),
    };
    match resposta {
        Ok(mut corpo) => {
            // O `ok: true` entra na frente; o resto é o corpo da operação.
            let mut tudo = Map::new();
            tudo.insert("ok".into(), Value::Bool(true));
            if let Value::Object(m) = &mut corpo {
                tudo.append(m);
            }
            Value::Object(tudo).to_string()
        }
        Err(texto) => texto,
    }
}

// ── Peças comuns às operações ────────────────────────────────────────────────

/// O contrato e a modalidade pedidos.
fn contrato_e_modalidade(pedido: &Pedido) -> Result<(Contrato, Modalidade), String> {
    let texto = pedido.contrato.as_deref().ok_or_else(|| erro("pedido_invalido", "falta o campo contrato"))?;
    let contrato = Contrato::ler(texto).map_err(|e| erro(e.codigo(), e.detalhe()))?;
    let nome = pedido.modalidade.as_deref().ok_or_else(|| erro("pedido_invalido", "falta o campo modalidade"))?;
    let modalidade = contrato.modalidade(nome).map_err(|e| erro(e.codigo(), e.detalhe()))?.clone();
    Ok((contrato, modalidade))
}

/// A posição do pedido.
fn posicao_do_pedido(pedido: &Pedido) -> Result<Posicao, String> {
    let texto = pedido.posicao.as_deref().ok_or_else(|| erro("pedido_invalido", "falta o campo posicao"))?;
    Posicao::ler(texto).map_err(|e| erro("posicao_invalida", e.to_string()))
}

/// A posição do pedido, recusada se a partida já acabou.
fn posicao_em_andamento(pedido: &Pedido) -> Result<Posicao, String> {
    let p = posicao_do_pedido(pedido)?;
    if let Some(v) = vencedor(&p) {
        return Err(erro("partida_terminada", format!("o J{} ja tirou as 15 pedras", v.numero())));
    }
    Ok(p)
}

/// Os dados do pedido: `[d1, d2]`, cada um de 1 a 6.
fn dados_do_pedido(pedido: &Pedido) -> Result<Rolada, String> {
    let v = pedido.dados.as_ref().ok_or_else(|| erro("pedido_invalido", "falta o campo dados"))?;
    // Só os itens que são inteiros naturais; se algum não for, as contagens
    // diferem e a rolada é recusada.
    let lista: Option<Vec<u64>> = v.as_array().map(|a| a.iter().filter_map(Value::as_u64).collect());
    let rolada = match (v.as_array(), lista) {
        (Some(a), Some(l)) if a.len() == l.len() => rolada_valida(&l),
        _ => None,
    };
    rolada.ok_or_else(|| erro("dados_invalidos", format!("dados {v}: esperava [d1, d2], cada um de 1 a 6")))
}

/// Um número natural do pedido, de 0 a `maximo`.
fn natural(v: Option<&Value>, nome: &str, maximo: u64) -> Result<u64, String> {
    let v = v.ok_or_else(|| erro("pedido_invalido", format!("falta o campo {nome}")))?;
    match v.as_u64() {
        Some(n) if n <= maximo => Ok(n),
        _ => Err(erro("pedido_invalido", format!("{nome} = {v}: esperava um inteiro de 0 a {maximo}"))),
    }
}

/// Uma lista de movimentos do pedido (`feitos` ou `movimentos`); um texto que
/// não é movimento é `pedido_invalido`.
fn lista_de_movimentos(lista: Option<&Vec<String>>) -> Result<Vec<Movimento>, String> {
    lista
        .map(|l| l.as_slice())
        .unwrap_or_default()
        .iter()
        .map(|t| Movimento::ler(t).ok_or_else(|| erro("pedido_invalido", format!("movimento torto: {t:?}"))))
        .collect()
}

/// Um lugar do pedido (`de`, `para`).
fn lugar(texto: &str, nome: &str) -> Result<Lugar, String> {
    Lugar::ler(texto).ok_or_else(|| erro("pedido_invalido", format!("{nome} = {texto:?}: esperava 1 a 24, m ou f")))
}

/// A lista de movimentos como texto.
fn textos(movimentos: &[Movimento]) -> Vec<String> {
    movimentos.iter().map(Movimento::texto).collect()
}

/// O fim em JSON: `null` ou `{"vencedor": 1 | 2}`.
fn fim_em_json(fim: Option<Jogador>) -> Value {
    fim.map_or(Value::Null, |j| json!({"vencedor": j.numero()}))
}

/// Recusa um pedido que traga algum dado futuro (contrato §3).
fn recusar_dado_futuro(campos: &Map<String, Value>, operacao: &str) -> Result<(), String> {
    for nome in CAMPOS_DE_DADO_FUTURO {
        if campos.contains_key(nome) {
            return Err(erro(
                "pedido_invalido",
                format!("{operacao} nao recebe {nome}: a CPU nunca ve os dados que ainda vao sair"),
            ));
        }
    }
    Ok(())
}

/// A meta do pedido, se veio, lida e conferida (`meta.rs`).
fn meta_do_pedido(pedido: &Pedido, p: &Posicao, reta: u8) -> Result<Option<Meta>, String> {
    match &pedido.meta {
        Some(v) => ler_meta(v, p, reta).map(Some).map_err(|detalhe| erro("pedido_invalido", detalhe)),
        None => Ok(None),
    }
}

// ── As operações ─────────────────────────────────────────────────────────────

/// `rolar` (§2.1): a rolada `numero` da partida de semente `semente`.
fn operacao_rolar(pedido: &Pedido) -> Result<Value, String> {
    let (contrato, _) = contrato_e_modalidade(pedido)?;
    let semente = natural(pedido.semente.as_ref(), "semente", SEMENTE_MAXIMA)?;
    let numero = natural(pedido.numero.as_ref(), "numero", NUMERO_MAXIMO)?;
    Ok(json!({"dados": rolar(semente, numero, contrato.dados.dominio)}))
}

/// `abertura` (§2.2): quem começa e com que dados.
fn operacao_abertura(pedido: &Pedido) -> Result<Value, String> {
    let (contrato, _) = contrato_e_modalidade(pedido)?;
    let semente = natural(pedido.semente.as_ref(), "semente", SEMENTE_MAXIMA)?;
    let a = abertura(semente, contrato.dados.dominio);
    Ok(json!({"roladas": a.roladas, "comeca": a.comeca, "dados": a.dados, "proxima_rolada": a.proxima_rolada}))
}

/// `movimentos` (§2.3): o retrato da vez em andamento.
fn operacao_movimentos(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    let feitos = lista_de_movimentos(pedido.feitos.as_ref())?;
    let r = retratar(&p, dados, &feitos, m.tamanho_da_reta_final)
        .map_err(|FeitoIlegal(i)| erro("movimento_ilegal_na_lista", format!("feitos[{i}] nao continua jogada nenhuma")))?;
    // Os destinos viram um objeto JSON com a origem em texto como chave.
    let mut destinos = Map::new();
    for (origem, lista) in &r.destinos {
        let itens: Vec<Value> = lista.iter().map(|d| json!({"para": d.para.texto(), "dados": d.dados})).collect();
        destinos.insert(origem.texto(), Value::Array(itens));
    }
    Ok(json!({
        "destinos": destinos,
        "dados_restantes": r.dados_restantes,
        "completa": r.completa,
        "sem_escolha": r.sem_escolha,
        "sem_jogada": r.sem_jogada,
        "jogada_unica": r.jogada_unica.as_deref().map(textos),
    }))
}

/// `aplicar` (§2.4): a posição depois da vez, os fatos e as marcadas.
fn operacao_aplicar(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_do_pedido(pedido)?;
    let movimentos = lista_de_movimentos(pedido.movimentos.as_ref())?;
    let marcadas: Vec<Marcada> = pedido
        .marcadas
        .as_deref()
        .unwrap_or_default()
        .iter()
        .map(|t| {
            Marcada::ler(t)
                .ok_or_else(|| erro("pedido_invalido", format!("marcadas = {t:?}: esperava um lugar, ou lugar+quantas por cima")))
        })
        .collect::<Result<_, _>>()?;
    let a = aplicar(&p, &movimentos, &marcadas, m.tamanho_da_reta_final).map_err(|e| match e {
        ErroAplicar::PartidaTerminada => erro("partida_terminada", "a partida ja tinha acabado"),
        ErroAplicar::MovimentoIlegal(i) => erro("movimento_ilegal_na_lista", format!("movimentos[{i}] nao e legal")),
        ErroAplicar::MarcadasInvalidas(motivo) => erro("pedido_invalido", format!("marcadas: {motivo}")),
    })?;
    let f = &a.fatos;
    let comidas: Vec<Value> = f.comidas.iter().map(|c| json!({"lugar": c.lugar.to_string(), "de": c.de.numero()})).collect();
    Ok(json!({
        "posicao": a.posicao.escrever(),
        "fatos": {
            "jogador": f.jogador.numero(),
            "movimentos": textos(&f.movimentos),
            "comidas": comidas,
            "entradas_do_meio": f.entradas_do_meio,
            "tiradas": f.tiradas,
            "pilhas_na_reta_final": f.pilhas_na_reta_final,
            "maior_pilha": f.maior_pilha,
            "sem_jogada": f.sem_jogada,
            "fim": fim_em_json(f.fim),
        },
        "marcadas": a.marcadas.iter().map(|m| m.texto()).collect::<Vec<_>>(),
        "marcadas_a_salvo": a.marcadas_a_salvo,
    }))
}

/// `recusa` (§2.5): o motivo de um gesto recusado.
fn operacao_recusa(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    let feitos = lista_de_movimentos(pedido.feitos.as_ref())?;
    let de = lugar(pedido.de.as_deref().ok_or_else(|| erro("pedido_invalido", "falta o campo de"))?, "de")?;
    let para = pedido.para.as_deref().map(|t| lugar(t, "para")).transpose()?;
    let quem = match &pedido.quem {
        None => None,
        Some(v) => Some(
            v.as_u64()
                .and_then(Jogador::de_numero)
                .ok_or_else(|| erro("pedido_invalido", format!("quem = {v}: esperava 1 ou 2")))?,
        ),
    };
    // Os dois lugares também no vocabulário padrão (§2.11), vistos por quem
    // tocou; sem o `quem`, por quem tem a vez. É o que o log guarda na recusa.
    let visto_por = quem.unwrap_or(p.vez);
    let de_padrao = lugar_padrao(de, visto_por);
    let para_padrao = para.map(|l| lugar_padrao(l, visto_por));
    match recusar(&p, dados, &feitos, de, para, quem, m.tamanho_da_reta_final) {
        Ok(Recusa::Regra(codigo)) => Ok(json!({"regra": codigo, "de_padrao": de_padrao, "para_padrao": para_padrao})),
        Ok(Recusa::MovimentoAceito) => Err(erro("movimento_aceito", "o gesto e um movimento aceito; nao ha recusa")),
        Err(ErroDaRecusa::Feito(i)) => Err(erro("movimento_ilegal_na_lista", format!("feitos[{i}] nao continua jogada nenhuma"))),
        Err(ErroDaRecusa::OrigemSemPedra) => Err(erro("pedido_invalido", "a origem nao tem pedra de quem joga nem do adversario")),
    }
}

/// `estado` (§2.6): a corrida, o "bem atrás", a reta final e o fim.
fn operacao_estado(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_do_pedido(pedido)?;
    let e = estado(&p, m.limiar_bem_atras_milesimos, m.tamanho_da_reta_final);
    Ok(json!({"corrida": e.corrida, "bem_atras": e.bem_atras, "todas_na_reta_final": e.todas_na_reta_final, "fim": fim_em_json(e.fim)}))
}

/// `jogadas` (§2.7): as posições finais distintas, em ordem do texto.
fn operacao_jogadas(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    let lista: Vec<Value> = jogadas(&p, dados, m.tamanho_da_reta_final)
        .iter()
        .map(|j| json!({"posicao": j.posicao.escrever(), "movimentos": textos(&j.movimentos)}))
        .collect();
    Ok(json!({"jogadas": lista}))
}

/// `contar` (§2.7): quantas posições finais distintas.
fn operacao_contar(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    Ok(json!({"total": contar(&p, dados, m.tamanho_da_reta_final)}))
}

/// A resposta de uma escolha da busca.
fn escolha_em_json(e: Escolha) -> Value {
    json!({
        "movimentos": textos(&e.movimentos),
        "acao": e.acao,
        "posicoes_avaliadas": e.posicoes_avaliadas,
        "profundidade": e.profundidade,
        "parada": e.parada,
        "avaliacao_j1": e.avaliacao_j1,
        "tempo_ms": e.tempo_ms,
    })
}

/// `buscar` (§2.8): a jogada da CPU no nível pedido.
fn operacao_buscar(pedido: &Pedido, campos: &Map<String, Value>) -> Result<Value, String> {
    recusar_dado_futuro(campos, "buscar")?;
    let (_, m) = contrato_e_modalidade(pedido)?;
    let nome = pedido.nivel.as_deref().ok_or_else(|| erro("pedido_invalido", "falta o campo nivel"))?;
    // O nível tem de existir (o `magno` não existe): ele dá a profundidade, as
    // candidatas e o ruído (busca.rs, niveis.rs).
    let nivel = m.nivel(nome).map_err(|e| erro(e.codigo(), e.detalhe()))?;
    // A semente DA VEZ, que sorteia o ruído do nível (R-09). A da partida não
    // chega aqui: `recusar_dado_futuro` já a recusou.
    let semente = natural(pedido.semente.as_ref(), "semente", SEMENTE_MAXIMA)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    // Com a meta, a busca é dirigida (o lado da pessoa no desafio, T033).
    let meta = meta_do_pedido(pedido, &p, m.tamanho_da_reta_final)?;
    Ok(escolha_em_json(escolher_no_nivel(&p, dados, nivel, semente, &m.pesos, m.tamanho_da_reta_final, meta.as_ref())))
}

/// `jogada_ideal` (§2.9): a jogada do Tex sem ruído.
fn operacao_jogada_ideal(pedido: &Pedido, campos: &Map<String, Value>) -> Result<Value, String> {
    recusar_dado_futuro(campos, "jogada_ideal")?;
    for nome in ["nivel", "semente"] {
        if campos.contains_key(nome) {
            return Err(erro("pedido_invalido", format!("jogada_ideal nao recebe {nome}")));
        }
    }
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    let meta = meta_do_pedido(pedido, &p, m.tamanho_da_reta_final)?;
    // O Tex sem ruído: o nível mais fundo da modalidade (contrato.rs), pela
    // busca sem sorteio nenhum.
    let e = escolher(&p, dados, m.nivel_mais_fundo(), &m.pesos, m.tamanho_da_reta_final, meta.as_ref());
    // Com a meta é a DICA do desafio (RF-GAM-174), que também diz a "pista": a
    // origem do 1º movimento (a pilha que a tela acende antes da jogada inteira).
    let pista = match (&meta, e.movimentos.first()) {
        (Some(_), Some(m1)) => json!(m1.origem.texto()),
        _ => Value::Null,
    };
    let mut resposta = escolha_em_json(e);
    if meta.is_some() {
        resposta["pista"] = pista;
    }
    Ok(resposta)
}

/// `jogada_automatica` (§2.9; RF-GAM-101): o tempo acabou; os movimentos que
/// faltam, sorteados pela semente da vez entre as jogadas completas que
/// continuam os feitos.
fn operacao_jogada_automatica(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    let p = posicao_em_andamento(pedido)?;
    let dados = dados_do_pedido(pedido)?;
    let feitos = lista_de_movimentos(pedido.feitos.as_ref())?;
    let semente = natural(pedido.semente.as_ref(), "semente", SEMENTE_MAXIMA)?;
    let reta = m.tamanho_da_reta_final;
    let todas = sequencias_legais(&p, dados, reta);
    if !feitos.is_empty() {
        if let Some(i) = crate::vez::primeiro_feito_ilegal(&todas, &feitos) {
            return Err(erro("movimento_ilegal_na_lista", format!("feitos[{i}] nao continua jogada nenhuma")));
        }
    }
    // As que continuam os feitos, uma por posição final, em ordem do texto
    // (a mesma deduplicação de `jogadas`, para o sorteio não depender de quantas
    // ordens levam à mesma posição).
    let mut por_texto = std::collections::BTreeMap::new();
    for s in que_continuam(&todas, &feitos) {
        let mut final_ = s.posicao.clone();
        final_.vez = p.vez.outro();
        por_texto.entry(final_.escrever()).or_insert_with(|| s.movimentos[feitos.len()..].to_vec());
    }
    let opcoes: Vec<Vec<Movimento>> = por_texto.into_values().collect();
    let faltam = if opcoes.is_empty() {
        Vec::new()
    } else {
        let i = SplitMix64::new(semente).abaixo_de(opcoes.len() as u64) as usize;
        opcoes[i].clone()
    };
    Ok(json!({"movimentos": textos(&faltam)}))
}

/// `padrao` (§2.11): a situação e a jogada na escrita padrão internacional (o
/// GNU Backgammon ID e a notação `8/5* 6/5`), para o log e o banco. Os `dados`
/// e os `movimentos` são opcionais: sem dados, o ID diz "ainda por rolar"; sem
/// movimentos, a jogada sai vazia.
fn operacao_padrao(pedido: &Pedido) -> Result<Value, String> {
    let (_, m) = contrato_e_modalidade(pedido)?;
    // Em andamento: a situação de uma vez só existe com a partida viva.
    let p = posicao_em_andamento(pedido)?;
    let dados = match pedido.dados {
        Some(_) => Some(dados_do_pedido(pedido)?),
        None => None,
    };
    let movimentos = lista_de_movimentos(pedido.movimentos.as_ref())?;
    let jogada = jogada_padrao(&p, &movimentos, m.tamanho_da_reta_final).map_err(|e| match e {
        ErroAplicar::PartidaTerminada => erro("partida_terminada", "a partida ja tinha acabado"),
        ErroAplicar::MovimentoIlegal(i) => erro("movimento_ilegal_na_lista", format!("movimentos[{i}] nao e legal")),
        ErroAplicar::MarcadasInvalidas(motivo) => erro("pedido_invalido", format!("marcadas: {motivo}")),
    })?;
    Ok(json!({"gnubg_id": gnubg_id(&p, dados), "jogada": jogada}))
}
