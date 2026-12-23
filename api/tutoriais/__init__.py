"""O uso do tutorial: quem aceitou o convite, e até que passo foi (spec 015).

Uma tabela no schema `log` (migração `0044_uso_tutorial`) e uma rota,
`POST /v1/tutoriais/usos`, que só o app 1.8.0 em diante chama. O contrato está em
`specs/015-tutoriais-e-historico/contracts/uso-do-tutorial.md`, no frontend.

⚠️ **A linha é do APARELHO que a criou, e nunca de outra pessoa.** O convidado
também vê o tutorial, e o que ele viu continua sem pessoa mesmo que uma conta
entre no aparelho antes de a linha subir. As três regras que garantem isso moram
em lugares diferentes, e as três são precisas:

* `dependencias.py`: um token que não vale é `401`, e não convidado;
* `repositorio.py`: só o INSERT escreve a pessoa, e só o aparelho dono atualiza;
* `api/conta/repositorio.py`: a exclusão de conta esvazia a pessoa.
"""
