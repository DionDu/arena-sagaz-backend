"""A fonte única dos idiomas do app no backend (spec 013, R-03).

Espelha ``lib/core/i18n/idiomas_do_app.dart`` do app (os dois repositórios são
independentes, e o cadeado de cada lado confere a própria lista). Quem precisa
dos idiomas importa daqui: o cabeçalho ``Accept-Language``, o perfil, o aceite
legal, os tópicos de notificação e a página de baixar.

⚠️ A variante britânica do app (``en_GB``) **não** está aqui: o app manda ``en``.

⚠️ A queda em ``pt`` para um idioma desconhecido (cabeçalho e página de baixar)
é o comportamento de antes da 1.6.1 e continua igual.
"""
from __future__ import annotations

from typing import Literal, get_args

# `Literal` escreve os valores aceitos UMA vez: é com ele que o Pydantic responde
# 422 com a lista dos aceitos.
IdiomaSuportado = Literal["pt", "en", "es", "de", "fr"]

# `get_args` devolve os valores de dentro do `Literal`, como tupla: é o que o
# resto do código usa para percorrer ou testar "está na lista?".
IDIOMAS_DO_APP: tuple[str, ...] = get_args(IdiomaSuportado)
