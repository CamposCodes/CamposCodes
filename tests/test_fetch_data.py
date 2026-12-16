import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fetch_data import aggregate_languages, compute_metrics  # noqa: E402

TODAY = date(2026, 11, 28)


def run_of(days_back_start, length, count=1):
    """`length` dias seguidos, começando em TODAY - days_back_start e indo para trás."""
    out = []
    for i in range(length):
        d = TODAY - timedelta(days=days_back_start + i)
        out.append({"date": d.isoformat(), "count": count})
    return out


class ComputeMetricsTest(unittest.TestCase):
    def test_lista_vazia(self):
        m = compute_metrics([], TODAY)
        self.assertEqual(m["days"], [])
        self.assertEqual(m["months"], [])
        self.assertEqual(m["streak_current"], 0)
        self.assertEqual(m["streak_longest"], 0)
        self.assertEqual(m["active_days"], 0)
        self.assertEqual(m["busiest"], {"date": None, "count": 0})

    def test_sequencia_atual_com_hoje_zerado(self):
        # Ontem, anteontem e 3 dias antes têm contribuição; hoje é 0.
        days = run_of(1, 3) + run_of(5, 1)
        days.append({"date": TODAY.isoformat(), "count": 0})
        m = compute_metrics(days, TODAY)
        self.assertEqual(m["streak_current"], 3)
        self.assertEqual(m["streak_longest"], 3)

    def test_sequencia_atual_inclui_hoje(self):
        days = run_of(0, 4)  # hoje e 3 dias antes
        m = compute_metrics(days, TODAY)
        self.assertEqual(m["streak_current"], 4)
        self.assertEqual(m["streak_longest"], 4)

    def test_hoje_zerado_e_ontem_zerado_quebra_sequencia(self):
        days = run_of(3, 3)  # só até 3 dias atrás
        days += [{"date": (TODAY - timedelta(days=1)).isoformat(), "count": 0},
                 {"date": TODAY.isoformat(), "count": 0}]
        m = compute_metrics(days, TODAY)
        self.assertEqual(m["streak_current"], 0)
        self.assertEqual(m["streak_longest"], 3)

    def test_maior_sequencia_separada_da_atual(self):
        # Sequência de 5 há muito tempo, depois um buraco, depois 2 recentes.
        old = run_of(100, 5)
        gap = [{"date": (TODAY - timedelta(days=d)).isoformat(), "count": 0}
               for d in range(10, 50)]
        recent = run_of(0, 2)
        m = compute_metrics(old + gap + recent, TODAY)
        self.assertEqual(m["streak_longest"], 5)
        self.assertEqual(m["streak_current"], 2)

    def test_dias_nao_consecutivos_nao_somam_na_sequencia(self):
        days = [
            {"date": "2026-11-20", "count": 2},
            {"date": "2026-11-22", "count": 2},  # pulou o dia 21
            {"date": "2026-11-23", "count": 1},
        ]
        m = compute_metrics(days, TODAY)
        self.assertEqual(m["streak_longest"], 2)
        self.assertEqual(m["active_days"], 3)

    def test_meses_ordenados_e_somados(self):
        days = [
            {"date": "2026-02-10", "count": 4},
            {"date": "2026-01-31", "count": 1},
            {"date": "2026-01-01", "count": 2},
            {"date": "2026-02-01", "count": 0},
        ]
        m = compute_metrics(days, TODAY)
        self.assertEqual(
            m["months"],
            [{"month": "2026-01", "count": 3}, {"month": "2026-02", "count": 4}],
        )
        self.assertEqual([d["date"] for d in m["days"]],
                         ["2026-01-01", "2026-01-31", "2026-02-01", "2026-02-10"])

    def test_busiest_e_active_days(self):
        days = [
            {"date": "2026-11-01", "count": 7},
            {"date": "2026-11-02", "count": 0},
            {"date": "2026-11-03", "count": 7},  # empate: fica o primeiro
            {"date": "2026-11-04", "count": 3},
        ]
        m = compute_metrics(days, TODAY)
        self.assertEqual(m["busiest"], {"date": "2026-11-01", "count": 7})
        self.assertEqual(m["active_days"], 3)

    def test_ignora_dias_futuros_e_limita_a_365(self):
        days = run_of(0, 400)  # 400 dias terminando hoje
        days.append({"date": (TODAY + timedelta(days=3)).isoformat(), "count": 9})
        m = compute_metrics(days, TODAY)
        self.assertEqual(len(m["days"]), 365)
        self.assertEqual(m["days"][-1]["date"], TODAY.isoformat())
        self.assertEqual(m["streak_longest"], 365)
        self.assertEqual(m["busiest"]["count"], 1)


def repo(*languages):
    return {"languages": {"edges": [{"size": size, "node": {"name": name, "color": "#000"}}
                                    for name, size in languages]}}


class AggregateLanguagesTest(unittest.TestCase):
    def test_percentuais_somam_100(self):
        result = aggregate_languages([repo(("A", 1), ("B", 1), ("C", 1))])
        self.assertEqual(sum(item["percent"] for item in result), 100)

    def test_agrupa_excedente_em_other(self):
        result = aggregate_languages([repo(*[(f"L{i}", 10 - i) for i in range(8)])], top=3)
        self.assertEqual([item["name"] for item in result], ["L0", "L1", "L2", "Other"])

    def test_soma_entre_repositorios(self):
        result = aggregate_languages([repo(("Java", 30)), repo(("Java", 30), ("Vue", 40))])
        self.assertEqual(result[0], {"name": "Java", "color": "#000", "percent": 60})

    def test_sem_codigo(self):
        self.assertEqual(aggregate_languages([{"languages": None}, repo()]), [])


if __name__ == "__main__":
    unittest.main()
