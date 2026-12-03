"""Leitura dos documentos de um caso, sempre guardando a fonte de cada achado.

Fase 0: os documentos são textos fictícios semiestruturados (rótulos como
"Paciente:", "CID-10:", "Posologia:"). Documentos reais (PDF, digitalizados)
exigirão extração de texto e, na Fase 1, leitura assistida por IA sobre o
texto JÁ pseudonimizado. Toda função aqui devolve o trecho de onde tirou o
valor, para a tela de revisão mostrar a fonte (regra 5).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .generalizacao import DATA_EXTENSO, DATA_NUM, _mes
from .protecao import CNJ_RE, CRM_RE, OAB_RE
from .texto import MAIUSC, MINUSC, normalizar

TIPOS = {
    "relatorio": "relatorio_medico",
    "receita": "receita",
    "pedido": "receita",
    "laudo": "laudo",
    "exame": "laudo",
    "prontuario": "prontuario",
    "peticao": "peticao_inicial",
    "procuracao": "procuracao",
    "documento": "documento_pessoal",
    "comprovante": "documento_pessoal",
}
NOMES_TIPO = {
    "relatorio_medico": "Relatório médico",
    "receita": "Receita / Pedido Referência Médica",
    "laudo": "Laudo de exame",
    "prontuario": "Prontuário",
    "peticao_inicial": "Petição inicial",
    "procuracao": "Procuração",
    "documento_pessoal": "Documento pessoal",
    "outro": "Outro documento",
}
# Minimização (4.1, camada 3): só documentos clínicos podem ir à IA.
CLINICOS = {"relatorio_medico", "receita", "laudo", "prontuario"}


def tipo_documento(nome_arquivo: str) -> str:
    base = normalizar(nome_arquivo).lower()
    for prefixo, tipo in TIPOS.items():
        if base.startswith(prefixo):
            return tipo
    return "outro"


@dataclass
class Achado:
    valor: str
    documento: str          # nome do arquivo
    trecho: str             # linha ou frase de onde saiu

    def fonte(self) -> dict:
        return {"documento": self.documento, "trecho": self.trecho.strip()[:300]}


@dataclass
class ItemPrescrito:
    tipo: str               # medicamento / produto / procedimento
    nome: str
    campos: dict = field(default_factory=dict)  # via, posologia, duracao, uso_continuo, quantidade
    documento: str = ""
    trecho: str = ""


def _linhas_rotulo(texto: str, rotulos: str) -> list[tuple[str, str]]:
    """Valores de linhas "Rótulo: valor". Corta em 2+ espaços (vários rótulos na mesma linha)."""
    regex = re.compile(r"(?im)^[ \t\-•*]*(?:" + rotulos + r")\s*[:\-–]\s*(.+?)\s*$")
    saida = []
    for m in regex.finditer(texto):
        valor = re.split(r"\s{3,}|\t", m.group(1))[0].strip(" .;")
        if valor:
            saida.append((valor, m.group(0)))
    return saida


def _inline_rotulo(texto: str, rotulos: str) -> list[tuple[str, str]]:
    """Rótulo em qualquer ponto da linha ("... Data de nascimento: 03/05/1960   Sexo: F")."""
    regex = re.compile(r"(?i)(?:" + rotulos + r")\s*[:\-–]\s*([^\n]+?)(?=\s{3,}|\t|$)", re.M)
    return [(m.group(1).strip(" .;"), m.group(0)) for m in regex.finditer(texto) if m.group(1).strip(" .;")]


def _secao(texto: str, titulos: str) -> list[tuple[str, str]]:
    """Conteúdo de uma seção "Título:" até a linha em branco seguinte."""
    regex = re.compile(r"(?im)^[ \t]*(?:" + titulos + r")\s*:\s*(.*)$")
    saida = []
    for m in regex.finditer(texto):
        inicio = m.end()
        resto = texto[inicio:]
        fim = re.search(r"\n[ \t]*\n|\n[ \t]*[A-ZÁ-Ú][^\n:]{2,40}:\s", resto)
        corpo = (m.group(1) + "\n" + (resto[: fim.start()] if fim else resto)).strip()
        if corpo:
            saida.append((corpo, m.group(0) + ("\n" + resto[: fim.start()] if fim else resto)))
    return saida


def parse_data(s: str) -> date | None:
    m = DATA_NUM.search(s)
    if m:
        try:
            a = int(m.group(3))
            a = a + 2000 if a < 100 else a
            return date(a, int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    m = DATA_EXTENSO.search(s)
    if m:
        try:
            return date(int(m.group(3)), _mes(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


DOSE_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(mg|mcg|µg|g|UI|ml|mL|unidades|U)\b(?:\s*/\s*(ml|mL|kg|dia|g))?", re.I)


def doses(texto: str) -> set[str]:
    saida = set()
    for m in DOSE_RE.finditer(texto):
        num = m.group(1).replace(",", ".").rstrip("0").rstrip(".") if "." in m.group(1).replace(",", ".") else m.group(1)
        unidade = m.group(2).lower().replace("unidades", "ui").replace("µg", "mcg")
        if unidade == "u":
            unidade = "ui"
        sufixo = ("/" + m.group(3).lower()) if m.group(3) else ""
        saida.add(f"{num} {unidade}{sufixo}")
    return saida


class LeitorCaso:
    """Extrai, com fonte, as informações dos documentos de um caso."""

    def __init__(self, documentos: dict[str, str]):
        self.documentos = documentos
        self.tipos = {nome: tipo_documento(nome) for nome in documentos}

    def docs(self, *tipos: str) -> list[tuple[str, str]]:
        return [(n, t) for n, t in self.documentos.items() if not tipos or self.tipos[n] in tipos]

    def _coletar(self, func, *tipos) -> list[Achado]:
        saida = []
        for nome, texto in self.docs(*tipos):
            for valor, trecho in func(texto):
                saida.append(Achado(valor, nome, trecho))
        return saida

    # ---------- identificação ----------
    def nomes_paciente(self) -> list[Achado]:
        rot = r"paciente|nome do paciente|nome completo|nome|benefici[aá]ri[oa]|autor[a]?|requerente"
        achados = self._coletar(lambda t: _linhas_rotulo(t, rot))
        achados += self._coletar(lambda t: _inline_rotulo(t, r"paciente|nome do paciente"))
        # petição: "FULANO DE TAL, brasileiro(a), ..."
        regex = re.compile(rf"(?m)^\s*([{MAIUSC}][{MAIUSC} ]{{5,}}?),\s+(?:brasileir|menor|representad)")
        for nome, texto in self.docs("peticao_inicial"):
            for m in regex.finditer(texto):
                achados.append(Achado(m.group(1).strip(), nome, m.group(0)))
        vistos, saida = set(), []
        for a in achados:
            a.valor = re.split(r"\s*,|\s+-\s+|\s{2,}|\s+(?=(?i:data|sexo|idade|cpf|dn)\b)", a.valor)[0].strip()
            chave = (normalizar(a.valor), a.documento)
            if a.valor and len(a.valor.split()) >= 2 and chave not in vistos:
                vistos.add(chave)
                saida.append(a)
        return saida

    def nascimentos(self) -> list[Achado]:
        rot = r"data de nascimento|data de nasc\.?|nascimento|d\.?n\.?"
        achados = self._coletar(lambda t: _inline_rotulo(t, rot))
        regex = re.compile(r"(?i)nascid[oa] em\s+([^\n,;]+)")
        achados += self._coletar(lambda t: [(m.group(1), m.group(0)) for m in regex.finditer(t)])
        saida = []
        for a in achados:
            d = parse_data(a.valor)
            if d:
                saida.append(Achado(d.isoformat(), a.documento, a.trecho))
        return saida

    def sexos(self) -> list[Achado]:
        saida = []
        for a in self._coletar(lambda t: _inline_rotulo(t, r"sexo")):
            v = normalizar(a.valor)
            if v.startswith("F"):
                saida.append(Achado("Feminino", a.documento, a.trecho))
            elif v.startswith("M"):
                saida.append(Achado("Masculino", a.documento, a.trecho))
        return saida

    def cidades(self) -> list[Achado]:
        achados = self._coletar(lambda t: _linhas_rotulo(t, r"cidade|munic[ií]pio(?: de resid[eê]ncia)?"))
        regex = re.compile(
            rf"(?i:residente|domiciliad[oa])[^.\n]*?\b(?:em|no munic[ií]pio de)\s+([{MAIUSC}][\w{MINUSC} ]+?)\s*[/\-]\s*MS\b"
        )
        achados += self._coletar(lambda t: [(m.group(1), m.group(0)) for m in regex.finditer(t)])
        for a in achados:
            a.valor = re.sub(r"\s*[/\-]\s*MS$", "", a.valor).strip()
        return achados

    def processos(self) -> list[Achado]:
        return self._coletar(lambda t: [(m.group(0), _linha_de(t, m.start())) for m in CNJ_RE.finditer(t)])

    def requeridos(self) -> list[Achado]:
        regex = re.compile(r"(?i)em (?:face|desfavor)\s+d[eoa]s?\s+(.+?)(?:,|\.|\n|\s+pelos\b|\s+para\b)")
        return self._coletar(lambda t: [(m.group(1).strip(), m.group(0)) for m in regex.finditer(t)], "peticao_inicial")

    def representacao(self) -> list[Achado]:
        saida = []
        for nome, texto in self.docs("peticao_inicial"):
            for m in re.finditer(r"(?i)defensoria p[uú]blica", texto):
                saida.append(Achado("Defensoria Pública", nome, _linha_de(texto, m.start())))
                break
            for m in re.finditer(r"(?i)minist[eé]rio p[uú]blico", texto):
                saida.append(Achado("Ministério Público", nome, _linha_de(texto, m.start())))
                break
        return saida

    def advogados(self) -> list[Achado]:
        saida = []
        for nome, texto in self.docs("peticao_inicial", "procuracao"):
            for m in OAB_RE.finditer(texto):
                antes = texto[: m.start()].rstrip(" ,–-\n")
                linha_nome = antes.splitlines()[-1].strip() if antes else ""
                linha_nome = re.sub(r"(?i)^(advogad[oa]|p\.?\s*p\.?)\s*[:\-]?\s*", "", linha_nome)
                saida.append(Achado(f"{linha_nome} | {m.group(0).strip()}", nome, _linha_de(texto, m.start())))
        return saida

    # ---------- clínica ----------
    def cids(self) -> list[Achado]:
        regex = re.compile(r"(?i)\bCID(?:[\s\-]?10)?\s*[:\-]?\s*((?:[A-TV-Z]\d{2}(?:\.\d)?)(?:\s*(?:[,/e]|\+)\s*[A-TV-Z]\d{2}(?:\.\d)?)*)")
        saida = []
        for nome, texto in self.docs(*CLINICOS):
            for m in regex.finditer(texto):
                for codigo in re.findall(r"[A-TV-Z]\d{2}(?:\.\d)?", m.group(1).upper()):
                    saida.append(Achado(codigo, nome, _linha_de(texto, m.start())))
        return saida

    def diagnosticos(self) -> list[Achado]:
        return self._coletar(lambda t: _linhas_rotulo(t, r"diagn[oó]stico(?: principal)?|hip[oó]tese diagn[oó]stica|hd"), *CLINICOS)

    def exames(self) -> list[Achado]:
        saida = self._coletar(lambda t: _secao(t, r"exames(?: complementares)?|exames realizados|propedêutica|propedeutica"), "relatorio_medico", "prontuario")
        for nome, texto in self.docs("laudo"):
            titulo = next((l.strip() for l in texto.splitlines() if l.strip()), nome)
            titulo = re.sub(r"(?i)^exame\s*:\s*", "", titulo)
            conclusao = _linhas_rotulo(texto, r"conclus[aã]o|impress[aã]o(?: diagn[oó]stica)?|resultado|opini[aã]o")
            resumo = titulo + (" — " + conclusao[0][0] if conclusao else "")
            saida.append(Achado(resumo, nome, conclusao[0][1] if conclusao else titulo))
        for a in saida:
            a.valor = re.sub(r"\n\s*\n+", "\n", a.valor).strip()
        return saida

    def tratamentos_previos(self) -> list[Achado]:
        titulos = (r"tratamentos? pr[eé]vios?|tratamentos? anteriores|hist[oó]rico terap[eê]utico|"
                   r"terap[eê]uticas? pr[eé]vias?|medica[cç][oõ]es (?:j[aá] utilizadas|anteriores|pr[eé]vias)")
        saida = self._coletar(lambda t: _secao(t, titulos), *CLINICOS)
        if not saida:
            regex = re.compile(r"(?i)[^.\n]*(?:j[aá] (?:fez|faz) uso|uso pr[eé]vio|refrat[aá]ri|falha terap[eê]utica|sem resposta a)[^.\n]*\.?")
            saida = self._coletar(lambda t: [(m.group(0).strip(), m.group(0)) for m in regex.finditer(t)], *CLINICOS)
        return saida

    def itens_prescritos(self) -> list[ItemPrescrito]:
        itens = []
        cab = re.compile(r"(?im)^[ \t]*(?:\d+[).]\s*)?(medicamento|produto|procedimento|insumo)\s*:\s*(.+)$")
        campos_re = {
            "via": r"via(?: de administra[cç][aã]o)?",
            "posologia": r"posologia|dose|modo de usar|uso",
            "duracao": r"dura[cç][aã]o(?: do tratamento)?|tempo de (?:uso|tratamento)",
            "uso_continuo": r"uso cont[ií]nuo",
            "quantidade": r"quantidade(?: mensal)?",
        }
        for nome, texto in self.docs("receita"):
            cabecalhos = list(cab.finditer(texto))
            for i, m in enumerate(cabecalhos):
                fim = cabecalhos[i + 1].start() if i + 1 < len(cabecalhos) else len(texto)
                bloco = texto[m.start(): fim]
                bloco = re.split(r"\n[ \t]*\n", bloco)[0]
                tipo = m.group(1).lower().replace("insumo", "produto")
                item = ItemPrescrito(tipo, m.group(2).strip(), {}, nome, bloco.strip())
                for campo, rot in campos_re.items():
                    v = _linhas_rotulo(bloco, rot)
                    if v:
                        item.campos[campo] = v[0][0]
                itens.append(item)
        return itens

    def doses_no_relatorio(self, nome_tecnologia: str) -> list[Achado]:
        """Frases do relatório que citam a tecnologia e trazem dose."""
        palavra = normalizar(nome_tecnologia).split()[0] if nome_tecnologia.strip() else ""
        if palavra in ("INSULINA", "TIRAS", "FRALDAS", "FRALDA") and len(normalizar(nome_tecnologia).split()) > 1:
            palavra = normalizar(nome_tecnologia).split()[1]
        saida = []
        if not palavra:
            return saida
        for nome, texto in self.docs("relatorio_medico"):
            for frase in re.split(r"(?<=[.;])\s+|\n", texto):
                if palavra in normalizar(frase) and doses(frase):
                    saida.append(Achado(frase.strip(), nome, frase))
        return saida

    def datas_documento(self, nome: str) -> list[Achado]:
        texto = self.documentos[nome]
        saida = [Achado(d, nome, t) for d, t in _linhas_rotulo(texto, r"data|emitido em|data de emiss[aã]o")]
        linhas = [l for l in texto.splitlines() if l.strip()]
        for linha in linhas[-6:]:
            if parse_data(linha) and not re.search(r"(?i)nasc|dn\b", linha):
                saida.append(Achado(linha.strip(), nome, linha))
        return [a for a in saida if parse_data(a.valor)]

    def crms(self, nome: str) -> list[Achado]:
        texto = self.documentos[nome]
        return [Achado(m.group(0), nome, _linha_de(texto, m.start())) for m in CRM_RE.finditer(texto)]

    def medicos(self) -> list[Achado]:
        regex = re.compile(rf"(?:Dr\.|Dra\.|Doutor|Doutora)[ ]+([{MAIUSC}][\w{MINUSC}.]+(?:[ ]+(?:d[aeo]s?[ ]+)?[{MAIUSC}][\w{MINUSC}.]+)+)")
        return self._coletar(lambda t: [(m.group(1), m.group(0)) for m in regex.finditer(t)])

    def familiares(self) -> list[Achado]:
        return self._coletar(lambda t: _inline_rotulo(t, r"nome da m[aã]e|m[aã]e|pai|respons[aá]vel(?: legal)?"))

    def identificadores(self) -> dict[str, list[Achado]]:
        rotulos = {
            "CPF": r"cpf",
            "RG": r"rg|carteira de identidade",
            "CNS": r"cns|cart[aã]o sus|cart[aã]o nacional de sa[uú]de",
            "TELEFONE": r"telefone|tel\.?|celular|fone|whatsapp",
            "EMAIL": r"e-?mail",
            "ENDERECO": r"endere[cç]o|residente(?: e domiciliad[oa])?(?: na| em| no)?",
            "PRONTUARIO": r"prontu[aá]rio(?: n[º°o.]?)?",
        }
        saida = {}
        for cat, rot in rotulos.items():
            saida[cat] = self._coletar(lambda t, r=rot: _inline_rotulo(t, r))
        return saida

    def texto_relatorio(self) -> str:
        return "\n".join(t for _, t in self.docs("relatorio_medico"))


def _linha_de(texto: str, pos: int) -> str:
    ini = texto.rfind("\n", 0, pos) + 1
    fim = texto.find("\n", pos)
    return texto[ini: fim if fim >= 0 else len(texto)]
