"""M3 (pré-preenchimento com fonte) + conferência + conflito + M10 + semáforo.

Monta, para um caso, os campos do formulário do e-NatJus NA MESMA ORDEM
do sistema, cada um com valor, fonte e cor:

  verde    — conferido (fonte confirmada);
  amarelo  — revisar (fonte incompleta, divergência menor, fonte oficial a conferir);
  vermelho — bloqueio crítico (divergência de paciente, processo, tecnologia ou dose;
             conflito de interesse). Com vermelho, "Levar ao e-NatJus" fica desabilitado;
  cinza    — não informado nos autos (pode ser lacuna, ver M10).

Nenhum campo é preenchido sem fonte (regra 5).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from . import conflito as mod_conflito
from . import fontes_oficiais as fo
from . import lacunas as mod_lacunas
from .caso import Caso, Repositorio
from .documentos import Achado, LeitorCaso, doses
from .generalizacao import idade_em
from .texto import nomes_compativeis, normalizar, so_digitos

VERDE, AMARELO, VERMELHO, CINZA = "verde", "amarelo", "vermelho", "cinza"
FONTE_SOLICITACAO = "Solicitação do e-NatJus"


@dataclass
class Campo:
    chave: str
    rotulo: str
    valor: str = ""
    status: str = CINZA
    fontes: list[dict] = field(default_factory=list)
    obs: str = ""
    obrigatorio: bool = True
    link: tuple[str, str] | None = None
    corrigido: bool = False


@dataclass
class Grupo:
    titulo: str
    campos: list[Campo]


@dataclass
class AbaTecnologia:
    rotulo: str
    tipo: str
    descricao: str
    grupos: list[Grupo]


@dataclass
class Analise:
    caso: Caso
    comuns: list[Grupo]
    tecnologias: list[AbaTecnologia]
    final: list[Grupo]
    lacunas: list[mod_lacunas.Lacuna]
    conflito: mod_conflito.ResultadoConflito
    resumo: list[tuple[str, str]] = field(default_factory=list)
    pedido_complementacao: str = ""
    sugestao_devolucao: str | None = None

    def campos(self) -> list[Campo]:
        saida = [c for g in self.comuns for c in g.campos]
        for aba in self.tecnologias:
            saida += [c for g in aba.grupos for c in g.campos]
        saida += [c for g in self.final for c in g.campos]
        return saida

    @property
    def bloqueios(self) -> list[str]:
        motivos = [f"{c.rotulo}: {c.obs}" for c in self.campos() if c.status == VERMELHO]
        if self.conflito.bloqueia:
            pares = "; ".join(f"«{r}» × cliente «{c}»" for r, c in self.conflito.coincidencias)
            motivos.append(f"Conflito de interesse: {pares}. Avalie impedimento/suspeição (CPC, art. 148).")
        return motivos

    @property
    def pode_levar(self) -> bool:
        """Regra do semáforo: qualquer vermelho desabilita "Levar ao e-NatJus"."""
        return not self.bloqueios

    def contagem(self) -> dict:
        c = {VERDE: 0, AMARELO: 0, VERMELHO: 0, CINZA: 0}
        for campo in self.campos():
            c[campo.status] += 1
        c["bloqueios"] = len(self.bloqueios)
        c["pendencias"] = c[VERMELHO] + c[AMARELO] + (1 if self.conflito.bloqueia else 0)
        return c


# ------------------------------------------------------------------ utilidades

def _fonte_solicitacao(trecho: str) -> dict:
    return {"documento": FONTE_SOLICITACAO, "trecho": trecho}


def _data_br(iso: str) -> str:
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return iso or ""


def consolidar(chave: str, rotulo: str, base: str, achados: list[Achado], *, critico: bool,
               igual=None, compativel=None, exibir=None) -> Campo:
    """Compara o valor da solicitação com o que consta nos documentos."""
    igual = igual or (lambda a, b: normalizar(a) == normalizar(b))
    exibir = exibir or (lambda v: v)
    fontes = ([_fonte_solicitacao(exibir(base))] if base else []) + [a.fonte() for a in achados]
    if not base and not achados:
        return Campo(chave, rotulo, "", CINZA, [], "Não informado nos autos.")
    valor = base or achados[0].valor
    divergentes = [a for a in achados if not igual(valor, a.valor)]
    campo = Campo(chave, rotulo, exibir(valor), VERDE, fontes)
    if divergentes:
        reais = [a for a in divergentes if not (compativel and compativel(valor, a.valor))]
        if reais:
            docs = "; ".join(f"«{exibir(a.valor)}» em {a.documento}" for a in reais)
            campo.status = VERMELHO if critico else AMARELO
            origem = "a solicitação" if base else achados[0].documento
            campo.obs = f"Divergência: «{exibir(valor)}» n{'a' if base else 'o'} {origem} × {docs}."
        else:
            docs = ", ".join(sorted({a.documento for a in divergentes}))
            campo.obs = f"Conferido. Grafia abreviada ou diferente em: {docs}."
    elif not achados:
        campo.status = AMARELO
        campo.obs = "Consta só na solicitação do e-NatJus; não encontrado nos documentos para conferência."
    else:
        n = len({a.documento for a in achados})
        campo.obs = f"Conferido: {'solicitação e ' if base else ''}{n} documento(s) concordam."
    return campo


def _referencia(refs: dict, tecnologia: str, campo: str, hoje: date) -> dict | None:
    chave_tec = normalizar(re.sub(r"\d.*$", "", tecnologia)).strip()
    for nome, dados in refs.items():
        if normalizar(nome) == chave_tec and isinstance(dados, dict) and campo in dados:
            return dados[campo]
    return None


def _campo_regulatorio(prefixo: str, chave: str, rotulo: str, fonte: tuple[str, str], tecnologia: str,
                       refs: dict, hoje: date, sugestao: str = "", fonte_sugestao: dict | None = None) -> Campo:
    ref = _referencia(refs, tecnologia, chave, hoje)
    campo = Campo(f"{prefixo}.{chave}", rotulo, link=fonte if fonte[1] else None)
    if ref and ref.get("valor") and ref.get("fonte"):
        campo.valor = ref["valor"]
        campo.fontes = [{"documento": ref["fonte"], "trecho": f"Conferido pelo médico em {_data_br(ref.get('data_conferencia', ''))}"}]
        if fo.conferencia_vigente(ref.get("data_conferencia", ""), hoje):
            campo.status = VERDE
            campo.obs = "Da base local de referências conferidas."
        else:
            campo.status = AMARELO
            campo.obs = f"Conferência com mais de {fo.VALIDADE_DIAS} dias: verificar se mudou."
        return campo
    campo.status = AMARELO
    campo.valor = sugestao
    if sugestao and fonte_sugestao:
        campo.fontes = [fonte_sugestao]
    campo.obs = ("A conferir na fonte oficial" + ("" if fonte[1] else f": {fonte[0]}") + "."
                 + (" O valor exibido é só sugestão." if sugestao else ""))
    return campo


# ------------------------------------------------------------------ montagem

def analisar(repo: Repositorio, caso_id: str, hoje: date | None = None) -> Analise:
    caso = repo.carregar(caso_id)
    return analisar_caso(caso, repo.clientes(), repo.referencias(), hoje)


def analisar_caso(caso: Caso, clientes: list[str], refs: dict | None = None, hoje: date | None = None) -> Analise:
    hoje = hoje or date.today()
    refs = refs or {}
    s = caso.solicitacao
    leitor = LeitorCaso(caso.documentos)
    pac = s.get("paciente", {})
    rep = s.get("representacao", {})
    proc = s.get("processo", {})

    # ---------------- paciente
    nome = consolidar("pac.nome", "Nome do paciente", pac.get("nome", ""), leitor.nomes_paciente(),
                      critico=True, compativel=nomes_compativeis)
    nasc = consolidar("pac.nascimento", "Data de nascimento", pac.get("data_nascimento", ""), leitor.nascimentos(),
                      critico=True, exibir=_data_br)
    idade = Campo("pac.idade", "Idade (automática no e-NatJus)")
    try:
        d = date.fromisoformat(pac.get("data_nascimento", ""))
        idade.valor = f"{idade_em(d, caso.data_referencia)} anos"
        idade.status = VERDE if nasc.status == VERDE else nasc.status if nasc.status != VERMELHO else AMARELO
        idade.fontes = [{"documento": "Cálculo", "trecho": "a partir da data de nascimento e da data da solicitação"}]
        idade.obs = "Calculada automaticamente pelo e-NatJus."
    except ValueError:
        idade.obs = "Sem data de nascimento."
    sexo = consolidar("pac.sexo", "Sexo (biológico)", pac.get("sexo", ""), leitor.sexos(), critico=False)
    cidade = consolidar("pac.cidade", "Cidade", pac.get("cidade", ""), leitor.cidades(), critico=False)

    # ---------------- representação
    tipo_rep = rep.get("tipo", "")
    grupo_rep = []
    achados_rep = leitor.representacao()
    if tipo_rep in ("Defensoria Pública", "Ministério Público"):
        c = consolidar("rep.tipo", "Autor está representado por", tipo_rep, achados_rep, critico=False)
        grupo_rep.append(c)
        grupo_rep.append(Campo("rep.nome", "Nome do advogado", "", VERDE, [_fonte_solicitacao(tipo_rep)],
                               f"Representado por {tipo_rep}: deixar nome e OAB em branco.", obrigatorio=False))
    else:
        advs = leitor.advogados()
        achados_nome = [Achado(a.valor.split(" | ")[0], a.documento, a.trecho) for a in advs if a.valor.split(" | ")[0]]
        achados_oab = [Achado(a.valor.split(" | ")[1], a.documento, a.trecho) for a in advs if " | " in a.valor]
        grupo_rep.append(consolidar("rep.nome", "Nome do advogado", rep.get("nome", ""), achados_nome, critico=False,
                                    compativel=nomes_compativeis))
        grupo_rep.append(consolidar("rep.oab", "Número OAB", rep.get("oab", ""), achados_oab, critico=False,
                                    igual=lambda a, b: so_digitos(a) == so_digitos(b)))
        for c in grupo_rep:
            c.obrigatorio = False

    # ---------------- processo
    processo = consolidar("proc.numero", "Número do processo", proc.get("numero", ""), leitor.processos(),
                          critico=True, igual=lambda a, b: so_digitos(a) == so_digitos(b))
    esfera = Campo("proc.esfera", "Esfera/Órgão", "Justiça Estadual", VERDE,
                   [{"documento": "Regra do formulário (TJMS)", "trecho": "Esfera/Órgão = Justiça Estadual"}], "")
    vara_txt = proc.get("vara", "")
    if proc.get("comarca"):
        vara_txt = f"{vara_txt} de {proc['comarca']}" if vara_txt else proc["comarca"]
    vara = Campo("proc.vara", "Vara/Serventia (vara e depois comarca)", vara_txt,
                 VERDE if proc.get("vara") and proc.get("comarca") else AMARELO if vara_txt else CINZA,
                 [_fonte_solicitacao(vara_txt)] if vara_txt else [],
                 "" if proc.get("vara") and proc.get("comarca") else "Vara ou comarca ausente na solicitação.")

    # ---------------- diagnóstico
    cids = leitor.cids()
    cid_unicos = list(dict.fromkeys(a.valor for a in cids))
    cid = Campo("diag.cid", "CID-10")
    if cids:
        cid.valor = ", ".join(cid_unicos)
        cid.fontes = [a.fonte() for a in cids]
        no_relatorio = any(leitor.tipos[a.documento] == "relatorio_medico" for a in cids)
        cid.status = VERDE if no_relatorio else AMARELO
        cid.obs = "Como consta nos documentos." if no_relatorio else "CID só na receita; conferir no relatório."
        if len(cid_unicos) > 1:
            cid.obs += " Mais de um CID citado: escolher o principal."
    else:
        cid.obs = "CID não informado nos documentos."
    diags = leitor.diagnosticos()
    diag = Campo("diag.descricao", "Diagnóstico (detalhamento dentro do CID)", obrigatorio=False)
    if diags:
        diag.valor, diag.status, diag.fontes = diags[0].valor, VERDE, [a.fonte() for a in diags[:3]]
        diag.obs = "Como escrito no relatório."
    else:
        diag.obs = "Não detalhado nos documentos."
    exames = leitor.exames()
    meios = Campo("diag.meios", "Meio(s) confirmatório(s) do diagnóstico já realizado(s)")
    if exames:
        meios.valor = "\n".join(a.valor for a in exames)
        meios.status = VERDE
        meios.fontes = [a.fonte() for a in exames]
        meios.obs = "Exames e resultados conforme os documentos anexados."
    else:
        meios.obs = "Nenhum exame ou avaliação confirmatória nos autos (ver lacunas)."

    comuns = [
        Grupo("Paciente", [nome, nasc, idade, sexo, cidade]),
        Grupo("Advogado do autor", grupo_rep),
        Grupo("Processo", [processo, esfera, vara]),
        Grupo("Diagnóstico principal", [cid, diag, meios]),
    ]

    # ---------------- tecnologias
    itens = leitor.itens_prescritos()
    abas: list[AbaTecnologia] = []
    eh_onco = any(re.match(r"^(C\d{2}|D0\d|D[1-4]\d)", c) for c in cid_unicos)
    for i, tec in enumerate(s.get("tecnologias", [])):
        letra = chr(ord("A") + i)
        prefixo = f"tec{i}"
        tipo = tec.get("tipo", "medicamento")
        desc = tec.get("descricao", "")
        item = mod_lacunas.encontrar_item(desc, itens)
        grupos = [Grupo("Tipo da tecnologia", [Campo(f"{prefixo}.tipo", "Tipo da tecnologia", tipo.capitalize(), VERDE,
                                                     [_fonte_solicitacao(f"{tipo}: {desc}")])])]
        ident = Campo(f"{prefixo}.descricao",
                      "Princípio ativo" if tipo == "medicamento" else "Descrição")
        if item:
            ident.valor = item.nome
            ident.status = VERDE
            ident.fontes = [_fonte_solicitacao(desc), {"documento": item.documento, "trecho": item.trecho}]
            ident.obs = "Tecnologia da solicitação confere com a receita."
        elif itens:
            ident.valor = desc
            ident.status = VERMELHO
            ident.fontes = [_fonte_solicitacao(desc)] + [{"documento": it.documento, "trecho": it.trecho} for it in itens]
            ident.obs = f"A tecnologia «{desc}» não confere com a receita ({', '.join(it.nome for it in itens)})."
        else:
            ident.valor = desc
            ident.status = AMARELO
            ident.fontes = [_fonte_solicitacao(desc)]
            ident.obs = "Sem receita para conferir a tecnologia."
        campos_presc = [ident]

        def campo_receita(chave, rotulo, valor_extra=None, obrig=True):
            c = Campo(f"{prefixo}.{chave}", rotulo, obrigatorio=obrig)
            v = item.campos.get(chave) if item else None
            if valor_extra is not None:
                v = valor_extra
            if v:
                c.valor, c.status = v, VERDE
                c.fontes = [{"documento": item.documento, "trecho": item.trecho}] if item else []
                c.obs = "Conforme o solicitado no processo (receita)."
            else:
                c.obs = "Não informado na receita (ver lacunas)."
            return c

        if tipo == "medicamento":
            via = campo_receita("via", "Via de administração")
            posologia = campo_receita("posologia", "Posologia")
            if item and item.campos.get("posologia"):
                dose_receita = doses(item.nome + " " + item.campos["posologia"])
                for frase in leitor.doses_no_relatorio(item.nome):
                    dose_rel = doses(frase.valor)
                    if dose_rel - dose_receita and dose_receita - dose_rel:
                        posologia.status = VERMELHO
                        posologia.fontes.append(frase.fonte())
                        posologia.obs = (f"Dose divergente: receita «{item.campos['posologia']}» × relatório "
                                         f"«{frase.valor.strip()}». Confirmar a dose com os autos.")
                        break
            continuo_txt = (item.campos.get("uso_continuo", "") + " " + item.campos.get("duracao", "")) if item else ""
            continuo = campo_receita("uso_continuo", "Uso contínuo",
                                     "Sim" if re.search(r"(?i)cont[ií]nuo|sim", continuo_txt) else None, obrig=False)
            duracao_val = item.campos.get("duracao") if item else None
            if duracao_val and re.search(r"(?i)cont[ií]nuo|indetermin", duracao_val):
                duracao_val = "Indeterminado"
            duracao = campo_receita("duracao", "Duração do tratamento", duracao_val, obrig=False)
            campos_presc += [via, posologia, continuo, duracao]
            regs = []
            for chave, rotulo, fonte in fo.CAMPOS_MEDICAMENTO:
                sug, fonte_sug = "", None
                if chave == "oncologico" and cid_unicos:
                    sug = "Sim (sugestão: CID do capítulo de neoplasias)" if eh_onco else "Não (sugestão pelo CID)"
                    fonte_sug = {"documento": "Sugestão pelo CID-10 dos documentos", "trecho": ", ".join(cid_unicos)}
                regs.append(_campo_regulatorio(prefixo, chave, rotulo, fonte, item.nome if item else desc, refs, hoje, sug, fonte_sug))
            grupos.append(Grupo("Medicamento", campos_presc + regs[:6]))
            grupos.append(Grupo("Outras tecnologias disponíveis", regs[6:9]))
            grupos.append(Grupo("Custo da tecnologia", regs[9:]))
        elif tipo == "procedimento":
            qtd = campo_receita("quantidade", "Quantidade", obrig=False)
            regs = [_campo_regulatorio(prefixo, k, r, f, desc, refs, hoje) for k, r, f in fo.CAMPOS_PROCEDIMENTO]
            grupos.append(Grupo("Procedimento", campos_presc + [qtd, regs[0]]))
            grupos.append(Grupo("Outras tecnologias disponíveis", [regs[1]]))
            grupos.append(Grupo("Custo da tecnologia", [regs[2]]))
        else:
            uso = campo_receita("posologia", "Quantidade / frequência de uso")
            qtd = campo_receita("quantidade", "Quantidade mensal", obrig=False)
            dur = campo_receita("duracao", "Tempo de uso", obrig=False)
            regs = [_campo_regulatorio(prefixo, k, r, f, desc, refs, hoje) for k, r, f in fo.CAMPOS_PRODUTO]
            grupos.append(Grupo("Produto", [regs[0]] + campos_presc + [uso, qtd, dur, regs[1]]))
            grupos.append(Grupo("Outras tecnologias disponíveis", [regs[2]]))
            grupos.append(Grupo("Custo da tecnologia", [regs[3]]))

        grupos.append(Grupo("Análise (bloco final da tecnologia)", _bloco_final_tecnologia(prefixo, caso, leitor, item, desc, refs, hoje)))
        abas.append(AbaTecnologia(f"NT {s.get('nt_numero', '?')}-{letra}", tipo, desc, grupos))

    final = [Grupo("Responsáveis e fechamento", [
        Campo("fim.natjus", "NatJus responsável", "MS", VERDE, [{"documento": "Configuração", "trecho": "NatJus estadual de MS"}]),
        Campo("fim.instituicao", "Instituição responsável", "Tribunal de Justiça de Mato Grosso do Sul", VERDE,
              [{"documento": "Configuração", "trecho": "TJMS"}]),
        Campo("fim.tutoria", "Nota técnica elaborada com apoio de tutoria?", "Não", AMARELO,
              [{"documento": "Padrão do programa", "trecho": "Não"}], "Confirmar (houve Tutoria NATS?)."),
        Campo("fim.outras", "Outras informações", "Nada a acrescentar", AMARELO,
              [{"documento": "Padrão do formulário", "trecho": "obrigatório; sem nada: «Nada a acrescentar»"}],
              "Confirmar ou complementar."),
        Campo("fim.anexos", "Anexos (até 4)", "", CINZA, [], "Opcional.", obrigatorio=False),
    ])]

    # ---------------- correções do médico
    correcoes = caso.estado.get("correcoes", {})
    for grupo_campos in [comuns, final] + [a.grupos for a in abas]:
        for g in grupo_campos:
            for c in g.campos:
                corr = correcoes.get(c.chave)
                if corr:
                    original = c.valor
                    c.valor = corr["valor"]
                    c.status = VERDE
                    c.corrigido = True
                    c.fontes = [{"documento": "Correção do médico", "trecho": f"{corr.get('quando', '')} — {corr.get('nota') or 'valor confirmado pelo médico'}"}] + c.fontes
                    c.obs = f"Corrigido/confirmado pelo médico. Valor anterior: «{original or 'vazio'}». " + (c.obs if c.obs else "")

    # ---------------- conflito, lacunas, resumo
    requeridos = [s.get("requerido", "")] + [a.valor for a in leitor.requeridos()]
    res_conflito = mod_conflito.checar([r for r in requeridos if r], clientes, caso.estado.get("avaliacao_conflito"))
    lac = mod_lacunas.detectar(caso, leitor)
    analise = Analise(caso, comuns, abas, final, lac, res_conflito)
    analise.pedido_complementacao = mod_lacunas.pedido_complementacao(caso, lac)
    analise.sugestao_devolucao = mod_lacunas.sugestao_devolucao(lac)
    analise.resumo = _resumo(analise)
    return analise


def _bloco_final_tecnologia(prefixo, caso, leitor, item, desc, refs, hoje) -> list[Campo]:
    fase1 = "Fase 1: Nosso Parecer (M5), com Auditor de Evidências (M9)."
    campos = [
        Campo(f"{prefixo}.evidencias", "Evidências sobre a eficácia e segurança da tecnologia", obs=fase1),
        Campo(f"{prefixo}.beneficio", "Benefício/efeito/resultado esperado da tecnologia", obs=fase1),
        _campo_regulatorio(prefixo, "conitec", "Recomendações da CONITEC para a situação clínica do demandante",
                           fo.CONITEC, item.nome if item else desc, refs, hoje),
        Campo(f"{prefixo}.conclusao_justificada", "Conclusão justificada (Favorável / Não Favorável)", obs=fase1),
        Campo(f"{prefixo}.conclusao", "Conclusão (argumentos)", obs=fase1),
        Campo(f"{prefixo}.ha_evidencias", "Há evidências científicas?", obs=fase1),
    ]
    urg = Campo(f"{prefixo}.urgencia", "Justifica-se a alegação de urgência (definição do CFM)?", status=AMARELO)
    texto = leitor.texto_relatorio()
    alegada = bool(caso.solicitacao.get("urgente"))
    m_vida = mod_lacunas.URGENCIA_VIDA.search(texto)
    m_func = mod_lacunas.URGENCIA_FUNCAO.search(texto)
    if m_vida:
        urg.valor = "Sugestão: Sim — risco potencial de vida"
        urg.fontes = [{"documento": "relatório médico", "trecho": _frase(texto, m_vida.start())}]
    elif m_func:
        urg.valor = "Sugestão: Sim — risco de lesão de órgão ou comprometimento de função"
        urg.fontes = [{"documento": "relatório médico", "trecho": _frase(texto, m_func.start())}]
    else:
        urg.valor = "Sugestão: Não"
        urg.fontes = [{"documento": "relatório médico", "trecho": "Sem descrição de risco de vida ou de lesão de órgão/função."}]
    urg.fontes.insert(0, _fonte_solicitacao(f"Urgente: {'Sim' if alegada else 'Não'}"))
    urg.obs = ("Sugestão fundamentada na Res. CFM 1451/95 a partir do relatório; a decisão é do médico. "
               f"Urgência alegada na solicitação: {'Sim' if alegada else 'Não'}.")
    campos.insert(6, urg)
    campos.append(Campo(f"{prefixo}.referencias", "Referências bibliográficas", obs=fase1))
    return campos


def _frase(texto: str, pos: int) -> str:
    ini = max(texto.rfind(".", 0, pos), texto.rfind("\n", 0, pos)) + 1
    fim_ponto = texto.find(".", pos)
    fim = fim_ponto + 1 if fim_ponto >= 0 else len(texto)
    return texto[ini:fim].strip()


def _resumo(a: Analise) -> list[tuple[str, str]]:
    por_chave = {c.chave: c for c in a.campos()}
    frases: list[tuple[str, str]] = []
    ident = [por_chave.get(k) for k in ("pac.nome", "pac.nascimento", "proc.numero")]
    if any(c and c.status == VERMELHO for c in ident):
        frases.append((VERMELHO, "Divergência de identificação (paciente ou processo) entre a solicitação e os documentos"))
    elif all(c and c.status == VERDE for c in ident):
        frases.append((VERDE, "Paciente e processo conferidos com os documentos"))
    else:
        frases.append((AMARELO, "Identificação do paciente ou do processo sem conferência completa nos documentos"))
    cid, meios = por_chave.get("diag.cid"), por_chave.get("diag.meios")
    if cid and cid.status == VERDE and meios and meios.status == VERDE:
        frases.append((VERDE, "Diagnóstico identificado e conferido"))
    elif cid and cid.valor:
        frases.append((AMARELO, "Diagnóstico citado, mas sem exame confirmatório completo nos autos"))
    else:
        frases.append((CINZA, "CID não informado nos autos"))
    tec_verm = [c for aba in a.tecnologias for g in aba.grupos for c in g.campos if c.status == VERMELHO]
    if tec_verm:
        frases.append((VERMELHO, "Divergência de tecnologia ou dose entre a solicitação, a receita e o relatório"))
    elif a.tecnologias:
        frases.append((VERDE, "Tecnologia(s) e posologia conferidas com a receita"))
    regs = [c for c in a.campos() if c.link]
    if regs and all(c.status == VERDE for c in regs):
        frases.append((VERDE, "Registro ANVISA, bula, PCDT, SUS e CONITEC conferidos"))
    else:
        frases.append((AMARELO, "Registro ANVISA, bula, PCDT, inclusão no SUS, CONITEC e custo a conferir nas fontes oficiais"))
    codigos = {l.codigo for l in a.lacunas}
    if "sem_tratamento_previo" in codigos:
        frases.append((AMARELO, "Tratamentos anteriores sem comprovação nos autos"))
    elif any(t.tipo == "medicamento" for t in a.tecnologias):
        frases.append((VERDE, "Tratamentos anteriores documentados"))
    criticas = [l for l in a.lacunas if l.critica]
    if criticas:
        frases.append((AMARELO, f"{len(criticas)} lacuna(s) crítica(s) de informação médica — ver pedido de complementação"))
    if a.conflito.bloqueia:
        frases.append((VERMELHO, "Conflito de interesse: o requerido consta da lista de clientes MEDJUST"))
    elif a.conflito.ha_conflito:
        frases.append((AMARELO, "Conflito de interesse avaliado pelo médico (justificativa registrada)"))
    else:
        n = a.conflito.clientes_verificados
        frases.append((VERDE, "Sem conflito de interesse" + (" (lista de clientes vazia)" if n == 0 else f" com os {n} cliente(s) da lista")))
    frases.append((CINZA, "Nosso Parecer (M5) e Auditor de Evidências (M9): previstos para a Fase 1"))
    return frases
