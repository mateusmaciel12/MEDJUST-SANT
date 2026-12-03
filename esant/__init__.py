"""e-SANT — Sistema de Apoio às Notas Técnicas (família MEDJUST).

Fase 0: protótipo local, apenas com dados fictícios. Nada é enviado à IA
nem ao e-NatJus nesta fase.

Regras fixas (CLAUDE.md, seção 2) que o código respeita:
- nunca clica em "Realizar emissão" nem em "Peticionar";
- nunca guarda, lê, pede ou digita senha;
- a IA só recebe texto pseudonimizado e generalizado, de um único caso,
  e somente pela função ``envio_ia.preparar_envio_ia``.
"""

__version__ = "0.1.0-fase0"
