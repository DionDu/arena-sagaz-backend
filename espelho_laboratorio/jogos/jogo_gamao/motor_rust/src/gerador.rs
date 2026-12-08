//! O gerador das jogadas completas de uma vez (research.md R-04; RF-GAM-004, 031).
//!
//! Uma **jogada** é a vez inteira: dois movimentos na rolada comum, quatro na
//! dupla (ou menos, quando a regra não deixa mais). O gerador:
//!
//! 1. gera, por recursão, todas as **sequências** de passos com os dados (os
//!    dois dados nas duas ordens; quatro iguais na dupla), parando quando nenhum
//!    dado que sobrou pode ser usado;
//! 2. fica só com as que usam **o máximo de dados**; se só dá para usar um dado
//!    de uma rolada comum, fica com as que usam **o maior** (se alguma o usa);
//! 3. **deduplica pela posição final** (o texto canônico), guardando uma
//!    sequência por posição: a primeira na ordem estável da recursão.
//!
//! As jogadas saem **ordenadas pelo texto canônico da posição final** (R-06): é
//! a ordem que o sorteio do ruído e os desempates usam, e ela não depende de como
//! a recursão andou.
//!
//! Sem jogada nenhuma (a pedra do meio não entra, ou nada anda), a lista sai
//! **vazia**: a vez passa (RF-GAM-004).

use std::collections::{BTreeMap, BTreeSet};

use crate::posicao::{Jogador, Movimento, Posicao};
use crate::regras::{aplicar_passo, passos};

/// Uma sequência de passos, com o dado que cada um gastou.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Sequencia {
    /// Os movimentos, na ordem em que foram feitos.
    pub movimentos: Vec<Movimento>,
    /// O dado que cada movimento gastou (mesmo comprimento de `movimentos`).
    pub dados: Vec<u8>,
    /// A posição depois da sequência, AINDA com a vez de quem jogou (quem passa
    /// a vez é [`jogadas`], ao montar a posição final).
    pub posicao: Posicao,
}

/// Uma jogada completa e a posição em que ela deixa o tabuleiro.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Jogada {
    /// A posição final, já com a vez do outro.
    pub posicao: Posicao,
    /// Os movimentos (a 1ª sequência que chegou a esta posição).
    pub movimentos: Vec<Movimento>,
    /// O dado de cada movimento.
    pub dados: Vec<u8>,
}

/// Os dados de uma rolada, na ordem em que a recursão os tenta: a dupla vira
/// quatro iguais; a rolada comum, as duas ordens.
fn ordens_dos_dados(dados: [u8; 2]) -> Vec<Vec<u8>> {
    if dados[0] == dados[1] {
        vec![vec![dados[0]; 4]]
    } else {
        vec![vec![dados[0], dados[1]], vec![dados[1], dados[0]]]
    }
}

/// A recursão: a partir de `atual`, gasta os `restantes` na ordem dada. Uma
/// sequência termina quando o próximo dado não tem passo; na rolada comum o
/// dado seguinte é tentado mesmo assim, porque a outra ordem já cobre "pular"
/// o 1º dado e usar só o 2º.
fn explorar(atual: &Sequencia, j: Jogador, restantes: &[u8], reta: u8, saida: &mut Vec<Sequencia>) {
    let Some((&d, depois)) = restantes.split_first() else {
        // Acabaram os dados: a sequência está completa.
        saida.push(atual.clone());
        return;
    };
    let lista = passos(&atual.posicao, j, d, reta);
    if lista.is_empty() {
        // Este dado não anda: a sequência para aqui (na dupla, os outros dados
        // iguais também não andariam, a posição é a mesma).
        saida.push(atual.clone());
        return;
    }
    for m in lista {
        let mut proxima = atual.clone();
        aplicar_passo(&mut proxima.posicao, j, m);
        proxima.movimentos.push(m);
        proxima.dados.push(d);
        explorar(&proxima, j, depois, reta, saida);
    }
}

/// Todas as sequências LEGAIS da vez (já filtradas pelo máximo de dados e pelo
/// maior), sem deduplicar. É o que a `vez` usa para saber quais movimentos
/// continuam alguma jogada completa.
pub fn sequencias_legais(pos: &Posicao, dados: [u8; 2], reta: u8) -> Vec<Sequencia> {
    let j = pos.vez;
    let inicio = Sequencia { movimentos: Vec::new(), dados: Vec::new(), posicao: pos.clone() };
    let mut todas = Vec::new();
    for ordem in ordens_dos_dados(dados) {
        explorar(&inicio, j, &ordem, reta, &mut todas);
    }
    // 2a. Só as que usam o máximo de dados.
    let maximo = todas.iter().map(|s| s.movimentos.len()).max().unwrap_or(0);
    if maximo == 0 {
        return Vec::new();
    }
    todas.retain(|s| s.movimentos.len() == maximo);
    // 2b. Rolada comum com um dado só usável: o maior, se algum usa o maior.
    if maximo == 1 && dados[0] != dados[1] {
        let maior = dados[0].max(dados[1]);
        if todas.iter().any(|s| s.dados[0] == maior) {
            todas.retain(|s| s.dados[0] == maior);
        }
    }
    todas
}

/// As jogadas completas, uma por posição final distinta, em ordem do texto
/// canônico da posição final. Vazia = sem jogada (a vez passa).
pub fn jogadas(pos: &Posicao, dados: [u8; 2], reta: u8) -> Vec<Jogada> {
    // `BTreeMap` com o texto como chave: deduplica E ordena. O `entry(...)
    // .or_insert(...)` só guarda a 1ª sequência que chega a cada posição.
    let mut por_texto: BTreeMap<String, Jogada> = BTreeMap::new();
    for s in sequencias_legais(pos, dados, reta) {
        let mut final_ = s.posicao;
        final_.vez = pos.vez.outro();
        por_texto
            .entry(final_.escrever())
            .or_insert(Jogada { posicao: final_, movimentos: s.movimentos, dados: s.dados });
    }
    por_texto.into_values().collect()
}

/// Quantas posições finais distintas a vez tem: "o perft do gamão", o número
/// que a conferência compara com o GNU Backgammon (R-11).
pub fn contar(pos: &Posicao, dados: [u8; 2], reta: u8) -> u64 {
    jogadas(pos, dados, reta).len() as u64
}

/// A chave binária de uma posição (as casas, o meio e o fora; a vez fica de fora,
/// porque numa mesma camada ela é a mesma para todas). Arrays têm ordem pronta
/// em Rust, e é isso que deixa o `BTreeSet` deduplicar sem escrever texto.
type Chave = ([i8; 25], [u8; 2], [u8; 2]);

fn chave(p: &Posicao) -> Chave {
    (p.casas, p.meio, p.fora)
}

/// As posições finais distintas da vez, **sem os movimentos e sem a ordem do
/// texto canônico**: o caminho leve para quem só quer saber aonde a rolada pode
/// levar, que é a resposta do adversário na 2ª conta do Tex (T031; `busca.rs`),
/// chamada 21 vezes por candidata.
///
/// ⚠️ **A regra é a mesma de [`jogadas`]**, e o teste `tests/gerador_leve.rs`
/// exige o MESMO conjunto de posições nas duas em milhares de posições: o
/// [`jogadas`] é o conferido contra o GNU Backgammon (0 divergências em 100 mil
/// casos, T023), e a equivalência leva a conferência até aqui.
///
/// **Por que é mais rápido**: em vez de seguir cada sequência até o fim (na
/// dupla, a mesma posição é alcançada por muitas ordens de movimento), anda em
/// **camadas**, uma por dado, e cada camada guarda cada posição uma vez só. Uma
/// posição sem passo para o dado da camada termina ali, com os dados que já
/// usou; as que andam seguem para a próxima camada. No fim, as mesmas duas
/// obrigações de [`sequencias_legais`]: o máximo de dados e, com um dado só
/// usável na rolada comum, o maior.
///
/// A ordem do resultado é a das chaves binárias: estável, mas não a do texto
/// canônico (quem desempata pela ordem usa [`jogadas`]).
pub fn posicoes_finais(pos: &Posicao, dados: [u8; 2], reta: u8) -> Vec<Posicao> {
    let j = pos.vez;
    // As folhas: (posição, quantos dados usou, o 1º dado usado; 0 = nenhum).
    let mut folhas: Vec<(Posicao, usize, u8)> = Vec::new();
    for ordem in ordens_dos_dados(dados) {
        // A camada de partida: só a posição do começo, sem dado usado.
        let mut camada: Vec<Posicao> = vec![pos.clone()];
        for (usados, &d) in ordem.iter().enumerate() {
            let mut proxima: BTreeMap<Chave, Posicao> = BTreeMap::new();
            for p in &camada {
                let lista = passos(p, j, d, reta);
                if lista.is_empty() {
                    // Este dado não anda: a sequência termina aqui.
                    folhas.push((p.clone(), usados, ordem[0]));
                    continue;
                }
                for m in lista {
                    let mut q = p.clone();
                    aplicar_passo(&mut q, j, m);
                    proxima.entry(chave(&q)).or_insert(q);
                }
            }
            camada = proxima.into_values().collect();
        }
        // As que gastaram todos os dados da ordem.
        folhas.extend(camada.into_iter().map(|p| (p, ordem.len(), ordem[0])));
    }
    // Só as que usam o máximo de dados.
    let maximo = folhas.iter().map(|f| f.1).max().unwrap_or(0);
    if maximo == 0 {
        return Vec::new();
    }
    folhas.retain(|f| f.1 == maximo);
    // Rolada comum com um dado só usável: o maior, se algum o usa. Com um dado
    // usado, o "1º dado" da ordem é o que andou.
    if maximo == 1 && dados[0] != dados[1] {
        let maior = dados[0].max(dados[1]);
        if folhas.iter().any(|f| f.2 == maior) {
            folhas.retain(|f| f.2 == maior);
        }
    }
    // Uma vez cada posição, com a vez do outro.
    let mut vistas: BTreeSet<Chave> = BTreeSet::new();
    let mut finais = Vec::new();
    for (mut p, _, _) in folhas {
        if vistas.insert(chave(&p)) {
            p.vez = j.outro();
            finais.push(p);
        }
    }
    finais
}
