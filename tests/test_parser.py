import unittest
from belief_revision.logic import And, BoolConst, Implies, Not, Or, Var, evaluate
from belief_revision.parser import ParseError, parse_formula


class ParserTests(unittest.TestCase):
    def test_parse_variable_and_constatnts(self):
        self.assertEqual(parse_formula("p"), Var("p"))
        self.assertEqual(parse_formula("TRUE"), BoolConst(True))
        self.assertEqual(parse_formula("false"), BoolConst(False))
        self.assertEqual(parse_formula("T"), BoolConst(True))
        self.assertEqual(parse_formula("⊥"), BoolConst(False))


    def test_negation_has_highest_precedence(self):
        p, q = Var("p"), Var("q")
        self.assertEqual(parse_formula("~p & q"), And(Not(p),q))

    def test_and_binds_more_tightly_than_or(self):
        p, q, r = Var("p"), Var("q"), Var("r")
        self.assertEqual(parse_formula("p | q & r"), Or(p , And(q, r)))

    def test_implication_binds_less_tightly_than_or(self):
        p, q, r = Var("p"), Var("q"), Var("r")
        self.assertEqual(parse_formula("p | q -> r"), Implies(Or(p, q), r))

    def test_implication_is_right_associative(self):
        p, q, r = Var("p"), Var("q"), Var("r")
        self.assertEqual(parse_formula("p -> q -> r"), Implies(p , Implies(q, r)))

    def test_unicode_operatores_and_parantheses(self):
        excepted = Implies(Not(Var("p")), And(Var("q"), Or(Var("r"), Var("w"))))    
        self.assertEqual(parse_formula("¬p → q ∧ (r ∨ w)"), excepted)

    def test_rendered_formula_can_be_parsed_again(self):
        source = "~(p | q) -> (r & TRUE)"
        formula = parse_formula(source)
        self.assertEqual(parse_formula(str(formula)), formula)

    def test_parse_result_has_expected_truth_value(self):
        formula = parse_formula("(p | q) -> r")
        self.assertTrue(evaluate(formula, {"p" : True, "q": False , "r": True}))
        self.assertFalse(evaluate(formula, {"p" : True, "q": False , "r": False}))


    def test_invalid_or_incomplete_inputs_raise_parse_error(self):
        for source in ("", "p &", "(p | q", "p q", "p $ q"):
            with self.subTest(source= source):
                with self.assertRaises(ParseError):
                    parse_formula(source)


if __name__ == "__main__":
    unittest.main()