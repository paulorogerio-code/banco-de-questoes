"""Banco de questões com gerador de prova e gabarito separado.

Montar prova na mão tem três problemas que eu conheço bem: repetir questão
da prova passada, desequilibrar assunto sem perceber e, o pior, gabarito
vazando junto do arquivo do aluno.

Aqui a questão fica guardada uma vez, com componente, assunto e dificuldade.
A prova é montada com equilíbrio entre assuntos, a prova do aluno sai sem
resposta nenhuma e o gabarito sai em arquivo separado, com comentário.

Uso local, só biblioteca padrão. Questão de prova real não vai para o
GitHub; os exemplos são de estudo.
"""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
from collections import defaultdict
from pathlib import Path


def criar_banco(caminho: Path) -> sqlite3.Connection:
    banco = sqlite3.connect(caminho)
    banco.row_factory = sqlite3.Row
    banco.executescript(
        """
        CREATE TABLE IF NOT EXISTS questao (
            id INTEGER PRIMARY KEY,
            componente TEXT NOT NULL,
            assunto TEXT NOT NULL,
            dificuldade TEXT NOT NULL CHECK (dificuldade IN ('facil', 'media', 'dificil')),
            enunciado TEXT NOT NULL,
            comentario TEXT NOT NULL DEFAULT '',
            UNIQUE (componente, enunciado)
        );
        CREATE TABLE IF NOT EXISTS alternativa (
            id INTEGER PRIMARY KEY,
            questao_id INTEGER NOT NULL REFERENCES questao (id),
            letra TEXT NOT NULL,
            texto TEXT NOT NULL,
            correta INTEGER NOT NULL DEFAULT 0 CHECK (correta IN (0, 1)),
            UNIQUE (questao_id, letra)
        );
        CREATE TABLE IF NOT EXISTS prova (
            id INTEGER PRIMARY KEY,
            titulo TEXT NOT NULL,
            criada_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS prova_questao (
            prova_id INTEGER NOT NULL REFERENCES prova (id),
            questao_id INTEGER NOT NULL REFERENCES questao (id),
            ordem INTEGER NOT NULL,
            PRIMARY KEY (prova_id, questao_id)
        );
        """
    )
    return banco


def importar(banco: sqlite3.Connection, questoes: list[dict]) -> int:
    importadas = 0
    for questao in questoes:
        cursor = banco.execute(
            "INSERT OR IGNORE INTO questao "
            "(componente, assunto, dificuldade, enunciado, comentario) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                questao["componente"],
                questao["assunto"],
                questao["dificuldade"],
                questao["enunciado"],
                questao.get("comentario", ""),
            ),
        )
        if cursor.rowcount == 0:
            continue
        questao_id = cursor.lastrowid
        for indice, texto in enumerate(questao["alternativas"]):
            banco.execute(
                "INSERT INTO alternativa (questao_id, letra, texto, correta) "
                "VALUES (?, ?, ?, ?)",
                (
                    questao_id,
                    chr(ord("A") + indice),
                    texto,
                    1 if indice == questao["correta"] else 0,
                ),
            )
        importadas += 1
    banco.commit()
    return importadas


def escolher_questoes(
    banco: sqlite3.Connection,
    componente: str,
    quantidade: int,
    semente: int = 42,
) -> list[sqlite3.Row]:
    """Escolhe equilibrando assunto: roda pelos assuntos pegando uma de cada."""
    por_assunto: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for linha in banco.execute(
        "SELECT * FROM questao WHERE componente = ? ORDER BY id", (componente,)
    ):
        por_assunto[linha["assunto"]].append(linha)
    if sum(len(lista) for lista in por_assunto.values()) < quantidade:
        raise ValueError("Questões insuficientes no banco para esse componente.")

    sorteio = random.Random(semente)
    for lista in por_assunto.values():
        sorteio.shuffle(lista)

    escolhidas: list[sqlite3.Row] = []
    assuntos = sorted(por_assunto)
    while len(escolhidas) < quantidade:
        for assunto in assuntos:
            if por_assunto[assunto] and len(escolhidas) < quantidade:
                escolhidas.append(por_assunto[assunto].pop())
    return escolhidas


def alternativas(banco: sqlite3.Connection, questao_id: int) -> list[sqlite3.Row]:
    return list(
        banco.execute(
            "SELECT * FROM alternativa WHERE questao_id = ? ORDER BY letra",
            (questao_id,),
        )
    )


def gerar_prova(
    banco: sqlite3.Connection, titulo: str, componente: str, quantidade: int
) -> tuple[str, str]:
    questoes = escolher_questoes(banco, componente, quantidade)
    cursor = banco.execute("INSERT INTO prova (titulo) VALUES (?)", (titulo,))
    prova_id = cursor.lastrowid
    for ordem, questao in enumerate(questoes, start=1):
        banco.execute(
            "INSERT INTO prova_questao (prova_id, questao_id, ordem) VALUES (?, ?, ?)",
            (prova_id, questao["id"], ordem),
        )
    banco.commit()

    prova = [f"# {titulo}", "", f"Componente: {componente}", ""]
    gabarito = [f"# Gabarito — {titulo}", "", "Arquivo do professor. Não entregar ao aluno.", ""]
    for ordem, questao in enumerate(questoes, start=1):
        prova.append(f"**{ordem}.** {questao['enunciado']}")
        prova.append("")
        for alternativa in alternativas(banco, questao["id"]):
            prova.append(f"- {alternativa['letra']}) {alternativa['texto']}")
            if alternativa["correta"]:
                gabarito.append(
                    f"{ordem}. {alternativa['letra']}) {alternativa['texto']}"
                    + (f" — {questao['comentario']}" if questao["comentario"] else "")
                )
        prova.append("")
    return "\n".join(prova) + "\n", "\n".join(gabarito) + "\n"


def estatisticas(banco: sqlite3.Connection) -> list[str]:
    linhas = []
    for linha in banco.execute(
        "SELECT componente, assunto, dificuldade, COUNT(*) AS total FROM questao "
        "GROUP BY componente, assunto, dificuldade ORDER BY componente, assunto"
    ):
        linhas.append(
            f"{linha['componente']} · {linha['assunto']} · "
            f"{linha['dificuldade']}: {linha['total']}"
        )
    return linhas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--banco", type=Path, default=Path("questoes.db"))
    sub = parser.add_subparsers(dest="comando", required=True)

    importar_parser = sub.add_parser("importar", help="Importa questões de um JSON")
    importar_parser.add_argument("arquivo", type=Path)

    prova_parser = sub.add_parser("prova", help="Gera prova e gabarito separados")
    prova_parser.add_argument("--titulo", required=True)
    prova_parser.add_argument("--componente", required=True)
    prova_parser.add_argument("--quantidade", type=int, default=10)
    prova_parser.add_argument("--saida", type=Path, default=Path("prova"))

    sub.add_parser("estatisticas", help="Mostra o tamanho do banco por assunto")

    argumentos = parser.parse_args()
    banco = criar_banco(argumentos.banco)

    if argumentos.comando == "importar":
        questoes = json.loads(argumentos.arquivo.read_text(encoding="utf-8"))
        print(f"Questões importadas: {importar(banco, questoes)}")
    elif argumentos.comando == "prova":
        prova, gabarito = gerar_prova(
            banco, argumentos.titulo, argumentos.componente, argumentos.quantidade
        )
        argumentos.saida.with_suffix(".md").write_text(prova, encoding="utf-8")
        Path(str(argumentos.saida) + "-gabarito.md").write_text(
            gabarito, encoding="utf-8"
        )
        print(f"Prova em {argumentos.saida}.md e gabarito em arquivo separado.")
    else:
        print("\n".join(estatisticas(banco)) or "Banco vazio.")


if __name__ == "__main__":
    main()
