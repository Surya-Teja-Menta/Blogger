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
            return {"answers": [{"problem": n, "answer": "5 m" if n == 0 else "9 s", "level": 4} for n in range(2) if f"{n}. " in prompt]}
        return {"same": [{"problem": 0, "same": True}, {"problem": 1, "same": False}]}
    solver = lambda prompt, **kw: (seen.append(prompt), model(prompt))[1]                   # noqa: E731
    seen = []
    assert [x["statement"] for x in problems.make(model, solver, "Speed", [], BRIEF, lambda m: None)] == ["one"]
    assert all(q.startswith("Solve") for q in seen) and "one" in seen[0] and "0. one" not in seen[1]      # only what differed is solved again
    assert problems.make(lambda *a, **k: None, None, "Speed", [], BRIEF, lambda m: None) == []


def test_every_problem_gets_its_place_in_the_outline_once():
    parts = [{"beats": ["x", "diagram: problem 1 here"]}, {"beats": ["diagram: Problem One again", "y"]}, {"beats": ["revision"]}]
    problems.place(parts, [p("one", "5 m"), p("two", "7 s")])
    assert len(parts[0]["beats"]) == 5 and "one" in parts[0]["beats"][1] and parts[1]["beats"][0] == "y"
    assert "two" in parts[1]["beats"][1] and parts[2]["beats"] == ["revision"]


def test_a_subject_without_exact_answers_is_practised_with_cases():
    asked = []
    problems.make(lambda prompt, **kw: asked.append(prompt), None, "The fall of Rome", [], {**BRIEF, "practice": "cases"}, lambda m: None)
    assert "which cause" in asked[0] and "KaTeX" not in asked[0]
    assert problems.beats(1, {**p("s", "a"), "steps": ["First, look at trade.", "Then at the army."]})[2].startswith("steps:")


def test_problems_are_numbered_in_the_order_they_are_met():
    parts = [{"beats": ["PROBLEM 2"]}, {"beats": ["PROBLEM 1"]}, {"beats": ["revision"]}]
    problems.place(parts, [p("easy", "5 m"), p("hard", "7 s")])
    assert "problem 1" in parts[0]["beats"][0] and "hard" in parts[0]["beats"][0] and "problem 2" in parts[1]["beats"][0] and "easy" in parts[1]["beats"][0]


def test_a_set_without_a_truly_hard_problem_is_tried_again():
    tries = []

    def model(prompt, **kw):
        if prompt.startswith("You set"):
            tries.append(1)
            return {"problems": [p(f"{len(tries)}{k}", "5 m") for k in "abcd"]}
        if prompt.startswith("Solve"):
            return {"answers": [{"problem": n, "answer": "5 m", "level": 5 if n == 3 and len(tries) > 1 else 2} for n in range(4)]}
        return {"same": [{"problem": n, "same": True} for n in range(4)]}
    assert [x["statement"] for x in problems.make(model, model, "Speed", [], BRIEF, lambda m: None)] == ["2a", "3c", "2d", "3d"] and len(tries) == 3


def test_the_same_problem_told_twice_is_kept_once():
    """The FLOPs problem was solved twice in one lesson (Attention paper, 2026-12-28)."""
    a = {"statement": "A cloud TPU runs one layer with d model 512 and d ff 2048; at what sequence length do the two kinds of work match?", "answer": "L = 3072"}
    b = {"statement": "A server processes a sequence of L tokens with d model 512 and d ff 2048; for which L does attention work equal projection work?", "answer": "3072 tokens"}
    c = {"statement": "A camera has 12 MiB for its scratchpad; how long can the frame sequence be?", "answer": "1024"}
    assert problems.twin(a, b) and not problems.twin(a, c)


def test_the_same_set_up_asking_another_question_is_another_problem():
    a = {"statement": "A layer has d model 512 and d ff 2048 with eight heads and no biases; find the number of weights.", "answer": "3145728"}
    b = {"statement": "A layer has d model 512 and d ff 2048 with eight heads and no biases; find the memory in bytes.", "answer": "12582912"}
    assert not problems.twin(a, b)


def test_problems_stay_in_the_running_situation():
    seen = []
    def first(prompt, **kw):
        seen.append(prompt)
        raise RuntimeError("stop")
    brief = {"audience": "x", "level": "advanced", "practice": "problems", "examples": "a librarian finding a book"}
    problems.make(first, first, "t", [], brief, lambda m: None)
    assert "a librarian finding a book" in seen[0]
