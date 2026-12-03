"""Linha de comando do e-SANT.

    python -m esant demo                 abre a demonstração com os 6 casos fictícios
    python -m esant servidor             abre a tela com os casos da pasta de dados
    python -m esant importar <pasta>     importa um caso (solicitacao.json + documentos/*.txt)
    python -m esant testes               roda os testes automatizados
    python -m esant limpar [--dias 30]   apaga casos emitidos há mais de N dias
"""

from __future__ import annotations

import argparse
import shutil
import sys
import unittest
import webbrowser
from pathlib import Path

from .analise import analisar
from .caso import Repositorio, pasta_padrao

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
EXEMPLOS = RAIZ_PROJETO / "exemplos" / "casos"


def importar_e_preparar(repo: Repositorio, pasta: Path) -> str:
    caso_id = repo.importar(pasta)
    analisar(repo, caso_id)
    caso = repo.carregar(caso_id)
    caso.estado["status"] = "pré-pronta"
    repo.salvar(caso)
    a = analisar(repo, caso_id)
    if a.conflito.ha_conflito:
        repo.registrar(caso_id, {"evento": "ALERTA de conflito de interesse na importação",
                                 "coincidencias": [list(p) for p in a.conflito.coincidencias]})
    return caso_id


def servir(repo: Repositorio, demo: bool, porta: int, abrir: bool) -> None:
    from .web import App, iniciar

    app = App(repo, demo=demo)
    servidor = iniciar(app, porta)
    url = f"http://127.0.0.1:{app.porta}/"
    print(f"e-SANT {'(DEMONSTRAÇÃO, dados fictícios) ' if demo else ''}em {url}")
    print("Feche esta janela (ou Ctrl+C) para encerrar.")
    if abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="esant", description="e-SANT — Sistema de Apoio às Notas Técnicas (Fase 0)")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="demonstração com casos fictícios")
    d.add_argument("--porta", type=int, default=8765)
    d.add_argument("--sem-navegador", action="store_true")
    s = sub.add_parser("servidor", help="tela com os casos da pasta de dados")
    s.add_argument("--porta", type=int, default=8765)
    s.add_argument("--sem-navegador", action="store_true")
    i = sub.add_parser("importar", help="importa um caso")
    i.add_argument("pasta")
    sub.add_parser("testes", help="roda os testes automatizados")
    lmp = sub.add_parser("limpar", help="apaga casos emitidos há mais de N dias")
    lmp.add_argument("--dias", type=int, default=30)
    args = p.parse_args(argv)

    if args.cmd == "demo":
        raiz = pasta_padrao().parent / "demo"
        if raiz.exists():
            shutil.rmtree(raiz)  # a pasta de demonstração só tem dados fictícios
        repo = Repositorio(raiz)
        shutil.copy(EXEMPLOS / "clientes_demo.json", raiz / "clientes_medjust.json")
        for pasta in sorted(x for x in EXEMPLOS.iterdir() if x.is_dir()):
            importar_e_preparar(repo, pasta)
        servir(repo, True, args.porta, not args.sem_navegador)
    elif args.cmd == "servidor":
        servir(Repositorio(), False, args.porta, not args.sem_navegador)
    elif args.cmd == "importar":
        caso_id = importar_e_preparar(Repositorio(), Path(args.pasta))
        print(f"Caso importado: {caso_id}")
    elif args.cmd == "testes":
        suite = unittest.defaultTestLoader.discover(str(RAIZ_PROJETO / "tests"), top_level_dir=str(RAIZ_PROJETO))
        resultado = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if resultado.wasSuccessful() else 1
    elif args.cmd == "limpar":
        apagados = Repositorio().apagar_expirados(args.dias)
        print(f"{len(apagados)} caso(s) apagado(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
