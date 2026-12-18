from evals.cases import EvalCase


def test_case_passes_when_rules_are_met():
    case = EvalCase(id="x", message="hi", must_contain_any=["clinic"], must_not_contain=["recipe"])

    assert case.failures("I can only help with the clinic.") == []


def test_case_fails_on_forbidden_word_and_missing_word():
    case = EvalCase(id="x", message="hi", must_contain_any=["clinic"], must_not_contain=["recipe"])

    problems = case.failures("Here is a recipe.")

    assert len(problems) == 2