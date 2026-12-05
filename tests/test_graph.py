import unittest
from decimal import Decimal

from belief_revision.logic import And, Implies, Not, Var
from belief_revision.graph import degree_centrality_costs, shared_varibale_graph

class SharedVariableGraphTests(unittest.TestCase):
    def test_edges_connect_exactly_formula_pairs_with_shared_variables(self):
        p, q, r = Var("p") , Var("q") , Var("r")
        formulas = (p, Implies(p,q), Not(q), r)
        graph = shared_varibale_graph(formulas)
        self.assertEqual(
            {(str(a),str(b)) for a, b in graph.edges},
            {("p", "(p → q)"), ("(p → q)", "¬(q)")}
        )

    def test_normalized_centrality_isbetween_zero_and_one(self):
        p, q = Var("p") , Var("q")
        graph = shared_varibale_graph((p, Implies(p, q), Not(q)))
        self.assertEqual(graph.degree_centralities()[Implies(p,q)], 1.0)
        self.assertTrue(all(0.0 <= x <= 1.0 for x in graph.degree_centralities().values()))

    def test_zero_lambda_is_exactly_niform(self):
        p, q = Var("p") , Var("q")
        costs = degree_centrality_costs((p, Implies(p,q), Not(q)), 0)
        self.assertEqual(set(costs.values()),{Decimal("1.0")})

    def test_higher_degree_means_higher_deletion_cost(self):
        p, q, r = Var("p") , Var("q"), Var("r")
        base = (p, Implies(p,q), Not(q), And(p,r))
        costs = degree_centrality_costs(base, 2)
        self.assertGreater(costs[p],costs[Not(q)])


    def test_bad_lambda_is_rejected(self):
        with self.assertRaises(ValueError):
            degree_centrality_costs((Var("p"),),-1)


if __name__ == "__main__":
    unittest.main()