//! A vez em andamento: o que a tela acende (research.md R-04; RF-GAM-004, 031,
//! 122, 131; `contracts/motor-gamao.md` §2.3).
//!
//! A pessoa move uma pedra de cada vez. A cada toque, a tela pergunta: com a
//! posição do COMEÇO da vez, os dados e os movimentos já feitos, para onde cada
//! pedra ainda pode ir? A resposta só traz os movimentos que **continuam alguma
//! jogada completa legal** (com o máximo de dados): um movimento que deixaria um
//! dado sem uso, quando havia como usar os dois, nem aparece.
//!
//! A conta é simples porque o gerador já sabe todas as sequências legais da vez
//! ([`sequencias_legais`], sem deduplicar e em todas as ordens): os feitos são
//! um PREFIXO de algumas delas, e o próximo passo de cada uma é um destino.
//!
//! **A soma.** Uma pedra pode andar os dois dados de uma vez (ou três, ou quatro,
//! na dupla) quando a sequência legal a leva adiante sem tocar em outra: o
//! destino da soma aparece com a lista dos dados, na ordem em que a pedra os
//! anda, e só existe se cada parada do caminho também for legal (é o gerador
//! quem garante, porque ele anda um dado de cada vez). A tela manda de volta os
//! movimentos de um dado cada (`13-8`, `8-6`), na ordem da lista.

use std::collections::BTreeMap;

use crate::gerador::{jogadas, sequencias_legais, Sequencia};
use crate::posicao::{Lugar, Movimento, Posicao};
use crate::regras::aplicar_passo;

/// Um destino de uma pedra.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Destino {
    /// Para onde ela vai (um triângulo, ou fora).
    pub para: Lugar,
    /// Os dados que ela anda, na ordem (um só, ou a soma).
    pub dados: Vec<u8>,
}

/// O retrato da vez em andamento.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RetratoDaVez {
    /// Para cada lugar com pedra de quem joga (na posição depois dos feitos),
    /// os destinos possíveis; lista vazia = essa pedra não anda agora.
    pub destinos: BTreeMap<Lugar, Vec<Destino>>,
    /// Os dados que ainda faltam usar, do maior para o menor.
    pub dados_restantes: Vec<u8>,
    /// Os feitos já são uma jogada completa: o "Pronto" acende.
    pub completa: bool,
    /// A vez inteira tem uma posição final só (a tela anima sozinha).
    pub sem_escolha: bool,
    /// A vez não tem jogada nenhuma (passa).
    pub sem_jogada: bool,
    /// Quando `sem_escolha`: a sequência a animar.
    pub jogada_unica: Option<Vec<Movimento>>,
    /// A posição depois dos feitos (ainda com a vez de quem joga).
    pub posicao_atual: Posicao,
}

/// Por que os feitos não são aceitos: o índice do 1º que não continua nenhuma
/// jogada legal.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FeitoIlegal(pub usize);

/// As sequências legais de que os feitos são prefixo.
pub fn que_continuam<'a>(todas: &'a [Sequencia], feitos: &[Movimento]) -> Vec<&'a Sequencia> {
    todas
        .iter()
        .filter(|s| s.movimentos.len() >= feitos.len() && s.movimentos[..feitos.len()] == *feitos)
        .collect()
}

/// O índice do 1º feito que nenhuma sequência legal aceita (`None` = todos ok).
pub fn primeiro_feito_ilegal(todas: &[Sequencia], feitos: &[Movimento]) -> Option<usize> {
    (1..=feitos.len()).find(|&n| que_continuam(todas, &feitos[..n]).is_empty()).map(|n| n - 1)
}

/// Monta o retrato da vez.
pub fn retratar(inicio: &Posicao, dados: [u8; 2], feitos: &[Movimento], reta: u8) -> Result<RetratoDaVez, FeitoIlegal> {
    let todas = sequencias_legais(inicio, dados, reta);
    if let Some(i) = primeiro_feito_ilegal(&todas, feitos) {
        return Err(FeitoIlegal(i));
    }
    let k = feitos.len();
    let continuam = que_continuam(&todas, feitos);

    // A posição depois dos feitos (os passos são legais: o prefixo foi achado).
    let j = inicio.vez;
    let mut atual = inicio.clone();
    for m in feitos {
        aplicar_passo(&mut atual, j, *m);
    }

    // Os destinos: para cada sequência, o passo k, e a soma enquanto a mesma
    // pedra segue andando (a origem do passo seguinte é o destino do anterior).
    // Por origem e destino guarda-se a forma com MENOS dados; empatado, a 1ª na
    // ordem das listas de dados (do maior para o menor).
    let mut melhor: BTreeMap<(Lugar, Lugar), Vec<u8>> = BTreeMap::new();
    for s in &continuam {
        if s.movimentos.len() == k {
            continue;
        }
        let origem = s.movimentos[k].origem;
        let mut usados = Vec::new();
        for i in k..s.movimentos.len() {
            let m = s.movimentos[i];
            if i > k && m.origem != s.movimentos[i - 1].destino {
                break;
            }
            usados.push(s.dados[i]);
            let chave = (origem, m.destino);
            let trocar = match melhor.get(&chave) {
                None => true,
                Some(atual) => (usados.len(), std::cmp::Reverse(usados.clone())) < (atual.len(), std::cmp::Reverse(atual.clone())),
            };
            if trocar {
                melhor.insert(chave, usados.clone());
            }
            if m.destino == Lugar::Fora {
                break;
            }
        }
    }
    let mut destinos: BTreeMap<Lugar, Vec<Destino>> = BTreeMap::new();
    // Todo lugar com pedra de quem joga entra, mesmo sem destino.
    if atual.meio[j.indice()] > 0 {
        destinos.insert(Lugar::Meio, Vec::new());
    }
    for t in 1..=crate::posicao::TRIANGULOS {
        if atual.pedras(j, t) > 0 {
            destinos.insert(Lugar::Triangulo(t), Vec::new());
        }
    }
    for ((origem, para), dados_usados) in melhor {
        destinos.entry(origem).or_default().push(Destino { para, dados: dados_usados });
    }
    // Em cada origem: primeiro os de um dado, depois as somas; dentro delas, o
    // mais perto primeiro (menos passos andados).
    for lista in destinos.values_mut() {
        lista.sort_by_key(|d| (d.dados.len(), d.dados.iter().map(|&x| u32::from(x)).sum::<u32>()));
    }

    // Os dados que faltam. Quando os feitos admitem mais de um jeito de gastar
    // os dados (tirar com número maior: o 6 e o 5 tiram a pedra do 4), vale a
    // convenção "a pedra gasta o MENOR dado que basta": fica a lista restante
    // maior.
    let completa = continuam.iter().any(|s| s.movimentos.len() == k);
    let dados_restantes = if completa {
        Vec::new()
    } else {
        continuam
            .iter()
            .map(|s| {
                // Os dados que a sequência ainda gasta depois dos feitos. Na
                // dupla parcialmente bloqueada, o dado que nenhuma sequência
                // consegue usar não conta: ele não é "restante", é perdido.
                let mut r = s.dados[k..].to_vec();
                r.sort_unstable_by(|a, b| b.cmp(a));
                r
            })
            .max()
            .unwrap_or_default()
    };

    // A vez inteira: sem jogada, ou com uma posição final só.
    let finais = jogadas(inicio, dados, reta);
    let sem_jogada = finais.is_empty();
    let sem_escolha = finais.len() == 1;
    let jogada_unica = if sem_escolha { Some(finais[0].movimentos.clone()) } else { None };

    Ok(RetratoDaVez { destinos, dados_restantes, completa, sem_escolha, sem_jogada, jogada_unica, posicao_atual: atual })
}
