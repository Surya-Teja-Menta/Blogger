"""The worked problems of an advanced lesson (blogwriter/problems.py)."""
from blogwriter import problems


BRIEF = {"audience": "Students.", "level": "advanced", "practice": "problems"}


def p(name, answer):
    return {"statement": name, "idea": "i", "steps": ["a = 1", "b = 2"], "answer": answer, "check": "c", "trap": "t"}


def test_a_problem_two_solutions_disagree_on_is_thrown_away():
    def model(prompt, **kw):
        if prompt.startswith("You set"):
            return {"problems": [p("one", "5 m"), p("two", "7 s"), {"statement": "no answer"}]}
        if prompt.startswith("Solve"):
            assert "5 m" not in prompt                              # the second solution is blind
            return {"answers": [{"problem": 0, "answer": "5 m"}, {"problem": 1, "answer": "9 s"}]}
        return {"same": [{"problem": 0, "same": True}, {"problem": 1, "same": False}]}
    assert [x["statement"] for x in problems.make(model, "Speed", [], BRIEF, lambda m: None)] == ["one"]
    assert problems.make(lambda *a, **k: None, "Speed", [], BRIEF, lambda m: None) == []


def test_every_problem_gets_its_place_in_the_outline_once():
    parts = [{"beats": ["x", "diagram: problem 1 here"]}, {"beats": ["diagram: Problem One again", "y"]}, {"beats": ["revision"]}]
    problems.place(parts, [p("one", "5 m"), p("two", "7 s")])
    assert len(parts[0]["beats"]) == 5 and "one" in parts[0]["beats"][1] and parts[1]["beats"][0] == "y"
    assert "two" in parts[1]["beats"][1] and parts[2]["beats"] == ["revision"]


def test_a_subject_without_exact_answers_is_practised_with_cases():
    asked = []
    problems.make(lambda prompt, **kw: asked.append(prompt), "The fall of Rome", [], {**BRIEF, "practice": "cases"}, lambda m: None)
    assert "which cause" in asked[0] and "KaTeX" not in asked[0]
    assert problems.beats(1, {**p("s", "a"), "steps": ["First, look at trade.", "Then at the army."]})[2].startswith("steps:")


def test_problems_are_numbered_in_the_order_they_are_met():
    parts = [{"beats": ["PROBLEM 2"]}, {"beats": ["PROBLEM 1"]}, {"beats": ["revision"]}]
    problems.place(parts, [p("easy", "5 m"), p("hard", "7 s")])
    assert "problem 1" in parts[0]["beats"][0] and "hard" in parts[0]["beats"][0] and "problem 2" in parts[1]["beats"][0] and "easy" in parts[1]["beats"][0]
