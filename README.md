# e-SANT — Fase 0 (protótipo local)

Sistema de Apoio às Notas Técnicas (família MEDJUST). Contexto completo e regras: [CLAUDE.md](CLAUDE.md).

**Nesta fase só há dados fictícios.** Nada é enviado à IA nem ao e-NatJus.

## Como usar

| Ação | Comando (PowerShell, nesta pasta) | Atalho |
|---|---|---|
| Abrir a demonstração (6 casos fictícios) | `python -m esant demo` | `iniciar-demo.bat` |
| Rodar os testes | `python -m esant testes` | `rodar-testes.bat` |
| Importar um caso | `python -m esant importar <pasta>` | — |
| Abrir a tela com os casos importados | `python -m esant servidor` | — |
| Apagar casos emitidos há mais de N dias | `python -m esant limpar --dias 30` | — |

A tela abre em `http://127.0.0.1:8765`. Requisito: Python 3.12 (instalado em 20/11/2026). Não há bibliotecas externas.

## O que a Fase 0 entrega (CLAUDE.md 7.1)

| Item | Onde | Situação |
|---|---|---|
| M2 Proteção de dados | `esant/protecao.py`, `generalizacao.py`, `envio_ia.py` | Pronto |
| Cofre cifrado (DPAPI do Windows, por caso) | `esant/cofre.py`, `caso.py` | Pronto |
| M3 Pré-preenchimento com fonte | `esant/analise.py`, `documentos.py` | Pronto (documentos semiestruturados) |
| M10 Detector de lacunas + pedido de complementação | `esant/lacunas.py` | Pronto |
| Checagem de conflito de interesse | `esant/conflito.py` | Pronto (lista vazia) |
| Semáforo e M6 tela de revisão | `esant/analise.py`, `web.py` | Pronto |
| Testes (a)–(e) | `tests/` | 44 testes, todos passando |

### Proteção de dados (M2): como funciona
1. **Minimização:** só documentos clínicos (relatório, receita, laudos, prontuário) vão para o pacote. A petição e a procuração ficam de fora, e linhas de identificação (CPF, endereço, mãe, telefone…) são removidas.
2. **Pseudonimização:** nomes, CPF, RG, cartão SUS, nº do processo (com ou sem máscara), telefones, e-mails, endereços, CRM, OAB, prontuário e serviços de saúde viram códigos (`[PACIENTE_01]`, `[PROCESSO_01]`…). Variações são reconhecidas: maiúsculas, sem acento, nomes abreviados ("J. A. C. Brandão"), números sem pontos.
3. **Generalização:** idade → faixa etária; datas → intervalos ("há cerca de 2 meses"); data de nascimento omitida; municípios (os 79 de MS e as capitais) viram código.
4. **Guarda de saída:** detectores independentes procuram qualquer resquício, **inclusive dados de outros casos**. Se achar algo, o envio é bloqueado e o bloqueio fica no log.
5. **Tabela de códigos e log de auditoria:** ficam cifrados no disco, um conjunto por caso. A reidentificação é feita por substituição local, nunca pela IA.

Para ver o que seria enviado, abra a revisão de uma nota e clique em **Ver pacote para IA**.

### Onde ficam os dados
- Casos reais: `%LOCALAPPDATA%\e-SANT\dados` (só a sua conta do Windows consegue abrir).
- Demonstração: `%LOCALAPPDATA%\e-SANT\demo` (recriada a cada `demo`).
- `clientes_medjust.json` (lista de clientes, hoje vazia) e `referencias_verificadas.json` (dados oficiais que você já conferiu, com fonte e data) ficam na pasta de dados e podem ser editados à mão.

## Limites conhecidos (honestos)
- **Extração de documentos reais:** a Fase 0 lê textos semiestruturados ("Paciente:", "CID-10:", "Posologia:"). PDFs e documentos digitalizados vão precisar de extração de texto e, na Fase 1, de leitura assistida por IA sobre o texto **já pseudonimizado**.
- **Nomes sem rótulo:** um nome que aparece solto no texto, sem rótulo ("filha", "Dr.", "Mãe:") e sem um prenome comum, pode escapar da pseudonimização. A guarda reduz esse risco, mas não o elimina. Por isso o pacote deve ser conferido na tela antes de qualquer envio real.
- **Campos regulatórios** (ANVISA, bula, PCDT, SUS, CONITEC, CMED, SIGTAP): ficam amarelos com o link da fonte oficial. O programa ainda não consulta essas fontes.
- **BitLocker:** desativado neste computador. O Windows 11 Home não tem o BitLocker completo; verifique se a "Criptografia do dispositivo" está disponível em Configurações → Privacidade e segurança. Os arquivos do e-SANT já são cifrados pela DPAPI, mas a criptografia do disco protege também o resto.

## Próximo portão
Fase 1 (Nosso Parecer M5, Auditor de Evidências M9, biblioteca M8) depende das **2 ou 3 notas técnicas excelentes** para a calibração e da escolha do provedor de IA (CLAUDE.md, seção 8).
