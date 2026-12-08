//! Por que o movimento não foi aceito (research.md R-14; RF-GAM-004, RF-GAM-020;
//! `contracts/motor-gamao.md` §2.5).
//!
//! Quando a pessoa arrasta uma pedra para onde não pode (ou toca numa que não
//! anda), a faixa de aviso explica o motivo com palavras do dia a dia. O motivo
//! vem do MOTOR, e não da tela: a tela não sabe regra nenhuma.
//!
//! A resposta é **um** código, o primeiro que vale nesta ordem:
//!
//! 1. `nao_e_sua_vez`: quem tocou não é quem joga (só se o pedido diz quem tocou);
//! 2. `nao_e_sua_pedra`: a pedra é do adversário;
//! 3. `dados_usados`: a jogada já está completa;
//! 4. `pedra_do_meio_primeiro`: há pedra no meio, e a tocada é outra;
//! 5. o movimento é aceito: não há recusa (`movimento_aceito`, que não é código
//!    da tabela, e sim o aviso de que a pergunta não cabia);
//! 6. o motivo da própria pedra: `triangulo_trancado`, `ainda_nao_pode_tirar`,
//!    `tirar_so_a_mais_longe` ou `sem_destino_com_esses_dados`;
//! 7. o movimento existe sozinho, mas não deixa completar a vez: `precisa_usar_o_maior`
//!    (só um dado anda, e tem de ser o maior) ou `precisa_usar_os_dois`.
//!
//! ⚠️ **A lista de códigos é esta** ([`CODIGOS`]): a dimensão do banco
//! (`jogo_gamao.tb901_regra_recusa`) nasce dela, na mesma ordem, e a T046 compara
//! as duas. O papel (o R-14) segue o motor, não o contrário.

use crate::gerador::sequencias_legais;
use crate::posicao::{Jogador, Lugar, Movimento, Posicao};
use crate::regras::{mais_longe, passos, pode_tirar, trancado};
use crate::vez::{retratar, FeitoIlegal};

/// Os códigos que a recusa emite, na ordem do `nu_regra` da `tb901_regra_recusa`
/// (1 a 10; o 9999 `desconhecido` é do banco, para um app mais novo).
pub const CODIGOS: [&str; 10] = [
    "nao_e_sua_pedra",
    "pedra_do_meio_primeiro",
    "sem_destino_com_esses_dados",
    "triangulo_trancado",
    "ainda_nao_pode_tirar",
    "tirar_so_a_mais_longe",
    "precisa_usar_os_dois",
    "precisa_usar_o_maior",
    "dados_usados",
    "nao_e_sua_vez",
];

/// A resposta da recusa.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Recusa {
    /// O motivo, um dos [`CODIGOS`].
    Regra(&'static str),
    /// O gesto é um movimento aceito: não havia o que recusar.
    MovimentoAceito,
}

/// O que torna a pergunta inválida (não é recusa: é pedido errado).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ErroDaRecusa {
    /// Um dos feitos não continua jogada nenhuma (o índice dele).
    Feito(usize),
    /// A origem não tem pedra nenhuma (ou é "fora").
    OrigemSemPedra,
}

/// Quantos passos uma pedra em `l` ainda anda até sair (o meio fica a 25).
fn distancia_do_lugar(j: Jogador, l: Lugar) -> u8 {
    match l {
        Lugar::Meio => crate::posicao::TRIANGULOS + 1,
        Lugar::Triangulo(t) => j.distancia(t),
        Lugar::Fora => 0,
    }
}

/// O motivo de um gesto recusado.
///
/// - `inicio`: a posição do começo da vez; `dados`: a rolada; `feitos`: os
///   movimentos já feitos nesta vez;
/// - `de`: a pedra tocada; `para`: onde ela foi solta (`None` = só tocou);
/// - `quem`: quem tocou, quando a tela sabe (`None` = não confere a vez).
pub fn recusar(
    inicio: &Posicao,
    dados: [u8; 2],
    feitos: &[Movimento],
    de: Lugar,
    para: Option<Lugar>,
    quem: Option<Jogador>,
    reta: u8,
) -> Result<Recusa, ErroDaRecusa> {
    let j = inicio.vez;
    // 1. A vez.
    if let Some(q) = quem {
        if q != j {
            return Ok(Recusa::Regra("nao_e_sua_vez"));
        }
    }
    let retrato = retratar(inicio, dados, feitos, reta).map_err(|FeitoIlegal(i)| ErroDaRecusa::Feito(i))?;
    let pos = &retrato.posicao_atual;
    // 2. De quem é a pedra.
    match de {
        Lugar::Fora => return Err(ErroDaRecusa::OrigemSemPedra),
        Lugar::Meio => {
            if pos.meio[j.indice()] == 0 {
                return Err(ErroDaRecusa::OrigemSemPedra);
            }
        }
        Lugar::Triangulo(t) => {
            if pos.pedras(j.outro(), t) > 0 {
                return Ok(Recusa::Regra("nao_e_sua_pedra"));
            }
            if pos.pedras(j, t) == 0 {
                return Err(ErroDaRecusa::OrigemSemPedra);
            }
        }
    }
    // 3. A jogada já completa.
    if retrato.completa && !feitos.is_empty() {
        return Ok(Recusa::Regra("dados_usados"));
    }
    // 4. A pedra do meio primeiro.
    if pos.meio[j.indice()] > 0 && de != Lugar::Meio {
        return Ok(Recusa::Regra("pedra_do_meio_primeiro"));
    }
    // 5. O gesto aceito.
    let destinos = retrato.destinos.get(&de).cloned().unwrap_or_default();
    let aceito = match para {
        Some(p) => destinos.iter().any(|d| d.para == p),
        None => !destinos.is_empty(),
    };
    if aceito {
        return Ok(Recusa::MovimentoAceito);
    }
    // Os dados com que se diagnostica: os que faltam ou, no começo da vez, os da
    // rolada (sem jogada nenhuma, os "que faltam" sairiam vazios).
    let mut dados_vivos: Vec<u8> = if feitos.is_empty() { dados.to_vec() } else { retrato.dados_restantes.clone() };
    dados_vivos.sort_unstable();
    dados_vivos.dedup();
    let dupla = dados[0] == dados[1];
    let quantos = if feitos.is_empty() { if dupla { 4 } else { 2 } } else { retrato.dados_restantes.len() };

    // O movimento existe com algum dado, olhando só a pedra (sem a regra da
    // jogada completa)?
    let anda_com = |d: u8| passos(pos, j, d, reta).into_iter().any(|m| m.origem == de && para.map_or(true, |p| m.destino == p));

    // 6. O motivo da própria pedra.
    let dist_de = distancia_do_lugar(j, de);
    let motivo_da_pedra: Option<&'static str> = match para {
        Some(Lugar::Fora) => {
            if !pode_tirar(pos, j, reta) {
                Some("ainda_nao_pode_tirar")
            } else if dados_vivos.iter().any(|&d| d == dist_de) {
                None
            } else if dados_vivos.iter().any(|&d| d > dist_de) {
                if dist_de != mais_longe(pos, j) {
                    Some("tirar_so_a_mais_longe")
                } else {
                    None
                }
            } else {
                Some("sem_destino_com_esses_dados")
            }
        }
        Some(alvo) => {
            let dist_para = distancia_do_lugar(j, alvo);
            if alvo == Lugar::Meio || dist_para >= dist_de {
                Some("sem_destino_com_esses_dados")
            } else {
                let passos_pedidos = dist_de - dist_para;
                let Lugar::Triangulo(t_para) = alvo else { unreachable!() };
                if dados_vivos.contains(&passos_pedidos) {
                    // Com um dado só: trancado, ou existe e cai na regra da jogada.
                    if trancado(pos, j, t_para) { Some("triangulo_trancado") } else { None }
                } else {
                    // A soma: as paradas do caminho, em cada ordem possível dos dados.
                    let caminhos: Vec<Vec<u8>> = if dupla {
                        let d = dados[0];
                        (2..=quantos as u8).filter(|n| n * d == passos_pedidos).map(|n| vec![d; usize::from(n)]).collect()
                    } else if dados_vivos.len() == 2 && dados_vivos[0] + dados_vivos[1] == passos_pedidos {
                        vec![vec![dados_vivos[0], dados_vivos[1]], vec![dados_vivos[1], dados_vivos[0]]]
                    } else {
                        Vec::new()
                    };
                    if caminhos.is_empty() {
                        Some("sem_destino_com_esses_dados")
                    } else {
                        // Algum caminho com todas as paradas abertas? Então o
                        // movimento existe e cai na regra da jogada; senão, trancado.
                        let aberto = caminhos.iter().any(|c| {
                            let mut dist = dist_de;
                            c.iter().all(|&d| {
                                dist -= d;
                                !trancado(pos, j, j.triangulo_a(dist))
                            })
                        });
                        if aberto { None } else { Some("triangulo_trancado") }
                    }
                }
            }
        }
        None => {
            if dados_vivos.iter().any(|&d| anda_com(d)) {
                None
            } else {
                // A pedra não anda com nenhum dado: o 1º motivo que vale.
                let mut ha_trancado = false;
                let mut nao_pode_tirar = false;
                let mut so_a_mais_longe = false;
                for &d in &dados_vivos {
                    if d < dist_de {
                        if trancado(pos, j, j.triangulo_a(dist_de - d)) {
                            ha_trancado = true;
                        }
                    } else if !pode_tirar(pos, j, reta) {
                        nao_pode_tirar = true;
                    } else if d > dist_de && dist_de != mais_longe(pos, j) {
                        so_a_mais_longe = true;
                    }
                }
                Some(if ha_trancado {
                    "triangulo_trancado"
                } else if nao_pode_tirar {
                    "ainda_nao_pode_tirar"
                } else if so_a_mais_longe {
                    "tirar_so_a_mais_longe"
                } else {
                    "sem_destino_com_esses_dados"
                })
            }
        }
    };
    if let Some(codigo) = motivo_da_pedra {
        return Ok(Recusa::Regra(codigo));
    }
    // 7. O movimento existe, mas não deixa completar a vez.
    let maximo = sequencias_legais(inicio, dados, reta).iter().map(|s| s.movimentos.len()).max().unwrap_or(0);
    if feitos.is_empty() && !dupla && maximo == 1 {
        return Ok(Recusa::Regra("precisa_usar_o_maior"));
    }
    Ok(Recusa::Regra("precisa_usar_os_dois"))
}
