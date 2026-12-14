from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent / "sql"

CONTRATOS: dict[str, tuple[str, ...]] = {
    "clientes": ("id_cliente", "nome", "idade", "cidade", "renda"),
    "contas": ("id_conta", "id_cliente", "tipo", "saldo"),
    "transacoes": ("id_transacao", "id_conta", "data", "valor", "tipo"),
}


@dataclass(frozen=True)
class Parametros:
    limite_valor_alto: float = 10000.0
    multiplo_renda_alerta: float = 1.0
    taxa_max_rejeicao: float = 0.05

    def como_linhas(self) -> list[tuple[str, float, str]]:
        return [
            ("limite_valor_alto", self.limite_valor_alto,
             "Saída (débito) >= este valor (R$) gera flag_valor_alto"),
            ("multiplo_renda_alerta", self.multiplo_renda_alerta,
             "Saída (débito) >= renda_mensal * este múltiplo gera flag_valor_maior_que_renda"),
            ("taxa_max_rejeicao", self.taxa_max_rejeicao,
             "Fração máxima de linhas rejeitadas por entidade antes de bloquear o build"),
        ]


@dataclass(frozen=True)
class Settings:
    raw_dir: Path = field(default_factory=lambda: Path.cwd() / "data" / "raw")
    build_dir: Path = field(default_factory=lambda: Path.cwd() / "build")
    parametros: Parametros = field(default_factory=Parametros)

    @property
    def db_path(self) -> Path:
        return self.build_dir / "banco_dw.db"

    @property
    def export_dir(self) -> Path:
        return self.build_dir / "exports"

    @property
    def runs_dir(self) -> Path:
        return self.build_dir / "runs"
