# e-SANT — Sistema de Apoio às Notas Técnicas (produto MEDJUST)

> Programa de apoio às Notas Técnicas do NatJus/TJMS. Nome oficial do produto: **e-SANT** (decidido pelo usuário em 20/11/2026). Faz parte da família de subprodutos MEDJUST, ao lado do **e-SAEJ**. Nomes antigos usados no planejamento: "Ferramenta MEDJUST®" e "Parecer MEDJUST" — tratar como sinônimos do e-SANT.
> Não usar "NatJus" no nome do produto (é nome institucional do CNJ e dos tribunais e sugeriria ferramenta oficial).

> Arquivo de contexto para o Claude Code. Reúne TUDO o que foi decidido na conversa de planejamento (claude.ai, projeto "NATJUS", 20/11/2026). Leia inteiro antes de qualquer ação.
> Idioma: responda sempre em português do Brasil.
> Desenho visual (documento de referência): https://claude.ai/artifact/HMn99K8U844s5f7YoFB6Xk

---

## 1. Quem é o usuário e qual é o problema

- **Usuário:** Dr. Mateus Maciel e Sousa, médico radiologista (CRM-MS 8993), Campo Grande/MS.
- **Função relevante:** membro da **câmara técnica do NatJus do TJMS** (Núcleo de Apoio Técnico ao Judiciário). É nomeado para elaborar **Notas Técnicas** sobre medicamentos, procedimentos e produtos em ações judiciais de saúde.
- **Onde o trabalho acontece:** no sistema **e-NatJus** (CNJ). Depois de emitida, a nota é juntada ao processo no **eproc** (ou no **e-SAJ**, no caso do NatJus Saúde Suplementar).
- **Objetivo do programa:** deixar cada Nota Técnica **pré-pronta** (dados conferidos e parecer fundamentado em evidência), para o médico revisar, emitir e peticionar com menos trabalho manual e **mais qualidade técnica**.
- **Motivação de qualidade (palavras do usuário, resumidas):** muitas notas do NatJus têm má fama e qualidade técnica ruim. É preciso melhorar isso. A nota deve se ater **somente à parte médica**: fala-se só o que se sabe; o que não se sabe não se fala. Linguagem pericial.
- **Natureza:** ferramenta de **uso pessoal**. Nome do produto: **e-SANT** (Sistema de Apoio às Notas Técnicas), da família MEDJUST. Os nomes e-SANT e MEDJUST **não aparecem em nenhuma nota técnica**.
- **Sem pressa:** o usuário prefere fazer bem feito.

### 1.1 Atenção: conflito de interesse (não esquecer)
- A MEDJUST é a empresa de consultoria médico-legal do usuário e faz **gestão de litígios de saúde para municípios de MS**, que costumam ser **réus** nas ações em que o NatJus opina.
- **Situação em 20/11/2026: a MEDJUST não tem nenhum cliente** (informado pelo usuário). Hoje não há conflito a apontar; a checagem existe para o caso de a MEDJUST passar a ter clientes.
- Por isso: (a) **nada com o nome MEDJUST entra na nota técnica**; (b) o comparativo do e-SANT é só ferramenta interna; (c) o usuário deve avaliar o impedimento ou a suspeição em processos de municípios que sejam clientes da MEDJUST. As regras de impedimento e suspeição do CPC também valem para os auxiliares da justiça.

---

## 2. Regras fixas (não negociáveis, valem em todas as fases)

1. **O programa NUNCA clica em "Realizar emissão"** (e-NatJus) **nem em "Peticionar"** (eproc/e-SAJ). Os dois são irreversíveis e ficam **exclusivamente com o médico**.
2. **O programa NUNCA guarda, lê, pede nem digita senha.** O login no e-NatJus (e em qualquer site) é feito pelo médico, no navegador dele. Não criar cofre de senhas, arquivo `.env` com senha nem login automático. Ver a seção 9 sobre a única exceção futura.
3. **A IA NUNCA recebe dado que identifique o paciente, direta ou indiretamente** ou o processo: nome, CPF, RG, cartão SUS, endereço, telefone, e-mail, nº do processo, nomes de familiares, médicos assistentes ou advogados. Município e datas exatas só quando forem clinicamente necessários e, se possível, generalizados.
4. **Cada nota técnica é um caso isolado:** pasta, código e tabela de códigos próprios. **Nunca** dois pacientes na mesma chamada à IA nem no mesmo contexto.
5. **Nenhum campo é preenchido sem fonte registrada.** Sem fonte segura, o campo fica **"não informado"** ou **"a conferir"**. Nunca inventar.
6. **O comparativo do e-SANT (M4) é interno** e **nunca** entra no texto da nota técnica.
7. **O OpenEvidence não é acessado por automação** com a conta pessoal (os termos de uso proíbem). Uso manual pelo médico ou, no futuro, pela **API oficial** paga.
8. **A reidentificação** (trocar os códigos pelos dados reais) é feita por **código determinístico local**, nunca pela IA.
9. **O parecer não usa como fundamento** as conclusões de outras notas do NatJus. O médico pediu expressamente para não considerar os pareceres que outras câmaras técnicas usaram na formação do "Nosso Parecer".
10. **Somente a parte médica:** o programa não opina sobre o mérito jurídico nem sobre o custo-benefício para o ente público. Os dados de custo exigidos pelo formulário ficam separados de qualquer análise de vantagem econômica para o município.
11. **Nenhuma afirmação sem comprovação:** cada afirmação factual do parecer precisa estar ligada a uma fonte conferida (estudo, trecho, n, limitações). Sem comprovação, o Auditor de Evidências (M9) bloqueia a frase. Nada de referência inventada, extrapolação ou conclusão baseada só em resposta de IA.
12. **Checagem de conflito antes de cada caso:** o programa compara o requerido (ente público ou empresa) com a lista de clientes da MEDJUST e alerta **antes** de o médico começar a nota. Tirar o nome da empresa da nota não resolve um eventual impedimento ou suspeição (CPC, art. 148, que estende as hipóteses aos auxiliares da justiça).
13. **Faltou dado, não se inventa:** quando faltar informação médica essencial, o programa aponta a lacuna e sugere um pedido de complementação ou a devolução à serventia (M10).

---

## 3. Fluxo diário (Versão 1 = opção A, aprovada pelo usuário)

1. **O médico faz login** no e-NatJus, no navegador dele (ver a seção 10), e avisa o programa ("pode começar").
2. **O programa captura** as notas atribuídas a ele com status "aguardando análise" e baixa os anexos (petição inicial/cópia do processo, prontuário, receita/"Pedido Referência Médica", relatório médico).
3. **O programa protege os dados** (M2), **pré-preenche** os campos com fonte (M3), roda o **comparativo interno** (M4) e redige o **Nosso Parecer** (M5).
4. **O médico revisa e corrige** tudo numa tela única (M6).
5. **O programa leva os dados ao formulário do e-NatJus** e **para na tela de emissão**.
6. **O médico confere na tela oficial e clica em "Realizar emissão".**
7. **O programa detecta** que a nota ficou "emitida", **baixa o PDF** (Ações → "PDF Nota técnica") e mostra o **checklist do eproc/e-SAJ** (M7).
8. **O médico peticiona** no eproc ou no e-SAJ.

### 3.1 Opção A × opção B (decisão do usuário)
- **Opção A (adotada agora):** a emissão acontece na **tela oficial do e-NatJus**, pelo clique do médico.
- **Opção B (em aberto, decisão do usuário pendente):** um botão "Finalizar" dentro do programa, com confirmação explícita ("Emitir NT nº X do paciente Y? Não poderá ser editada"), que clicaria em "Realizar emissão". Só seria considerada depois de um histórico limpo de **20 a 30 notas** sem correção de campos. **Recomendação (Claude e a segunda IA consultada pelo usuário): não automatizar nunca esse clique**, porque o ganho é um clique e o risco é irreversível. **Não implementar a opção B** sem decisão explícita do usuário.
- "Peticionar" no eproc/e-SAJ continua **sempre** com o médico, em qualquer opção.

---

## 4. Módulos

| Módulo | O que faz | Onde roda |
|---|---|---|
| M1 Captura | Lê as notas "aguardando análise" no e-NatJus já logado e baixa os anexos | Computador do médico (navegador) |
| M2 Proteção de dados | Isola, pseudonimiza e generaliza, minimiza, confere, registra e apaga | Computador do médico |
| M3 Pré-preenchimento | Preenche os campos com fonte segura | Computador + consultas públicas |
| M4 Comparativo (interno) | Notas semelhantes na pesquisa pública do e-NatJus; % favorável em MS e SP | Computador + pesquisa pública |
| M5 Nosso Parecer | Evidências, benefício esperado e conclusão com fontes primárias | IA (só texto pseudonimizado e generalizado) |
| M6 Revisão | Tela única de conferência e correção | Computador do médico |
| M7 Pós-emissão | Detecta a emissão, baixa o PDF, checklist do eproc/e-SAJ | Computador (navegador) |
| M8 Biblioteca de evidências e aprendizado | Estudos já conferidos (comparadores, desfechos, limitações, data), alerta de referência desatualizada e correções do médico | Computador do médico |
| M9 Auditor de Evidências | Segunda revisão, independente da redação: confere cada afirmação contra a fonte e procura falhas | IA (só texto pseudonimizado e generalizado) + PubMed |
| M10 Detector de lacunas | Aponta as informações médicas ausentes e rascunha o pedido de complementação | Computador + IA (texto protegido) |

Também roda antes de cada caso a **checagem de conflito de interesse** (regra 12) e, durante todo o fluxo, o **semáforo de segurança** (seção 4.9).

**Prioridade do usuário (20/11/2026):** o Auditor de Evidências (M9) e o Detector de lacunas (M10) valem mais que o comparativo estatístico (M4). O diferencial do programa não é escrever mais rápido: é mostrar por que a nota é cientificamente defensável, quais são as incertezas e o que ainda precisa ser conferido pelo médico.

### 4.1 M2 — Proteção de dados (detalhe)
Base normativa: **Resolução CNJ nº 615/2025**, art. 19, §3º, IV: é vedado usar LLMs externos com dados sigilosos ou em segredo de justiça, **salvo se anonimizados na origem ou protegidos por mecanismos técnicos e procedimentais**. A LGPD trata dados de saúde como sensíveis.

Camadas:
1. **Isolamento por caso:** uma pasta por nota técnica, com ID único, tabela de códigos própria e nenhuma referência cruzada.
2. **Pseudonimização local (termo correto):** trocar nomes por códigos reversíveis é **pseudonimização** pela LGPD (art. 13, §4º), não anonimização. Dado pseudonimizado continua sendo dado pessoal e exige proteção, inclusive contra a **identificação indireta**. Por isso, além dos códigos, **generalizar os quase-identificadores** antes de enviar à IA: idade → faixa etária; sem município; sem datas exatas (usar intervalos: "há cerca de 2 anos"); sem nome de hospital ou serviço; atenção a doença rara combinada com local e idade. A tabela de códigos **nunca** sai do notebook. Substituir os identificadores por códigos estáveis dentro do caso (`PACIENTE_01`, `PROCESSO_A`, `MUNICIPIO_X`, `MEDICO_ASSISTENTE_01`, `ADVOGADO_01`). A tabela código → dado real fica **só** no disco local (criptografado).
3. **Minimização:** enviar à IA apenas o conteúdo clínico: diagnóstico, CID, exames e resultados, tratamentos prévios (inclusive alternativas do SUS já usadas), tecnologia pedida, dose, via e duração, idade (não a data de nascimento) e sexo. Petição, procuração, documentos pessoais e endereço não vão.
4. **Reidentificação determinística:** código → dado real por substituição local.
5. **Conferência automática antes de preencher:** comparar nome, data de nascimento e nº do processo do formulário com os documentos **daquele** caso. Divergência **bloqueia** e avisa.
6. **Identificação visível:** "Paciente X — Processo nº Y — NT nº Z" fixo no topo da tela de revisão.
7. **Log de auditoria:** o que foi enviado à IA (já pseudonimizado e generalizado), quando, para qual caso e com qual finalidade.
8. **Retenção:** apagar automaticamente os arquivos identificados depois da emissão (prazo a definir; sugestão: 30 dias). O que vai para a biblioteca (M8) é só a versão sem identificação.
9. **Segurança do computador:** BitLocker ativado, pasta do programa acessível só pelo usuário.
10. **Provedor de IA:** plano comercial ou API com cláusula de **não uso dos dados para treino** e retenção mínima, e sem histórico de prompts guardado, se possível (Res. 615, art. 19, §3º, III, e art. 20, IX). Confirmar os termos antes de escolher.

Receios do usuário e a solução já combinada:
- **"A proteção pode misturar dados de pacientes":** resolvido pelo isolamento por caso, pela reidentificação por código (não pela IA), pela conferência automática e pela identificação visível. A IA nunca vê dois pacientes juntos.
- **"Sem histórico não há automelhoria":** a melhoria vem do histórico **local** sem identificação (M8), não do histórico do provedor de IA. Ver 4.5.

### 4.2 M3 — Fonte de cada campo

| Campo | Fonte | Regra |
|---|---|---|
| Nome, nascimento, sexo, cidade | Documentos do processo / solicitação | Só se constar de forma consistente; divergência = "a conferir" |
| Advogado/OAB, MP ou Defensoria | Petição inicial / solicitação | Como consta |
| Nº do processo, vara/comarca | Solicitação do e-NatJus | Vara primeiro, comarca depois |
| CID e diagnóstico | Relatório médico / receita | CID como consta; detalhamento só se escrito |
| Meio(s) confirmatório(s) | Laudos e relatórios anexados | Exames citados, com o resultado |
| Registro ANVISA e situação | Consulta de produtos registrados da ANVISA | Válido / caduco / cancelado, com data |
| Nome comercial / princípio ativo | ANVISA | Autocompleta no e-NatJus quando registrado |
| Via, posologia, uso contínuo, duração | Receita / pedido no processo | **Conforme o solicitado no processo** |
| Indicação em bula | Bulário eletrônico da ANVISA | Sim / não (off-label) |
| PCDT | Ministério da Saúde | Existe PCDT para a situação clínica do demandante? |
| Inserido no SUS | RENAME, CEAF, REMUME, SIGTAP, CIB | Em qual lista consta |
| Oncológico | Classificação do medicamento | Sim / não |
| Genérico / similar | ANVISA / CMED | Sim / não + quais |
| Custo do medicamento | Tabela CMED | Laboratório, apresentação, PF, PMVG, PMC, tratamento mensal; **com fonte e data** |
| Custo do procedimento | SIGTAP | Com fonte |
| Custo do produto | RENEM (sugestão do curso) | Com fonte |
| Recomendação CONITEC | Relatórios da CONITEC (gov.br/conitec) | Recomenda / não recomenda / não avaliada, com nº do relatório |
| Urgência | Relatório médico × Resolução CFM 1451/95 | **Sugestão** fundamentada; a decisão é do médico |

### 4.3 M4 — Comparativo e-SANT (uso interno)
- Fonte: **pesquisa pública** do e-NatJus (notas técnicas dos NatJus estaduais).
- Critério: mesma tecnologia + mesma indicação (CID), **últimos 5 anos**, **todas** as notas compatíveis. Não fixar 100 ou 200: muitas vezes não existem tantas para a mesma tecnologia e indicação.
- Saída: `MS: n notas, x% favoráveis · SP: n notas, y% favoráveis`, sempre com o **n**, mais a lista das notas para consulta.
- **Alerta** quando o n de um estado for **menor que 10**: "amostra insuficiente para percentual".
- Finalidade: só checar consistência. Se o parecer diverge da maioria, vale reler os fundamentos.
- **Nunca** entra na nota técnica. Dizer ao juiz "70% dos outros NatJus disseram X" é argumento de maioria, não de evidência.
- Pendência: verificar quantas notas do TJSP aparecem na pesquisa pública (o TJSP pode ter sistema próprio; pelo manual, tribunais com sistema próprio devem alimentar o e-NatJus).

### 4.4 M5 — Nosso Parecer
- **Pergunta clínica (PICO):** em [P: paciente com condição X, gravidade, tratamentos prévios], [I: tecnologia pedida, dose] comparada a [C: alternativa disponível no SUS], melhora [O: desfecho que importa ao paciente — sobrevida, internação, função, qualidade de vida]?
- **Ordem das fontes:**
  1. CONITEC (relatório de recomendação) e PCDT do Ministério da Saúde
  2. ANVISA (registro e bula)
  3. Revisões sistemáticas (Cochrane) e ensaios clínicos em revistas de alto impacto (NEJM, Lancet, JAMA, BMJ)
  4. Diretrizes de sociedades brasileiras, europeias (ESMO, ESC etc.) e americanas (ASCO, ACC etc.); NICE
  5. OpenEvidence: só ponto de partida, consultado **manualmente** pelo médico; cita-se sempre o **artigo original**, nunca o OpenEvidence
- **Não usar como fundamento:** notas de outros NatJus, artigos sem revisão por pares, material de fabricante, Wikipedia.
- **Estrutura dos campos:**
  - *Evidências sobre eficácia e segurança:* melhor evidência disponível, desenho do estudo, n, desfecho, magnitude do efeito, eventos adversos relevantes, **certeza (GRADE: alta / moderada / baixa / muito baixa)**, comparação com as opções do SUS/saúde suplementar.
  - *Benefício/efeito/resultado esperado:* o que se espera para **este** paciente, em desfechos de saúde, sem extrapolar.
  - *Argumentos a favor e contra (etapa obrigatória ANTES da conclusão):* organizar lado a lado os principais argumentos científicos a favor e contra a tecnologia pedida, para a busca não se limitar a estudos que confirmem a impressão inicial (viés de confirmação). O médico vê os dois lados na revisão.
  - *Conclusão:* Favorável / Não Favorável, com os fundamentos em ordem: (1) registro e indicação; (2) alternativa no SUS e se foi esgotada; (3) evidência e certeza; (4) urgência pela definição do CFM.
- **Histórico temporal:** cada parecer registra a versão e a data de cada fonte usada (PCDT, relatório da CONITEC, bula, RENAME/CEAF/REMUME, CMED, estudos). Uma nota antiga nunca é reaproveitada sem verificar se essas recomendações mudaram.
- **Fórmulas de linguagem pericial:**
  - "Os documentos acostados não permitem afirmar…"
  - "A evidência disponível é de baixa certeza e não demonstra benefício em [desfecho]…"
  - "Não consta nos autos registro de uso prévio de [alternativa do SUS]…"
  - "Esta análise restringe-se aos aspectos técnico-científicos."
- **Proibições:** afirmar o que não está nos autos ou na evidência; opinar sobre mérito jurídico ou custo-benefício para o ente público; adjetivos sem dado; referência que não foi aberta e conferida.
- **Calibração:** o usuário vai enviar **2 ou 3 notas técnicas excelentes**. Ele decidiu **não** enviar notas ruins; os "sinais de nota ruim" abaixo cumprem esse papel.

#### Checklist de qualidade (o programa avalia cada rascunho por ele antes de mostrar)
Uma nota é **excelente** quando:
1. **Fatos e parte regulatória certos:** dados do paciente, CID e meio confirmatório batem com os autos; ANVISA, bula/off-label, PCDT, RENAME/CEAF e CONITEC (com nº do relatório e data); alternativas do SUS identificadas, dizendo se o paciente já as usou ou esgotou; custo com fonte e data.
2. **Evidência de verdade:** melhor nível disponível (revisão sistemática ou ensaio clínico); números de desfecho, magnitude e eventos adversos; nível de certeza; benefício realista para este paciente; referências primárias, verificáveis e atuais.
3. **Conclusão que se sustenta:** responde diretamente à pergunta do juiz, decorre dos fundamentos e não se contradiz; urgência analisada pela definição do CFM com base nos autos; linguagem impessoal que declara as limitações; sem opinião jurídica ou de custo.

**Sinais de nota ruim (bloquear ou alertar):** texto copiado de outra nota; CID errado; nenhum número; referência de fabricante ou Wikipedia; CONITEC ou alternativa do SUS ignoradas; conclusão que não decorre dos fundamentos; opinião jurídica.

### 4.5 M8 — Biblioteca de evidências e aprendizado
- **Biblioteca de evidências, não de veredictos:** o programa não aprende que "tal tecnologia costuma receber parecer favorável". Ele guarda, por tecnologia e indicação, os **estudos já conferidos**: desenho, população, comparador, desfechos, magnitude, limitações, nível de certeza e data da conferência.
- **Alerta de desatualização:** avisa quando uma referência pode estar desatualizada (nova versão do PCDT, novo relatório da CONITEC, estudo mais recente, bula alterada, referência com mais de X anos — prazo a definir).
- Guarda também, **sem identificação**, o que o médico aprovou e emitiu (tecnologia, CID, conclusão, argumentos, referências), como apoio. Nunca como fundamento automático.
- **Aprendizado com as correções:** registra a diferença entre o rascunho e o que o médico emitiu e transforma padrões recorrentes em regras e modelos (ex.: "nos pedidos de fraldas, ele sempre acrescenta a referência X").
- Notas emitidas também passam a constar da pesquisa pública do e-NatJus.

### 4.7 M9 — Auditor de Evidências
Funciona como um segundo médico revisor, **separado** da etapa que redigiu a nota: outra chamada, outro contexto e instruções para procurar erros, não para concordar.
- **Para cada afirmação factual** (ex.: "estudos demonstraram redução de 28% nas hospitalizações"), confere:
  1. se o artigo **existe** (PubMed/DOI; a API E-utilities do PubMed é pública);
  2. se o trecho citado **realmente diz** aquilo;
  3. se a **população** estudada é comparável à do paciente (idade, gravidade, linha de tratamento);
  4. se o efeito é **relativo ou absoluto** (e mostrar os dois quando possível);
  5. se o resultado vale para a **indicação pedida** (não extrapolar de outra doença ou estágio);
  6. o **comparador** do estudo × a alternativa disponível no SUS;
  7. as **limitações** e o nível de certeza.
- **Procura falhas:** alternativas terapêuticas esquecidas (sobretudo do SUS), contraindicações não discutidas, conclusões que não decorrem das evidências, estudos contrários omitidos.
- **Na tela de revisão:** o médico clica na afirmação e vê o estudo original, o trecho que a sustenta, o n, o tipo de efeito e as limitações.
- **Sem comprovação → bloqueio ou alerta** (regra 11). A afirmação não segue para a nota sem a decisão do médico.
- O médico recebe o parecer **junto com o relatório da auditoria** antes de aprovar.
- **Limite honesto:** uma IA auditando outra não tem a independência de um segundo médico. O M9 reduz erros, mas **não substitui** a revisão do médico.

### 4.8 M10 — Detector de lacunas
- Identifica informações médicas ausentes ou incompletas, por exemplo: exame confirmatório do diagnóstico; tratamentos prévios (sobretudo as alternativas do SUS) não documentados; dose, via ou duração incompletas; contraindicações não esclarecidas; ausência de critérios de gravidade ou de estadiamento; relatório médico sem data ou sem CRM.
- Para cada lacuna: o que falta, por que importa para a conclusão e de onde deveria vir.
- Quando necessário, **rascunha o pedido de complementação** ou sugere a **devolução à serventia** (motivo "Solicitação com documentos faltantes ou corrompidos" ou "Outros"). Nunca preenche a lacuna com suposição.

### 4.9 Semáforo de segurança da nota
- **Verde — Conferido:** campo com fonte confirmada.
- **Amarelo — Revisar:** fonte incompleta, divergência menor ou lacuna não crítica. Exige olhar do médico.
- **Vermelho — Bloqueio crítico:** divergência de **paciente, processo, medicamento/tecnologia, dose** ou **referência científica essencial** sem comprovação; conflito de interesse detectado. Enquanto houver vermelho, o botão **"Levar ao e-NatJus" fica desabilitado**.
- **Cinza:** não informado nos autos (pode ser lacuna; ver M10).
- O sistema explica **exatamente** o que precisa ser corrigido em cada item.
- No painel da nota: contagem de pendências (ex.: "2 pendências") e o aviso fixo **"Emissão sempre realizada pelo médico"**.

### 4.6 M6 — Telas
Interface: aplicação local acessada pelo navegador (ex.: http://localhost), com banco de dados local criptografado.

1. **Painel do dia:** contadores (aguardando / pré-prontas / revisadas) e lista das notas no nome do médico, com prazo, tecnologia, urgência e situação (nova, pré-pronta, revisada, emitida, juntada).
2. **Revisão da nota:** "Paciente X — Processo nº Y — NT nº Z" fixo no topo. Resumo do semáforo (ex.: "Diagnóstico identificado e conferido · Registro ANVISA e PCDT conferidos · Tratamentos anteriores sem comprovação completa · Uma referência científica precisa ser verificada"). Formulário **na mesma ordem do e-NatJus**. Cada campo mostra a fonte (link ou trecho) e a cor do semáforo (4.9). Nosso Parecer editável, com cada afirmação clicável (M9), o quadro de argumentos a favor e contra e as lacunas (M10). Botão principal: **"Levar ao e-NatJus"**, que preenche no sistema e para na tela de emissão; desabilitado enquanto houver vermelho.
3. **Comparativo (M4):** painel lateral só para o médico.
4. **Pós-emissão:** PDF baixado com nome padronizado + checklist do eproc/e-SAJ.

---

## 5. O sistema e-NatJus (manuais + curso EJUD/TJMS)

### 5.1 Acesso
- Endereço atual: **https://www.pje.jus.br/e-natjus/** (os manuais antigos citam www.cnj.jus.br/e-natjus).
- Login: opção **PDPJ (Marketplace)**, depois usuário e senha.
- Suporte TJMS (Coordenadoria de Gerência de Sistemas Externos): (67) 3314-1465 / 3314-1327.
- Acesso restrito por perfil (Serventia, NatJus estadual, NATS Tutoria, NatJus Nacional, Administrador), liberado pelas Corregedorias via sistema de controle de acesso do CNJ. **Credencial pessoal.**
- **Área pública:** pesquisa de notas técnicas; pesquisa de revisões sistemáticas / pareceres técnico-científicos (NATS); FAQ (https://www.pje.jus.br/e-natjus/faq.php).
- **Página inicial:** filtro genérico (nº da nota, tecnologia, nome do paciente, nº do processo, intervalo de datas) e filtro por status: **aguardando análise** (editável) / **emitida** (não editável).
- Normas: **Resolução CNJ 479/2022** (funcionamento do e-NatJus); **Provimento CNJ 165/2024**.

### 5.2 Como as solicitações chegam
- Pelo sistema: a serventia (escrivania ou juiz) preenche a solicitação. O e-mail da escrivania, servidor ou juiz é obrigatório e recebe as atualizações (devolução, complementação, resposta).
- Manualmente (e-mail, correio): o próprio NatJus preenche o formulário de solicitação com base nos documentos.
- O campo **"Urgente"** é obrigatório. Urgência = "ocorrência imprevista de agravo à saúde, com ou sem risco potencial de vida, cujo portador necessita de assistência médica imediata" (Resolução CFM 1451/95).
- Ações do NatJus em cada solicitação: ver dados; dados complementares; Nota Técnica; **Tutoria NATS** (chat com um NATS da Rebrats); encaminhar ao NatJus Nacional (só se urgente); **Devolver para a Serventia**.
- Motivos de devolução (lista obrigatória): não identificada a urgência médica; não se trata de ação em desfavor do SUS; nota já emitida por NatJus estadual; solicitação duplicada; documentos faltantes ou corrompidos; outros (especificar). Campo "Observações" livre.
- Nota devolvida aparece **em vermelho** na lista; cada devolução gera histórico.

### 5.3 Como redigir e salvar
- **Notas** → **Nova Nota Técnica** (canto superior direito), ou Ações → Nota Técnica numa solicitação.
- **Salvar:** fica pendente ("aguardando análise").
- **Salvar e Finalizar Tecnologia:** finaliza aquela tecnologia; pelo curso, ainda é possível retificar depois.
- **Várias tecnologias** na mesma nota: depois de finalizar a primeira, em "Diagnóstico Principal" → **Adicionar Tecnologia**. Cada tecnologia vira uma aba: **NT XX-A, NT XX-B, NT XX-C…** Continua sendo **uma única nota técnica**.
- No topo da nota há duas tabelas: as tecnologias já adicionadas e o histórico de encaminhamentos/devoluções.

### 5.4 Como emitir e exportar
- **"Realizar emissão"** só fica habilitado quando **todas** as tecnologias estão finalizadas.
- **Depois de emitida, a nota não pode mais ser editada.** → **SÓ O MÉDICO CLICA.**
- Exportar: botão e-NatJus → lista (mais recentes primeiro) → **Ações** → **"PDF Nota técnica"**.

### 5.5 Juntada ao processo
**eproc:**
1. Consulta do processo → **MOVIMENTAR/PETICIONAR** (em AÇÕES).
2. Em **EVENTO A SER LANÇADO**, digitar e selecionar **PARECER**.
3. Manter selecionado o prazo a ser fechado (intimação eletrônica).
4. **ESCOLHER ARQUIVO** → PDF da nota → **TIPO = NOTA TÉCNICA** → **CONFIRMAR SELEÇÃO DE DOCUMENTOS**.
5. O documento **não é assinado** no eproc; fica registrado o nome do usuário que gerou o evento.
6. Em "documentos selecionados" ainda dá para excluir. **Revisar com calma.**
7. **PETICIONAR** → gera o evento. **Depois disso não é possível excluir nem editar.** Retificação só pedindo à unidade judicial (cartório/assessoria) o cancelamento da movimentação. → **SÓ O MÉDICO CLICA.**

**e-SAJ (NatJus Saúde Suplementar):** seguir o "Tutorial do Médico – NATJus Suplementar" no Confluence do TJMS: https://sti.tjms.jus.br/confluence/spaces/GPS/pages/125600016/Remessa+de+Processos+ao+NATJus+-+Núcleo+de+Apoio+Técnico

### 5.6 Campos do formulário (asterisco = obrigatório)

**Comuns a todas as tecnologias**
- *Paciente:* Nome* (completo, sem abreviações); Data de nascimento* (dd/mm/aaaa); Idade* (automática); Sexo* (biológico); Cidade* (digitar ≥3 letras e escolher).
- *Advogado do autor:* Nome do advogado (completo); Número OAB; "Autor está representado por" (Ministério Público / Defensoria Pública). Se representado por MP/DP, deixar nome/OAB em branco.
- *Processo:* Número do processo*; Esfera/Órgão* = **Justiça Estadual**; Vara/Serventia* = **vara e depois comarca** (ex.: "1ª Vara do Juizado Especial da Saúde de Campo Grande"; "Vara da Infância, da Adolescência e da Violência Doméstica e Familiar de Três Lagoas").
- *Diagnóstico principal:* CID* (≥3 caracteres e escolher; CID-10); Diagnóstico (detalhamento dentro do CID, quando pertinente); Meio(s) confirmatório(s) do diagnóstico já realizado(s)* (exames/avaliações e resultados, conforme os relatórios anexados).
- *Tipo da tecnologia*:* Medicamento / Procedimento / Produto (os campos seguintes mudam).

**Medicamento**
- Registro na ANVISA?* Sim/Não; se Sim: Válido ou Caduco/Cancelado.
- Nome comercial (≥3 caracteres; autocompleta se registrado; senão, texto livre).
- Princípio ativo* (autopreenchido pelo nome comercial; senão, texto livre).
- Via de administração* — conforme o solicitado no processo.
- Posologia* — conforme o solicitado no processo.
- Uso contínuo — conforme o solicitado.
- Duração do tratamento — conforme o solicitado ("Indeterminado" se contínuo).
- Indicação em conformidade com a aprovada no registro?* — verificar a bula.
- Previsto em PCDT do Ministério da Saúde para a situação clínica do demandante?*
- O medicamento está inserido no SUS?* Sim/Não; se Sim: RENAME / REMUME / SIGTAP / CIB / Nenhuma dessas.
- Oncológico?*
- *Outras tecnologias disponíveis:* Tecnologia (automático); Descrever as opções disponíveis no SUS e/ou Saúde Suplementar*; Existe genérico?*; Existe similar?*; Descrever as opções de genérico ou similar* (aparece se algum for "Sim").
- *Custo da tecnologia:* Laboratório; Marca comercial; Apresentação; Preço de Fábrica; Preço Máximo de Venda ao Governo (PMVG); Preço Máximo ao Consumidor (PMC).
- *Custo — tratamento mensal:* Dose diária recomendada; PMVG; PMC; Fonte do custo da tecnologia (CMED + data de atualização).

**Procedimento**
- Descrição* (≥3 caracteres; autocompleta pelo SIGTAP; senão, texto livre).
- Inserido no SUS?* + lista.
- Opções disponíveis no SUS e/ou Saúde Suplementar*.
- Custo da tecnologia; Fonte do custo; tratamento mensal, se aplicável.

**Produto** (ex.: BiPAP, fraldas, insumos)
- Registro na ANVISA?* + situação.
- Descrição* (nome completo do produto, componentes e tempo de uso).
- Inserido no SUS?* + lista.
- Opções disponíveis no SUS e/ou Saúde Suplementar*.
- Custo da tecnologia e fonte (sugestão: **RENEM**).

**Bloco final (todas as tecnologias)**
- Evidências sobre a eficácia e segurança da tecnologia* — melhor evidência sobre benefícios e riscos, comparada às opções do SUS/saúde suplementar.
- Benefício/efeito/resultado esperado da tecnologia* — resumido, em desfechos de saúde, com base nas evidências acima.
- Recomendações da CONITEC para a situação clínica do demandante* — recomenda / não recomenda / não avaliada.
- Conclusão justificada* — **Favorável / Não Favorável**.
- Conclusão* — argumentos.
- Há evidências científicas?* — Sim / Não / Não se aplica.
- Justifica-se a alegação de urgência, conforme a definição de urgência e emergência do CFM?* — Sim/Não; se Sim, escolher: **risco potencial de vida** ou **risco de lesão de órgão ou comprometimento de função**.
- Referências bibliográficas*.
- NatJus responsável* (MS); Instituição responsável* (Tribunal de Justiça de Mato Grosso do Sul).
- Nota técnica elaborada com apoio de tutoria?* — Sim/Não.
- Outras informações* — obrigatório; se não houver nada: **"Nada a acrescentar"**.
- Anexos — opcional; até 4.
- Os campos de texto aceitam formatação (justificar etc.).

---

## 6. Inteligência artificial e normas (verificado em 20/11/2026)

**Resolução CNJ nº 615, de 11/03/2025** (substituiu a Res. 332/2020):
- Art. 19, caput: LLMs e IA generativa podem ser usados por magistrados e servidores como ferramentas de auxílio à gestão ou de apoio à decisão.
- Art. 19, §2º: sem solução corporativa, magistrado, servidor ou **colaborador** pode contratar ferramenta privada, nas condições do §3º.
- Art. 19, §3º, II: uso só auxiliar; quem assina **permanece integralmente responsável**.
- Art. 19, §3º, III: o provedor não pode usar os dados para treino ou para fins não autorizados.
- Art. 19, §3º, IV: **vedado** usar LLM externo com dados sigilosos ou em segredo de justiça, **salvo anonimização na origem ou mecanismos técnicos e procedimentais de proteção**.
- Art. 19, §§7º e 8º: quem contrata IA de mercado deve **informar o tribunal**.
- Art. 20, IX: preferir sistemas que permitam não armazenar o histórico de prompts.
- Art. 4º, VII: peritos e assistentes técnicos aparecem como "usuários externos". O texto **não regula expressamente** a IA usada pelos próprios peritos/auxiliares, e "colaborador" não é definido. **Zona cinzenta.**

**Decisão do usuário (reafirmada em 20/11/2026):** **não** consultar a coordenação antes. A ferramenta é, inicialmente, de **uso pessoal**. A consulta escrita ao NatJus/TJMS será feita **depois que a ferramenta estiver funcionando**, apresentando-a pronta. Não bloqueia nenhuma fase.
**Consequência técnica obrigatória:** como não haverá aval prévio, o uso com processos reais depende inteiramente das proteções técnicas, que precisam estar **implementadas e testadas antes do primeiro caso real**: pseudonimização com generalização dos quase-identificadores (4.1), processamento local, tabela de códigos só no notebook, provedor de IA sem uso para treino, log de auditoria, revisão humana e os dois cliques irreversíveis só com o médico.

**OpenEvidence** (openevidence.com; o usuário **paga a assinatura**):
- Os termos proíbem acesso por scripts, bots, scrapers e crawlers e o compartilhamento de usuário e senha.
- Dados de paciente não podem ser inseridos: remover os identificadores antes de qualquer pergunta.
- O conteúdo médico é voltado aos EUA e a medicamentos disponíveis nos EUA. Atenção à realidade brasileira (ANVISA/SUS).
- A **API** é um produto separado, cobrado por uso (openevidence.com/product/api; docs.openevidence.com). A assinatura pessoal **não autoriza automação**.
- Uso no programa: gerar a **pergunta PICO sem identificação**; o médico consulta manualmente e devolve a resposta; o programa confere e cita os **artigos originais**. Automação só via API, se o usuário contratar.

---

## 7. Fases de construção
Não desenvolver os módulos todos ao mesmo tempo. Stack sugerida: **Python no Windows, banco de dados local criptografado, interface acessada pelo navegador (localhost)**. Discutir com o usuário antes de fixar.

| Fase | Conteúdo | Portão para a próxima |
|---|---|---|
| **0 · Protótipo local** | Dados **fictícios**, sem acessar o e-NatJus: M2 (proteção), M3 (pré-preenchimento com fonte), M10 (detector de lacunas), checagem de conflito, semáforo, M6 (tela de revisão) | Testes de proteção de dados aprovados (7.1, item 7) |
| **1 · Inteligência científica** | M5 (Nosso Parecer com prós e contras e histórico temporal), M9 (Auditor de Evidências), M8 (biblioteca de evidências), ainda com casos fictícios e com as notas-modelo do médico | Parecer calibrado com as notas excelentes enviadas pelo médico; auditor bloqueando afirmações sem fonte nos testes |
| **2 · Integração e uso real** | M1 (captura no e-NatJus), "Levar ao e-NatJus", M7 (PDF e checklist), emissão **opção A** | Proteções validadas com o primeiro caso real revisado linha a linha pelo médico; depois, 20 a 30 notas sem correção de campo |
| **3 · Ampliar** | M4 (comparativo MS × SP); API OpenEvidence (opcional); login automático **só se autorizado** | — |

Opção B (emissão pelo programa): **fora do plano** até decisão explícita do usuário (ver 3.1).
Visão de longo prazo, **fora do foco atual** (não desenvolver): tornar público, se o TJMS autorizar, um painel com percentuais de notas favoráveis ou não por ano, baseado só na pesquisa pública do e-NatJus, com os dados de pacientes ocultos e separado da ferramenta pessoal.

### 7.1 Fase 0 — começar por aqui
1. Estrutura do projeto (stack acima).
2. M2: pseudonimizador local (regras + reconhecimento de nomes, CPF, RG, cartão SUS, nº de processo no padrão CNJ NNNNNNN-DD.AAAA.J.TR.OOOO, endereços, telefones, e-mails, nomes de hospitais) + **generalização dos quase-identificadores** (faixa etária, sem município, sem datas exatas), tabela de códigos por caso, reidentificação determinística, conferência e log.
3. M3: preenchimento a partir de documentos fictícios, com a fonte de cada campo.
4. M10: detector de lacunas com rascunho de pedido de complementação.
5. Checagem de conflito de interesse (lista de clientes MEDJUST guardada localmente; hoje vazia, editável pelo usuário).
6. Semáforo (verde / amarelo / vermelho com bloqueio / cinza) e M6: tela de revisão local.
7. **Testes automatizados obrigatórios**, provando:
   - (a) nenhum dado identificável sai para a IA (inclusive variações: nome em maiúsculas, sem acento, abreviado; CPF sem pontos; processo sem máscara);
   - (b) quase-identificadores generalizados (sem idade exata, município ou data exata);
   - (c) dados de um caso **nunca** aparecem em outro;
   - (d) a conferência bloqueia quando nome, nascimento ou processo divergem;
   - (e) vermelho no semáforo desabilita "Levar ao e-NatJus".
8. Processos fictícios para teste: criar alguns (medicamento, procedimento, produto, nota com várias tecnologias, caso com lacunas, caso com conflito) ou usar os que o usuário enviar.

---

## 8. Pendências (estado em 20/11/2026)
- [ ] O usuário enviar **2 ou 3 notas técnicas excelentes** (calibração do parecer). Alternativa oferecida: buscar candidatas na pesquisa pública do e-NatJus, pontuá-las pelo checklist e ele escolher.
- [ ] 1 ou 2 processos-exemplo anonimizados ou fictícios para a Fase 0.
- [ ] Confirmar se o e-NatJus avisa o médico por e-mail quando uma nota é distribuída (o manual só garante o aviso à serventia).
- [ ] Verificar quantas notas do TJSP aparecem na pesquisa pública do e-NatJus.
- [ ] Definir o prazo de retenção dos arquivos identificados (sugestão: 30 dias).
- [ ] Escolher o provedor de IA e conferir as cláusulas de não uso para treino e de retenção.
- [ ] Ativar o BitLocker no notebook Dell (computador do programa).
- [ ] Decidir se a extensão Claude in Chrome continua no Chrome do computador do trabalho (o programa roda no Dell).
- [ ] Consulta escrita à coordenação do NatJus/TJMS — **somente depois** de a ferramenta estar funcionando (decisão do usuário).
- [x] Lista de clientes da MEDJUST: **nenhum cliente** em 20/11/2026. A checagem de conflito começa com a lista vazia; o usuário a atualiza se surgirem clientes.
- [ ] Decidir sobre a opção B (recomendação: não automatizar a emissão).
- [ ] OpenEvidence: manter consulta manual (padrão) ou contratar a API.

---

## 9. Ideias discutidas e descartadas (e por quê)
- **"Pesquisar diariamente sozinho o que tem no meu nome, com o meu login e senha guardados no programa":** descartado por ora. A credencial do e-NatJus é pessoal, liberada pela Corregedoria via CNJ, e o ganho é pequeno (login de cerca de 20 segundos por dia). Decisão: **o médico faz o login e o programa assume dali em diante**. Login automático só com **autorização escrita da coordenação** (Fase 3).
- **Guardar o login e a senha do OpenEvidence no programa:** descartado, porque os termos proíbem automação e compartilhamento de credencial.
- **Colocar no laudo "70% dos pareceres semelhantes seguem o sentido favorável":** descartado. Vira ferramenta interna (M4), porque é argumento de maioria e comprometeria a independência.
- **Amostra fixa de 100 ou 200 laudos (metade TJMS, metade TJSP):** substituída por "todas as notas compatíveis dos últimos 5 anos, com o n visível e alerta se n < 10".
- **Notas técnicas "ruins" como exemplo:** o usuário decidiu não enviar; o checklist de sinais de nota ruim cobre.
- **Programa clicar em "Realizar emissão" (opção B):** fora do plano; recomendação de não automatizar; decisão do usuário pendente.
- **Consultar a coordenação antes de começar:** sugerido pela segunda IA; o usuário decidiu consultar só depois, com a ferramenta funcionando (seção 6).

## 9.1 Contribuições incorporadas da segunda IA consultada pelo usuário (20/11/2026)
Auditor de Evidências (M9); dupla revisão independente; detector de lacunas (M10); argumentos a favor e contra antes da conclusão; biblioteca de evidências em vez de veredictos; semáforo com bloqueio crítico; histórico temporal das fontes; correção "pseudonimização ≠ anonimização" com generalização de quase-identificadores; checagem automática de conflito de interesse; custos do formulário separados de análise econômica; construção em etapas (protótipo local → inteligência científica → integração).

---

## 10. Ambiente do usuário
- **O programa será desenvolvido e rodará no notebook Dell de casa do usuário** (decisão de 20/11/2026), com o Claude Code instalado localmente. Esse notebook é o computador de trabalho do programa: BitLocker, pasta do projeto e login no e-NatJus ficam nele.
- O usuário tem dois Chromes com a extensão Claude in Chrome conectados à conta: **"Browser 1"** (provavelmente o Dell de casa) e **"Browser 2"** (o computador do trabalho, usado na conversa de planejamento). Na Fase 1, a automação do navegador acontece no **Chrome do Dell**. Confirmar com o usuário qual navegador ou perfil usar antes de qualquer ação.
- Não usar o Claude Code online (nuvem) com dados reais. No máximo para a Fase 0, com dados fictícios.
- Preferência registrada: o usuário **não quer que o Claude controle o computador dele** (computer use: tela, mouse, outros apps). Automação de navegador e Claude Code na pasta do projeto foram aceitos, com transparência. Na dúvida, perguntar.
- **Credenciais:** o usuário chegou a mandar senhas pelo chat; foi orientado a trocá-las e a **não enviar credenciais**. O programa nunca deve pedir, registrar ou exibir senhas, CPF de login etc.

---

## 11. Material de referência
- Manuais (PDF) enviados pelo usuário: "Guia do Usuário e-NatJus" (manual básico), "Guia para solicitação e elaboração de Notas Técnicas (e-natjus)" — NATS do Hospital Sírio-Libanês, jun/2019 (manual técnico), "Guia do Usuário — Atualização Sistema e-Natjus" (devoluções, múltiplas tecnologias, e-mail obrigatório, esfera/órgão, plantão).
- Curso EJUD-MS "e-NatJus – Guia para Emissão de Nota Técnica" (autoinstrucional): Aulas 1–7 em vídeo (1 introdução; 2 nota de medicamento; 3 nota de procedimento; 4 nota de produto; 5 múltiplas tecnologias; 6 emissão; 7 exportação em PDF) e Módulo II em texto (1 introdução; 2 como redigir e salvar; 3 como emitir; 4 inserir no SAJ; 5 inserir no eproc; 6 fontes). O conteúdo útil está nas seções 5.x deste arquivo.
- Documento do projeto claude.ai: `claude/aulas-e-natjus-campos-da-nota-tecnica.md`.
- Desenho visual: https://claude.ai/artifact/HMn99K8U844s5f7YoFB6Xk
