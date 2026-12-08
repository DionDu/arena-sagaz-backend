//! A leitura do `contrato_gamao.json` (research.md R-18; `contracts/motor-gamao.md` §4).
//!
//! O contrato guarda o que é **da modalidade** (a montagem inicial, o tamanho da
//! reta final, o limiar do "bem atrás", os níveis e os pesos da avaliação), a
//! constante de domínio dos **dados** e os números do **desafio**. Um número
//! existe **num lugar só**: o app passa o texto do contrato no pedido, e o
//! executável do servidor o lê de um arquivo. O pedido diz apenas o NOME da
//! modalidade e do nível.
//!
//! ⚠️ **Modalidade é dado** (aviso 5 do `tasks.md`): este é o único arquivo de
//! `src/` que pode escrever o nome de uma modalidade entre aspas, e hoje nem ele
//! precisa (o cadeado é `tests/literal_da_modalidade.rs`).
//!
//! ⚠️ **O Magno não é nível do gamão** (research.md R-18): ele não joga gamão, e a
//! recusa é do app. Um contrato que o traga é recusado aqui, e um pedido que o cite
//! recebe `nivel_desconhecido`.
//!
//! O `serde` (`#[derive(Deserialize)]`) gera o código que transforma o JSON nestas
//! estruturas. Ele já recusa sozinho texto no lugar de número, número negativo num
//! campo sem sinal, campo obrigatório faltando e (com `deny_unknown_fields`) campo
//! que ninguém conhece, que quase sempre é um nome escrito errado. O que ele não
//! sabe (uma chance acima de 1000, por exemplo) é conferido em [`Contrato::ler`].

// `BTreeMap` é o mapa ordenado do Rust: a ordem de iteração é a das chaves, e
// não muda de uma execução para outra (o `HashMap` mudaria, R-06).
use std::collections::BTreeMap;

use serde::Deserialize;

use crate::posicao::Posicao;

/// O nome que nunca pode ser nível do gamão (research.md R-18).
const NIVEL_PROIBIDO: &str = "magno";

/// O que pode dar errado com o contrato, ou com o que se pede a ele. Cada
/// variante vira um código de erro da fronteira (§2 do contrato).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ErroContrato {
    /// O texto não é um contrato válido (JSON torto, campo faltando, texto no
    /// lugar de número, chance fora de 0 a 1000, profundidade fora de 1-2...).
    Invalido(String),
    /// O pedido citou uma modalidade que o contrato não tem.
    ModalidadeDesconhecida(String),
    /// O pedido citou um nível que a modalidade não tem (o `magno` incluído).
    NivelDesconhecido(String),
}

impl ErroContrato {
    /// O código da fronteira.
    pub fn codigo(&self) -> &'static str {
        match self {
            ErroContrato::Invalido(_) => "contrato_invalido",
            ErroContrato::ModalidadeDesconhecida(_) => "modalidade_desconhecida",
            ErroContrato::NivelDesconhecido(_) => "nivel_desconhecido",
        }
    }

    /// O texto do campo `detalhe`.
    pub fn detalhe(&self) -> String {
        match self {
            ErroContrato::Invalido(motivo) => format!("contrato invalido: {motivo}"),
            ErroContrato::ModalidadeDesconhecida(nome) => format!("modalidade desconhecida: {nome}"),
            ErroContrato::NivelDesconhecido(nome) => format!("nivel desconhecido: {nome}"),
        }
    }
}

/// O contrato inteiro.
///
/// `#[serde(deny_unknown_fields)]` faz o `serde` recusar um campo que não está
/// aqui. O `_comentario` é o único campo "livre": ele existe para quem lê o JSON,
/// e o motor o aceita e ignora.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Contrato {
    /// A explicação para quem lê o arquivo; o motor não usa.
    #[serde(rename = "_comentario", default)]
    pub comentario: Option<String>,
    /// A versão do formato do contrato.
    pub versao: String,
    /// O jogo do contrato; tem de ser `gamao` (um contrato de outro jogo passado
    /// por engano é recusado aqui, e não vira uma partida estranha).
    pub jogo: String,
    /// A fórmula da semente de cada vez, em texto: documentação para as pontas
    /// que a derivam (o app e o job). O motor recebe a semente pronta.
    pub formula_da_semente: String,
    /// A constante de domínio e as fórmulas escritas dos dados (R-05).
    pub dados: Dados,
    /// As modalidades, pelo nome.
    pub por_modalidade: BTreeMap<String, Modalidade>,
    /// Os números do Desafio do Dia de gamão (R-30).
    pub desafio: Desafio,
}

/// Os dados (research.md R-05).
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Dados {
    /// A constante que separa a corrente dos dados da do ruído: a rolada `n` de
    /// uma partida de semente `s` é o SplitMix64 semeado com `s × dominio + n`.
    /// ⚠️ Nunca muda depois de publicada: mudá-la troca os dados de todas as
    /// partidas e desafios já jogados.
    pub dominio: u64,
    /// A fórmula da rolada, escrita (documentação).
    pub formula: String,
    /// A fórmula da abertura, escrita (documentação).
    pub abertura: String,
}

/// Uma modalidade.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Modalidade {
    /// A explicação para quem lê o arquivo; o motor não usa.
    #[serde(rename = "_comentario", default)]
    pub comentario: Option<String>,
    /// A montagem inicial, no texto canônico da posição (R-03).
    pub posicao_inicial: String,
    /// Quantos triângulos tem a reta final de cada lado (6 no tradicional; a
    /// modalidade-sonda usa 5 para provar que o número é dado, R-19).
    pub tamanho_da_reta_final: u8,
    /// O "bem atrás": a pessoa precisa andar pelo menos estes milésimos a mais
    /// que o adversário (200 = 20%, RF-GAM-136).
    pub limiar_bem_atras_milesimos: u32,
    /// Os níveis, pelo nome (`cacau`, `pita`, `tex`).
    pub niveis: BTreeMap<String, Nivel>,
    /// Os pesos da avaliação (R-07).
    pub pesos: Pesos,
    /// O erro médio por jogada de cada nível, medido na fase 1 (R-12), em
    /// milésimos de ponto de equidade do GNU Backgammon; `null` até a medição.
    pub erro_medio_medido: BTreeMap<String, Option<u32>>,
    /// As chaves de texto do guia "Como jogar" (os textos moram nos `.arb`).
    pub guia: Guia,
}

/// Um nível (research.md R-08 e R-09).
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Nivel {
    /// 1 = avalia cada posição final; 2 = o Tex: leva as melhores a uma 2ª conta
    /// com a média das 21 roladas do adversário.
    pub profundidade: u8,
    /// Quantas jogadas a profundidade 2 leva à 2ª conta (0 na profundidade 1).
    pub candidatas: u32,
    /// Até quanto abaixo da melhor nota uma jogada ainda é "plausível" para o
    /// sorteio do erro, na unidade da avaliação.
    pub margem: u32,
    /// A chance de o nível sortear entre as plausíveis em vez de jogar a melhor,
    /// em milésimos (0 a 1000).
    pub chance_do_erro_milesimos: u32,
    /// A chance da cegueira (R-09), em milésimos (0 a 1000).
    pub chance_da_cegueira_milesimos: u32,
    /// O relógio da vez, em segundos; `null` = sem relógio (a Cacau, D-05).
    pub relogio_s: Option<u32>,
}

/// Os pesos da avaliação (R-07), inteiros. Cada termo é medido do ponto de vista
/// de quem joga; o peso diz quanto ele vale na nota.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pesos {
    /// A corrida: a diferença de passos que falta a cada um.
    pub corrida: i32,
    /// As pedras sozinhas que o adversário alcança.
    pub sozinha_exposta: i32,
    /// As pilhas em sequência na frente das pedras do adversário.
    pub bloqueio: i32,
    /// Os triângulos da própria reta final com 2+ pedras.
    pub reta_final_trancada: i32,
    /// As pilhas de 2+ na reta final do adversário.
    pub ancora: i32,
    /// As pedras no meio.
    pub meio: i32,
    /// As pedras já tiradas.
    pub tirada: i32,
    /// A tabela por triângulo (§8zzzz103 das decisões do dono, 08/12/2026): um
    /// peso por medida de [`crate::avaliacao::atributos_do_lado`], aprendido contra
    /// o GNU Backgammon no laboratório (`calibracao/ajustar_pesos_gamao.py`) e
    /// somado à nota dos sete termos. Ausente no contrato, vale zero (as duas
    /// listas vazias), e a nota é só a dos sete termos.
    #[serde(default)]
    pub por_triangulo: PesosPorTriangulo,
}

/// A tabela por triângulo: uma lista de [`crate::avaliacao::ATRIBUTOS_POR_LADO`]
/// pesos para o lado que NÃO tem a vez (`sem_vez`, quem acabou de jogar) e outra
/// para o lado que TEM a vez (`com_vez`). Duas listas, e não uma, porque o mesmo
/// tabuleiro vale diferente para quem vai rolar agora e para quem espera (a pedra
/// sozinha de quem espera é a que pode ser comida); e é por serem por PAPEL, e não
/// por jogador, que a nota continua antissimétrica.
#[derive(Debug, Clone, Default, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PesosPorTriangulo {
    /// Os pesos das medidas do lado que acabou de jogar.
    pub sem_vez: Vec<i32>,
    /// Os pesos das medidas do lado que vai rolar.
    pub com_vez: Vec<i32>,
}

/// As chaves de texto do guia.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Guia {
    /// As chaves, na ordem dos passos.
    pub chaves: Vec<String>,
}

/// Os números do desafio (R-30): o ponto de partida, que o painel pode afinar
/// por desafio (RF-GAM-233).
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Desafio {
    /// Quantas sequências de dados ao acaso calibram cada proposta.
    pub sequencias: u32,
    /// A faixa de acerto de cada personagem, em milésimos: `[mínimo, máximo]`.
    pub faixas_milesimos: BTreeMap<String, [u32; 2]>,
    /// O menor número de jogadas de uma meta.
    pub j_minimo: u32,
    /// O maior número de jogadas de uma meta.
    pub j_maximo: u32,
    /// Quantas vezes o job ajusta P e J antes de desistir de uma proposta.
    pub maximo_de_ajustes: u32,
}

/// Uma chance em milésimos tem de caber em 0 a 1000.
fn conferir_milesimos(valor: u32, onde: &str) -> Result<(), ErroContrato> {
    if valor > 1000 {
        return Err(ErroContrato::Invalido(format!("{onde} = {valor}, fora de 0 a 1000")));
    }
    Ok(())
}

impl Contrato {
    /// Lê e valida o texto do contrato.
    ///
    /// O `?` depois de uma chamada que devolve `Result` quer dizer: "se deu erro,
    /// devolva esse erro agora; se deu certo, siga com o valor".
    pub fn ler(texto: &str) -> Result<Contrato, ErroContrato> {
        let contrato: Contrato =
            serde_json::from_str(texto).map_err(|e| ErroContrato::Invalido(e.to_string()))?;
        contrato.validar()?;
        Ok(contrato)
    }

    /// O que o `serde` não confere sozinho.
    fn validar(&self) -> Result<(), ErroContrato> {
        if self.jogo != "gamao" {
            return Err(ErroContrato::Invalido(format!("jogo = {}, e nao gamao", self.jogo)));
        }
        if self.dados.dominio == 0 {
            // Com domínio zero, `s × 0 + n` daria a mesma rolada para toda semente.
            return Err(ErroContrato::Invalido("dados.dominio = 0".into()));
        }
        if self.por_modalidade.is_empty() {
            return Err(ErroContrato::Invalido("nenhuma modalidade".into()));
        }
        for (nome, m) in &self.por_modalidade {
            m.validar(nome)?;
        }
        self.desafio.validar()
    }

    /// A modalidade pelo nome.
    pub fn modalidade(&self, nome: &str) -> Result<&Modalidade, ErroContrato> {
        self.por_modalidade
            .get(nome)
            .ok_or_else(|| ErroContrato::ModalidadeDesconhecida(nome.to_string()))
    }
}

impl Modalidade {
    /// Confere os números da modalidade.
    fn validar(&self, nome: &str) -> Result<(), ErroContrato> {
        // A montagem inicial tem de ser uma posição válida no texto canônico.
        Posicao::ler(&self.posicao_inicial)
            .map_err(|e| ErroContrato::Invalido(format!("{nome}.posicao_inicial: {e}")))?;
        // A tabela por triângulo: as duas listas vazias (sem tabela) ou as duas com
        // uma posição por medida; um tamanho errado deslocaria todos os pesos.
        let t = &self.pesos.por_triangulo;
        let tamanho_certo = |v: &Vec<i32>| v.len() == crate::avaliacao::ATRIBUTOS_POR_LADO;
        if !(t.sem_vez.is_empty() && t.com_vez.is_empty()) && !(tamanho_certo(&t.sem_vez) && tamanho_certo(&t.com_vez)) {
            return Err(ErroContrato::Invalido(format!(
                "{nome}.pesos.por_triangulo: {} e {} pesos, e nao {} e {}",
                t.sem_vez.len(),
                t.com_vez.len(),
                crate::avaliacao::ATRIBUTOS_POR_LADO,
                crate::avaliacao::ATRIBUTOS_POR_LADO
            )));
        }
        // A reta final vai de 1 a 6 triângulos: com mais de 6 ela entraria no
        // quadrante vizinho, e o desenho do tabuleiro em pé deixaria de valer.
        if self.tamanho_da_reta_final == 0 || self.tamanho_da_reta_final > 6 {
            return Err(ErroContrato::Invalido(format!(
                "{nome}.tamanho_da_reta_final = {}, fora de 1 a 6",
                self.tamanho_da_reta_final
            )));
        }
        conferir_milesimos(self.limiar_bem_atras_milesimos, &format!("{nome}.limiar_bem_atras_milesimos"))?;
        if self.niveis.is_empty() {
            return Err(ErroContrato::Invalido(format!("{nome}: nenhum nivel")));
        }
        if self.niveis.contains_key(NIVEL_PROIBIDO) {
            return Err(ErroContrato::Invalido(format!(
                "{nome}: o {NIVEL_PROIBIDO} nao e nivel do gamao (research.md R-18)"
            )));
        }
        for (n, nivel) in &self.niveis {
            let onde = format!("{nome}.niveis.{n}");
            if nivel.profundidade == 0 || nivel.profundidade > 2 {
                return Err(ErroContrato::Invalido(format!(
                    "{onde}.profundidade = {}, fora de 1 a 2",
                    nivel.profundidade
                )));
            }
            // Na profundidade 2, sem candidata nenhuma a 2ª conta não teria o
            // que olhar; na 1, candidatas não querem dizer nada e ficam em 0.
            if nivel.profundidade == 2 && nivel.candidatas == 0 {
                return Err(ErroContrato::Invalido(format!("{onde}: profundidade 2 sem candidatas")));
            }
            if nivel.profundidade == 1 && nivel.candidatas != 0 {
                return Err(ErroContrato::Invalido(format!("{onde}: candidatas so na profundidade 2")));
            }
            conferir_milesimos(nivel.chance_do_erro_milesimos, &format!("{onde}.chance_do_erro_milesimos"))?;
            conferir_milesimos(nivel.chance_da_cegueira_milesimos, &format!("{onde}.chance_da_cegueira_milesimos"))?;
            if nivel.relogio_s == Some(0) {
                return Err(ErroContrato::Invalido(format!("{onde}.relogio_s = 0 (use null para sem relogio)")));
            }
        }
        // O erro medido só existe para quem é nível.
        for n in self.erro_medio_medido.keys() {
            if !self.niveis.contains_key(n) {
                return Err(ErroContrato::Invalido(format!("{nome}.erro_medio_medido.{n}: nivel que nao existe")));
            }
        }
        Ok(())
    }

    /// O nível pelo nome. O `magno` cai aqui como qualquer nome desconhecido.
    pub fn nivel(&self, nome: &str) -> Result<&Nivel, ErroContrato> {
        self.niveis
            .get(nome)
            .ok_or_else(|| ErroContrato::NivelDesconhecido(nome.to_string()))
    }

    /// O nível **mais fundo** da modalidade: o de maior profundidade e, entre
    /// eles, o de mais candidatas (no empate, o 1º em ordem alfabética, a ordem
    /// do `BTreeMap`). É o que a `jogada_ideal` usa, sem ruído (RF-GAM-173): no
    /// tradicional é o Tex. Escolhido pelos números, e não pelo nome, para o
    /// código não escrever o nome de nível nenhum (a sonda, que tem um nível a
    /// menos, usa o mais fundo dela). O contrato validado tem pelo menos um nível.
    pub fn nivel_mais_fundo(&self) -> &Nivel {
        let mut escolhido: Option<&Nivel> = None;
        for n in self.niveis.values() {
            // O `>` estrito mantém o 1º no empate.
            if escolhido.map_or(true, |e| (n.profundidade, n.candidatas) > (e.profundidade, e.candidatas)) {
                escolhido = Some(n);
            }
        }
        escolhido.expect("o contrato validado tem pelo menos um nivel")
    }
}

impl Desafio {
    /// Confere os números do desafio.
    fn validar(&self) -> Result<(), ErroContrato> {
        if self.sequencias == 0 {
            return Err(ErroContrato::Invalido("desafio.sequencias = 0".into()));
        }
        if self.j_minimo < 2 || self.j_maximo > 8 || self.j_minimo > self.j_maximo {
            return Err(ErroContrato::Invalido(format!(
                "desafio: J de {} a {}, e tem de ficar entre 2 e 8, em ordem",
                self.j_minimo, self.j_maximo
            )));
        }
        // As faixas: cada uma dentro de 0 a 1000 e com o mínimo antes do máximo;
        // e, de personagem para personagem, em ordem (a da Cacau acaba antes de a
        // da Pita começar, e a da Pita antes da do Tex).
        let mut anterior: Option<(String, u32)> = None;
        for quem in ["cacau", "pita", "tex"] {
            let faixa = self
                .faixas_milesimos
                .get(quem)
                .ok_or_else(|| ErroContrato::Invalido(format!("desafio.faixas_milesimos sem {quem}")))?;
            let [minimo, maximo] = *faixa;
            conferir_milesimos(maximo, &format!("desafio.faixas_milesimos.{quem}"))?;
            if minimo > maximo {
                return Err(ErroContrato::Invalido(format!("desafio.faixas_milesimos.{quem}: {minimo} > {maximo}")));
            }
            if let Some((outro, fim)) = &anterior {
                if minimo < *fim {
                    return Err(ErroContrato::Invalido(format!(
                        "desafio.faixas_milesimos: a de {quem} comeca antes de a de {outro} acabar"
                    )));
                }
            }
            anterior = Some((quem.to_string(), maximo));
        }
        if self.faixas_milesimos.len() != 3 {
            return Err(ErroContrato::Invalido("desafio.faixas_milesimos: so cacau, pita e tex".into()));
        }
        Ok(())
    }
}
