"""M6 — Telas locais (painel do dia, revisão da nota, pacote para IA, auditoria).

Servidor HTTP da biblioteca padrão, ouvindo só em 127.0.0.1. Proteções:
- recusa requisições cujo cabeçalho Host não seja o próprio endereço local
  (evita "DNS rebinding");
- todo POST exige um token secreto gerado a cada execução (evita que um
  site aberto no navegador dispare ações aqui);
- páginas sem cache e sem incorporação em outros sites.

O botão "Levar ao e-NatJus" é bloqueado no servidor (HTTP 409) sempre que
houver vermelho no semáforo; na Fase 0 ele não acessa o e-NatJus.
"""

from __future__ import annotations

import html
import re
import secrets
import threading
import urllib.parse
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .analise import AMARELO, CINZA, VERDE, VERMELHO, Analise, Campo, analisar
from .caso import ID_RE, Repositorio, agora
from .documentos import NOMES_TIPO, tipo_documento
from .envio_ia import preparar_envio_ia
from .protecao import VazamentoBloqueado

E = html.escape
ROTULO_STATUS = {VERDE: "Conferido", AMARELO: "Revisar", VERMELHO: "Bloqueio crítico", CINZA: "Não informado"}

LOGO = Path(__file__).parent / "static" / "logo-esant.webp"

CSS = """
:root{--bg:#f5f6f8;--card:#fff;--tx:#1d2330;--mut:#5d6575;--ln:#e2e5ea;--pri:#1f4e8c;--pri2:#163b6b;
--verde:#1f8a4c;--amarelo:#b7791f;--vermelho:#c0392b;--cinza:#8a8f98;--vbg:#fdecea;--abg:#fff6e5;--gbg:#e9f6ef}
@media (prefers-color-scheme:dark){:root{--bg:#14171c;--card:#1d2128;--tx:#e6e8ec;--mut:#9aa2b1;--ln:#2e343e;--pri:#6ea0e6;--pri2:#8fb6ee;
--vbg:#3a1f1c;--abg:#3a3020;--gbg:#1c3327}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--pri)}header.top{background:var(--card);border-bottom:1px solid var(--ln);padding:10px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.marca{font-weight:700;font-size:18px;color:var(--pri);display:flex;align-items:center;gap:6px}.logo{display:block;height:64px;width:auto;background:#fff;border-radius:8px;padding:2px 6px}.marca small{font-weight:400;color:var(--mut);font-size:13px;margin-left:6px}
.aviso{margin-left:auto;font-size:13px;font-weight:600;color:var(--vermelho);border:1px solid var(--vermelho);border-radius:6px;padding:3px 10px}
.demo{background:#7a3db8;color:#fff;border-radius:6px;padding:3px 10px;font-size:12px;font-weight:700}
main{max-width:1180px;margin:0 auto;padding:20px}
.card{background:var(--card);border:1px solid var(--ln);border-radius:10px;padding:16px 18px;margin-bottom:16px}
h1{font-size:22px;margin:0 0 12px}h2{font-size:17px;margin:0 0 10px}h3{font-size:15px;margin:14px 0 6px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
.contadores{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px}.cont{background:var(--card);border:1px solid var(--ln);border-radius:10px;padding:12px 18px;min-width:150px}
.cont b{display:block;font-size:26px}.cont span{color:var(--mut);font-size:13px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--ln);vertical-align:top}th{font-size:12px;color:var(--mut);text-transform:uppercase}
.pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12px;font-weight:600;white-space:nowrap}
.p-verde{background:var(--gbg);color:var(--verde)}.p-amarelo{background:var(--abg);color:var(--amarelo)}.p-vermelho{background:var(--vbg);color:var(--vermelho)}.p-cinza{background:var(--ln);color:var(--mut)}
.dot{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:7px;flex:none;margin-top:5px}
.d-verde{background:var(--verde)}.d-amarelo{background:var(--amarelo)}.d-vermelho{background:var(--vermelho)}.d-cinza{background:var(--cinza)}
.fixo{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:2px solid var(--pri);padding:10px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
.fixo .id{font-weight:700}.fixo .pend{margin-left:auto}
.resumo li{display:flex;list-style:none;margin:3px 0}.resumo{padding:0;margin:0}
.bloq{background:var(--vbg);border-color:var(--vermelho)}.bloq h2{color:var(--vermelho)}
.campo{display:grid;grid-template-columns:18px 1fr;gap:4px 8px;padding:10px 0;border-bottom:1px solid var(--ln)}
.campo:last-child{border-bottom:none}.rot{font-weight:600}.rot .ob{color:var(--vermelho)}
.val{white-space:pre-wrap;background:var(--bg);border-radius:6px;padding:6px 9px;margin-top:4px;min-height:1.5em}
.val.vazio{color:var(--mut);font-style:italic}.obs{font-size:13px;color:var(--mut);margin-top:3px}
.campo.c-vermelho .obs{color:var(--vermelho);font-weight:600}.campo.c-amarelo .obs{color:var(--amarelo)}
details{margin-top:4px;font-size:13px}summary{cursor:pointer;color:var(--pri)}
.fonte{border-left:3px solid var(--ln);padding:3px 9px;margin:4px 0;white-space:pre-wrap;color:var(--mut)}.fonte b{color:var(--tx)}
textarea,input[type=text]{width:100%;font:inherit;padding:6px 8px;border:1px solid var(--ln);border-radius:6px;background:var(--card);color:var(--tx)}
button,.btn{font:inherit;font-weight:600;border:1px solid var(--pri);background:var(--pri);color:#fff;border-radius:7px;padding:7px 14px;cursor:pointer;text-decoration:none;display:inline-block}
button.sec,.btn.sec{background:transparent;color:var(--pri)}button:disabled{background:var(--cinza);border-color:var(--cinza);cursor:not-allowed;opacity:.8}
.abas{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 10px}.aba{border:1px solid var(--ln);border-radius:7px 7px 0 0;padding:6px 14px;cursor:pointer;background:var(--bg);font-weight:600}
.aba.ativa{background:var(--pri);color:#fff;border-color:var(--pri)}.painel-aba{display:none}.painel-aba.ativa{display:block}
.acoes{position:sticky;bottom:0;background:var(--card);border-top:1px solid var(--ln);padding:12px 20px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:5}
.acoes .nota{font-size:13px;color:var(--mut)}pre.pacote{white-space:pre-wrap;background:var(--bg);padding:14px;border-radius:8px;font-size:13.5px}
.grid2{display:grid;grid-template-columns:2fr 1fr;gap:16px}@media (max-width:900px){.grid2{grid-template-columns:1fr}}
.mut{color:var(--mut)}.small{font-size:13px}
"""

JS = """
document.querySelectorAll('[data-aba]').forEach(function(b){b.addEventListener('click',function(){
var g=b.getAttribute('data-grupo');document.querySelectorAll('[data-grupo="'+g+'"]').forEach(function(x){x.classList.remove('ativa')});
document.querySelectorAll('[data-painel-grupo="'+g+'"]').forEach(function(x){x.classList.remove('ativa')});
b.classList.add('ativa');document.getElementById(b.getAttribute('data-aba')).classList.add('ativa');});});
document.querySelectorAll('[data-copiar]').forEach(function(b){b.addEventListener('click',function(){
var t=document.getElementById(b.getAttribute('data-copiar'));t.select();document.execCommand('copy');b.textContent='Copiado';});});
"""


def _pill(status: str, texto: str | None = None) -> str:
    return f'<span class="pill p-{status}">{E(texto or ROTULO_STATUS[status])}</span>'


def _data_br(iso: str) -> str:
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return iso or "—"


class App:
    def __init__(self, repo: Repositorio, demo: bool = False):
        self.repo = repo
        self.demo = demo
        self.token = secrets.token_urlsafe(24)
        self.porta = 0

    # ------------------------------------------------------------ layout
    def pagina(self, titulo: str, corpo: str, fixo: str = "", rodape: str = "") -> str:
        demo = '<span class="demo">DEMONSTRAÇÃO — DADOS FICTÍCIOS</span>' if self.demo else ""
        return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(titulo)} · e-SANT</title>
<style>{CSS}</style></head><body>
<header class="top"><a class="marca" href="/" style="text-decoration:none"><img class="logo" src="/static/logo-esant.webp" alt="e-SANT — MEDJUST" width="194" height="64"><small>Sistema de Apoio às Notas Técnicas · v{__version__}</small></a>
{demo}<span class="aviso">Emissão sempre realizada pelo médico</span></header>
{fixo}<main>{corpo}</main>{rodape}<script>{JS}</script></body></html>"""

    def form(self, acao: str, conteudo: str, extra: str = "") -> str:
        return (f'<form method="post" action="{E(acao)}" {extra}>'
                f'<input type="hidden" name="token" value="{E(self.token)}">{conteudo}</form>')

    # ------------------------------------------------------------ painel
    def painel(self) -> str:
        linhas, cont = [], {"nova": 0, "pré-pronta": 0, "revisada": 0, "emitida": 0, "juntada": 0}
        for caso_id in self.repo.ids():
            try:
                a = analisar(self.repo, caso_id)
            except Exception as exc:  # caso ilegível não derruba o painel
                linhas.append((date.max, f'<tr><td colspan="7">Caso {E(caso_id)} ilegível: {E(str(exc))}</td></tr>'))
                continue
            c = a.caso
            cont[c.status] = cont.get(c.status, 0) + 1
            s = c.solicitacao
            k = a.contagem()
            try:
                prazo = date.fromisoformat(s.get("prazo", ""))
                dias = (prazo - date.today()).days
                prazo_txt = f"{prazo:%d/%m/%Y}<div class='small mut'>{'vencido' if dias < 0 else f'{dias} dia(s)'}</div>"
            except ValueError:
                prazo, prazo_txt = date.max, "—"
            sem = []
            if k["bloqueios"]:
                sem.append(_pill(VERMELHO, f"{k['bloqueios']} bloqueio(s)"))
            sem.append(_pill(AMARELO, f"{k[AMARELO]} a revisar") if k[AMARELO] else _pill(VERDE, "sem pendências"))
            if a.conflito.ha_conflito:
                sem.append(_pill(VERMELHO if a.conflito.bloqueia else AMARELO, "conflito de interesse"))
            crit = sum(1 for l in a.lacunas if l.critica)
            if crit:
                sem.append(_pill(AMARELO, f"{crit} lacuna(s) crítica(s)"))
            tecs = "<br>".join(E(t.get("descricao", "")) for t in s.get("tecnologias", []))
            urg = _pill(VERMELHO, "Urgente") if s.get("urgente") else '<span class="mut">Não</span>'
            linhas.append((prazo, f"""<tr><td><a href="/caso/{c.id}"><b>NT {E(s.get('nt_numero', '?'))}</b></a></td>
<td>{E(s.get('paciente', {}).get('nome', ''))}</td><td>{tecs}</td><td>{prazo_txt}</td><td>{urg}</td>
<td>{E(c.status)}</td><td>{' '.join(sem)}</td></tr>"""))
        linhas.sort(key=lambda x: x[0])
        corpo_tabela = "".join(l for _, l in linhas) or '<tr><td colspan="7" class="mut">Nenhuma nota técnica importada.</td></tr>'
        corpo = f"""<h1>Painel do dia</h1>
<div class="contadores"><div class="cont"><b>{cont.get('nova', 0)}</b><span>aguardando análise</span></div>
<div class="cont"><b>{cont.get('pré-pronta', 0)}</b><span>pré-prontas</span></div>
<div class="cont"><b>{cont.get('revisada', 0)}</b><span>revisadas</span></div>
<div class="cont"><b>{cont.get('emitida', 0) + cont.get('juntada', 0)}</b><span>emitidas / juntadas</span></div></div>
<div class="card"><table><thead><tr><th>Nota</th><th>Paciente</th><th>Tecnologia</th><th>Prazo</th><th>Urgência</th><th>Situação</th><th>Semáforo</th></tr></thead>
<tbody>{corpo_tabela}</tbody></table></div>
<p class="small mut">Fase 0: protótipo local. A captura no e-NatJus (M1) chega na Fase 2; por ora os casos são importados de arquivos.
Dados guardados cifrados em <code>{E(str(self.repo.raiz))}</code>.</p>"""
        return self.pagina("Painel", corpo)

    # ------------------------------------------------------------ revisão
    def campo_html(self, caso_id: str, c: Campo) -> str:
        valor = f'<div class="val">{E(c.valor)}</div>' if c.valor else '<div class="val vazio">não informado</div>'
        fontes = "".join(f'<div class="fonte"><b>{E(f.get("documento", ""))}</b>\n{E(f.get("trecho", ""))}</div>' for f in c.fontes)
        det_fontes = f"<details><summary>Fonte ({len(c.fontes)})</summary>{fontes}</details>" if c.fontes else ""
        link = (f' · <a href="{E(c.link[1])}" target="_blank" rel="noopener noreferrer">{E(c.link[0])}</a>'
                if c.link and c.link[1] else (f" · {E(c.link[0])}" if c.link else ""))
        corrigir = self.form(
            f"/caso/{caso_id}/corrigir",
            f'<input type="hidden" name="chave" value="{E(c.chave)}">'
            f'<label class="small">Valor correto<textarea name="valor" rows="2">{E(c.valor)}</textarea></label>'
            f'<label class="small">Nota (opcional: de onde veio a correção)<input type="text" name="nota"></label>'
            f'<div style="margin-top:6px"><button type="submit">Salvar correção</button></div>',
        )
        desfazer = ""
        if c.corrigido:
            desfazer = self.form(f"/caso/{caso_id}/desfazer",
                                 f'<input type="hidden" name="chave" value="{E(c.chave)}"><button class="sec" type="submit">Desfazer correção</button>',
                                 'style="display:inline"')
        ob = ' <span class="ob" title="obrigatório">*</span>' if c.obrigatorio else ""
        return f"""<div class="campo c-{c.status}"><span class="dot d-{c.status}" title="{E(ROTULO_STATUS[c.status])}"></span>
<div><div class="rot">{E(c.rotulo)}{ob} {_pill(c.status)}</div>{valor}
<div class="obs">{E(c.obs)}{link}</div>{det_fontes}
<details><summary>Corrigir ou confirmar</summary>{corrigir}</details>{desfazer}</div></div>"""

    def revisao(self, caso_id: str, mensagem: str = "") -> str:
        a = analisar(self.repo, caso_id)
        c, s = a.caso, a.caso.solicitacao
        k = a.contagem()
        nome = s.get("paciente", {}).get("nome", "?")
        fixo = f"""<div class="fixo"><span class="id">Paciente {E(nome)} — Processo nº {E(s.get('processo', {}).get('numero', '?'))} — NT nº {E(s.get('nt_numero', '?'))}</span>
<span class="pend">{_pill(VERMELHO, f"{k['bloqueios']} bloqueio(s)") if k['bloqueios'] else ''} {_pill(AMARELO, f"{k['pendencias']} pendência(s)") if k['pendencias'] else _pill(VERDE, 'sem pendências')}</span></div>"""
        partes = []
        if mensagem:
            partes.append(f'<div class="card" style="border-color:var(--pri)">{mensagem}</div>')
        resumo = "".join(f'<li><span class="dot d-{st}"></span><span>{E(fr)}</span></li>' for st, fr in a.resumo)
        partes.append(f'<div class="card"><h2>Resumo do semáforo</h2><ul class="resumo">{resumo}</ul>'
                      f'<p class="small mut" style="margin-bottom:0">Prazo: {_data_br(s.get("prazo", ""))} · Urgente: {"Sim" if s.get("urgente") else "Não"} · Situação: {E(c.status)}'
                      f' · Requerido: {E(s.get("requerido", "—"))}</p></div>')
        if a.bloqueios:
            itens = "".join(f"<li>{E(b)}</li>" for b in a.bloqueios)
            partes.append(f'<div class="card bloq"><h2>Bloqueios críticos — corrija antes de levar ao e-NatJus</h2><ul>{itens}</ul></div>')
        if a.conflito.ha_conflito:
            pares = "".join(f"<li>Requerido «{E(r)}» × cliente MEDJUST «{E(cl)}»</li>" for r, cl in a.conflito.coincidencias)
            if a.conflito.bloqueia:
                form = self.form(f"/caso/{caso_id}/conflito",
                                 '<label class="small">Sua avaliação de impedimento/suspeição (obrigatória para liberar):'
                                 '<textarea name="justificativa" rows="3" required></textarea></label>'
                                 '<div style="margin-top:6px"><button type="submit">Registrar avaliação</button></div>')
            else:
                av = a.conflito.avaliacao or {}
                form = f'<p><b>Avaliação registrada em {E(av.get("quando", ""))}:</b> {E(av.get("justificativa", ""))}</p>'
            partes.append(f'<div class="card {"bloq" if a.conflito.bloqueia else ""}"><h2>Conflito de interesse</h2><ul>{pares}</ul>'
                          f'<p class="small">Tirar o nome da empresa da nota não resolve um eventual impedimento (CPC, art. 148, que alcança os auxiliares da justiça). '
                          f'Se houver impedimento ou suspeição, não elabore a nota.</p>{form}</div>')

        def grupos_html(grupos) -> str:
            return "".join(f"<h3>{E(g.titulo)}</h3>" + "".join(self.campo_html(caso_id, cp) for cp in g.campos) for g in grupos)

        form_html = grupos_html(a.comuns)
        if a.tecnologias:
            botoes = "".join(f'<span class="aba{" ativa" if i == 0 else ""}" data-aba="aba{i}" data-grupo="tec">{E(t.rotulo)} · {E(t.tipo)}</span>'
                             for i, t in enumerate(a.tecnologias))
            paineis = "".join(f'<div class="painel-aba{" ativa" if i == 0 else ""}" id="aba{i}" data-painel-grupo="tec">'
                              f'<p class="mut small">{E(t.descricao)}</p>{grupos_html(t.grupos)}</div>' for i, t in enumerate(a.tecnologias))
            form_html += f'<h3>Tecnologias ({len(a.tecnologias)})</h3><div class="abas">{botoes}</div>{paineis}'
        form_html += grupos_html(a.final)
        partes_form = f'<div class="card"><h2>Formulário — na ordem do e-NatJus</h2>{form_html}</div>'

        lac = ""
        if a.lacunas:
            linhas = "".join(f"<tr><td>{_pill(AMARELO if l.critica else CINZA, 'crítica' if l.critica else 'menor')}</td><td><b>{E(l.o_que_falta)}</b>"
                             f"<div class='small mut'>{E(l.por_que_importa)}</div></td><td class='small'>{E(l.de_onde)}</td></tr>" for l in a.lacunas)
            devol = (f'<p><b>Sugestão:</b> considerar a devolução à serventia — motivo «{E(a.sugestao_devolucao)}».</p>'
                     if a.sugestao_devolucao else "")
            lac = f"""<div class="card"><h2>Lacunas de informação médica (M10)</h2>
<table><thead><tr><th></th><th>O que falta / por que importa</th><th>De onde deveria vir</th></tr></thead><tbody>{linhas}</tbody></table>
{devol}<h3>Rascunho do pedido de complementação</h3><textarea id="pedido" rows="9" readonly>{E(a.pedido_complementacao)}</textarea>
<div style="margin-top:6px"><button class="sec" type="button" data-copiar="pedido">Copiar texto</button></div></div>"""
        else:
            lac = '<div class="card"><h2>Lacunas de informação médica (M10)</h2><p class="mut">Nenhuma lacuna detectada.</p></div>'

        docs = "".join(f"<details><summary>{E(NOMES_TIPO.get(tipo_documento(n), n))} — {E(n)}</summary><pre class='pacote'>{E(t)}</pre></details>"
                       for n, t in c.documentos.items())
        lateral = f"""<div class="card"><h2>Documentos do caso</h2>{docs}</div>
<div class="card"><h2>Proteção de dados</h2><p class="small">Veja exatamente o que seria enviado à IA: só documentos clínicos,
pseudonimizados e generalizados, e verificados pela guarda de saída. Na Fase 0 nada é enviado.</p>
<a class="btn sec" href="/caso/{caso_id}/ia">Ver pacote para IA</a> <a class="btn sec" href="/caso/{caso_id}/auditoria">Log de auditoria</a></div>
<div class="card"><h2>Comparativo (M4)</h2><p class="small mut">Uso interno, previsto para a Fase 3. Nunca entra na nota.</p></div>"""

        corpo = "".join(partes) + f'<div class="grid2"><div>{partes_form}{lac}</div><div>{lateral}</div></div>'
        pode = a.pode_levar
        titulo_botao = "" if pode else ' title="Há bloqueio crítico (vermelho). Corrija antes."'
        rodape = f"""<div class="acoes">
{self.form(f"/caso/{caso_id}/levar", f'<button type="submit" {"disabled" if not pode else ""}{titulo_botao} id="levar">Levar ao e-NatJus</button>', 'style="display:inline"')}
{self.form(f"/caso/{caso_id}/revisada", '<button class="sec" type="submit">Marcar como revisada</button>', 'style="display:inline"')}
<span class="nota">{'Bloqueado: há vermelho no semáforo.' if not pode else 'Fase 0: o botão não acessa o e-NatJus.'}
O programa nunca clica em «Realizar emissão» nem em «Peticionar».</span></div>"""
        return self.pagina(f"NT {s.get('nt_numero', '')}", corpo, fixo, rodape)

    def pacote_ia(self, caso_id: str) -> str:
        caso = self.repo.carregar(caso_id)
        voltar = f'<p><a href="/caso/{caso_id}">← Voltar à revisão</a></p>'
        try:
            p = preparar_envio_ia(self.repo, caso_id, "pré-visualização na tela (Fase 0: nada é enviado)")
            corpo = f"""{voltar}<h1>Pacote para IA — NT {E(caso.solicitacao.get('nt_numero', ''))}</h1>
<div class="card"><p>{_pill(VERDE, 'Guarda de saída: aprovado')} Nenhum identificador encontrado no texto final.</p>
<p class="small">Incluídos (clínicos): {E(', '.join(p.documentos_incluidos))}<br>Excluídos (minimização): {E(', '.join(p.documentos_excluidos) or '—')}<br>
SHA-256: <code>{E(p.sha256)}</code></p>
<p class="small mut">A tabela de códigos ([PACIENTE_01] etc.) fica só neste computador, cifrada. Na Fase 0 este texto não é enviado a nenhum lugar.</p></div>
<div class="card"><pre class="pacote">{E(p.texto)}</pre></div>"""
        except VazamentoBloqueado as exc:
            itens = "".join(f"<li>{E(x)}</li>" for x in exc.achados)
            corpo = f"""{voltar}<div class="card bloq"><h2>Envio BLOQUEADO pela guarda de saída</h2>
<p>O texto ainda contém dado identificável. Nada seria enviado:</p><ul>{itens}</ul></div>"""
        return self.pagina("Pacote para IA", corpo)

    def auditoria(self, caso_id: str) -> str:
        regs = self.repo.auditoria(caso_id)
        linhas = []
        for r in reversed(regs):
            detalhe = {k: v for k, v in r.items() if k not in ("quando", "caso", "evento", "conteudo_pseudonimizado")}
            extra = (f"<details><summary>Conteúdo pseudonimizado</summary><pre class='pacote'>{E(r['conteudo_pseudonimizado'])}</pre></details>"
                     if r.get("conteudo_pseudonimizado") else "")
            linhas.append(f"<tr><td class='small'>{E(r.get('quando', ''))}</td><td><b>{E(r.get('evento', ''))}</b>"
                          f"<div class='small mut'>{E(str(detalhe)) if detalhe else ''}</div>{extra}</td></tr>")
        corpo = (f'<p><a href="/caso/{caso_id}">← Voltar à revisão</a></p><h1>Log de auditoria</h1>'
                 f'<div class="card"><table><tbody>{"".join(linhas)}</tbody></table></div>')
        return self.pagina("Auditoria", corpo)

    # ------------------------------------------------------------ ações
    def corrigir(self, caso_id: str, chave: str, valor: str, nota: str) -> None:
        caso = self.repo.carregar(caso_id)
        caso.estado.setdefault("correcoes", {})[chave] = {"valor": valor.strip(), "nota": nota.strip(), "quando": agora()}
        self.repo.salvar(caso)
        self.repo.registrar(caso_id, {"evento": "correção do médico", "campo": chave})

    def desfazer(self, caso_id: str, chave: str) -> None:
        caso = self.repo.carregar(caso_id)
        caso.estado.get("correcoes", {}).pop(chave, None)
        self.repo.salvar(caso)
        self.repo.registrar(caso_id, {"evento": "correção desfeita", "campo": chave})

    def avaliar_conflito(self, caso_id: str, justificativa: str) -> None:
        caso = self.repo.carregar(caso_id)
        caso.estado["avaliacao_conflito"] = {"justificativa": justificativa.strip(), "quando": agora()}
        self.repo.salvar(caso)
        self.repo.registrar(caso_id, {"evento": "avaliação de conflito de interesse registrada"})

    def marcar_revisada(self, caso_id: str) -> None:
        caso = self.repo.carregar(caso_id)
        caso.estado["status"] = "revisada"
        caso.estado["revisada_em"] = agora()
        self.repo.salvar(caso)
        self.repo.registrar(caso_id, {"evento": "marcada como revisada"})

    def levar(self, caso_id: str) -> tuple[int, str]:
        a = analisar(self.repo, caso_id)
        if not a.pode_levar:
            self.repo.registrar(caso_id, {"evento": "«Levar ao e-NatJus» recusado (bloqueio crítico)", "bloqueios": a.bloqueios})
            itens = "".join(f"<li>{E(b)}</li>" for b in a.bloqueios)
            return 409, self.pagina("Bloqueado", f'<div class="card bloq"><h2>«Levar ao e-NatJus» bloqueado</h2><ul>{itens}</ul>'
                                                 f'<p><a href="/caso/{caso_id}">← Voltar à revisão</a></p></div>')
        self.repo.registrar(caso_id, {"evento": "«Levar ao e-NatJus» acionado (Fase 0: sem integração; nada enviado)"})
        return 200, self.pagina("Fase 2", f"""<div class="card"><h2>Sem bloqueios críticos</h2>
<p>A integração com o e-NatJus (preencher o formulário e parar na tela de emissão) chega na <b>Fase 2</b>.
Nada foi enviado. A emissão continuará sempre com o médico, na tela oficial.</p>
<p><a href="/caso/{caso_id}">← Voltar à revisão</a></p></div>""")


def criar_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "e-SANT"
        sys_version = ""

        def log_message(self, fmt, *args):  # não registra URLs nem dados no console
            pass

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").lower()
            return host in (f"127.0.0.1:{app.porta}", f"localhost:{app.porta}")

        def _enviar(self, codigo: int, corpo: str | bytes, tipo: str = "text/html; charset=utf-8", extra: dict | None = None):
            dados = corpo if isinstance(corpo, bytes) else corpo.encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(dados)

        def _redir(self, destino: str):
            self.send_response(303)
            self.send_header("Location", destino)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _rota(self):
            caminho = urllib.parse.urlparse(self.path).path
            m = re.fullmatch(r"/caso/(C-[0-9a-f]{12})(?:/(\w+))?", caminho)
            return caminho, (m.group(1), m.group(2) or "") if m else (None, None)

        def do_GET(self):
            if not self._host_ok():
                return self._enviar(403, "Acesso permitido só pelo endereço local.", "text/plain; charset=utf-8")
            caminho, (caso_id, acao) = self._rota()
            try:
                if caminho == "/":
                    return self._enviar(200, app.painel())
                if caminho == "/static/logo-esant.webp":
                    return self._enviar(200, LOGO.read_bytes(), "image/webp")
                if caso_id and caso_id in app.repo.ids():
                    if acao == "":
                        return self._enviar(200, app.revisao(caso_id))
                    if acao == "ia":
                        return self._enviar(200, app.pacote_ia(caso_id))
                    if acao == "auditoria":
                        return self._enviar(200, app.auditoria(caso_id))
                return self._enviar(404, app.pagina("Não encontrado", "<h1>Página não encontrada</h1>"))
            except Exception as exc:
                return self._enviar(500, app.pagina("Erro", f"<div class='card bloq'><h2>Erro</h2><pre>{E(repr(exc))}</pre></div>"))

        def do_POST(self):
            if not self._host_ok():
                return self._enviar(403, "Acesso permitido só pelo endereço local.", "text/plain; charset=utf-8")
            tamanho = min(int(self.headers.get("Content-Length") or 0), 200_000)
            dados = urllib.parse.parse_qs(self.rfile.read(tamanho).decode("utf-8"), keep_blank_values=True)
            campo = lambda n: (dados.get(n) or [""])[0]
            if not secrets.compare_digest(campo("token"), app.token):
                return self._enviar(403, "Token inválido. Recarregue a página.", "text/plain; charset=utf-8")
            caminho, (caso_id, acao) = self._rota()
            if not caso_id or caso_id not in app.repo.ids():
                return self._enviar(404, "Caso não encontrado.", "text/plain; charset=utf-8")
            if acao == "corrigir" and campo("chave"):
                app.corrigir(caso_id, campo("chave"), campo("valor"), campo("nota"))
            elif acao == "desfazer" and campo("chave"):
                app.desfazer(caso_id, campo("chave"))
            elif acao == "conflito" and campo("justificativa").strip():
                app.avaliar_conflito(caso_id, campo("justificativa"))
            elif acao == "revisada":
                app.marcar_revisada(caso_id)
            elif acao == "levar":
                codigo, pagina = app.levar(caso_id)
                return self._enviar(codigo, pagina)
            else:
                return self._enviar(400, "Ação inválida.", "text/plain; charset=utf-8")
            return self._redir(f"/caso/{caso_id}")

    return Handler


def iniciar(app: App, porta: int = 8765, em_thread: bool = False) -> ThreadingHTTPServer:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), criar_handler(app))
    app.porta = servidor.server_address[1]
    if em_thread:
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor
