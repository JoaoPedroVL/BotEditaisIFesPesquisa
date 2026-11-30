#!/usr/bin/env python3
"""Exporta editais abertos e elegíveis do banco SQLite para editais.json.

Útil para consumir em sites estáticos (ex.: GitHub Pages) sem depender do
banco direto. O arquivo é gerado a cada execução do GitHub Actions e commitado
de volta no repositório.

Campos incluídos:
    id, orgao, titulo, link, prazo_inscricao, valor, objeto, publico_alvo,
    resumo, principais_requisitos, tipo_edital, data_coleta, data_analise

Critério de inclusão: analisado=1, encerrado=0, ong_pode_participar em
('sim','incerto') e inscricoes_abertas em ('sim','incerto').
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "editais.db"
OUT_PATH = BASE_DIR / "editais.json"


def carregar_banco() -> list[dict[str, Any]]:
    """Lê o SQLite e retorna lista de editais elegíveis."""
    if not DB_PATH.exists():
        print(f"Banco não encontrado: {DB_PATH}")
        return []

    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        """
        SELECT id, orgao, titulo, link, data_coleta, data_analise, resultado_json
        FROM editais
        WHERE analisado = 1 AND encerrado = 0
        ORDER BY data_coleta DESC
        """
    ).fetchall()
    con.close()

    editais: list[dict[str, Any]] = []
    for linha in rows:
        try:
            res = json.loads(linha["resultado_json"] or "{}")
        except (TypeError, ValueError):
            continue

        # Só inclui se ainda está aberto e é potencialmente elegível
        if res.get("ong_pode_participar") not in ("sim", "incerto"):
            continue
        if res.get("inscricoes_abertas") not in ("sim", "incerto"):
            continue

        editais.append(
            {
                "id": linha["id"],
                "orgao": linha["orgao"],
                "titulo": linha["titulo"],
                "link": linha["link"],
                "prazo_inscricao": res.get("prazo_inscricao"),
                "valor": res.get("valor"),
                "objeto": res.get("objeto"),
                "publico_alvo": res.get("publico_alvo"),
                "resumo": res.get("resumo"),
                "principais_requisitos": res.get("principais_requisitos") or [],
                "tipo_edital": res.get("tipo_edital"),
                "data_coleta": linha["data_coleta"],
                "data_analise": linha["data_analise"],
            }
        )

    return editais


def main() -> None:
    editais = carregar_banco()
    payload = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "total": len(editais),
        "editais": editais,
    }

    OUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Gerado {OUT_PATH} com {len(editais)} edital(is).")


if __name__ == "__main__":
    main()
