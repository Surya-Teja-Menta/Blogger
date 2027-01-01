import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from blogwriter.history import History
from blogwriter.llm import extract_json, strip_think
from blogwriter.news import Article, deduplicate, parse_date, relevant, score
from blogwriter.web import normalize_url
from blogwriter.writer import clean_output, trim_to_words, validate, words

NOW = datetime.now(timezone.utc)


def art(title, url="http://x.com/a", src="BBC", age_h=2, desc="d" * 150):
    return Article(title, desc, url, NOW - timedelta(hours=age_h), src, "rss")


def test_clean_removes_chatter_from_real_failed_output():
    raw = ("Okay, let's do this. I'm launching into Chapter 1.\n\n---\n\nReal opening paragraph about Iran oil.\n\n"
           "Second paragraph with facts [2] (Word count: 812).\n\nThird paragraph.\n\n"
           "**Next Steps:**\n\nI will refine this draft.\n\n**Do you have any feedback?**")
    out = clean_output(raw)
    assert out.startswith("Real opening")
    assert "Next Steps" not in out and "feedback" not in out and "[2]" not in out and "Word count" not in out
    assert "Third paragraph." in out


def test_clean_keeps_short_text_intact():
    assert clean_output("Only one paragraph.") == "Only one paragraph."


def test_validate_flags_offtopic_and_length():
    issues = validate("Haifa drone algorithms " * 50, 100, 400, "Six Stocks That Could Soar")
    assert any("subject" in i for i in issues)
    assert any("short" in i for i in validate("stocks soar", 100, 400, "Stocks soar"))


def test_trim_to_words_paragraph_boundary():
    text = "one two three.\n\nfour five six.\n\nseven eight nine."
    assert trim_to_words(text, 7) == "one two three.\n\nfour five six."
    assert words(trim_to_words("a b c d e f g h", 3)) <= 3


def test_extract_json_handles_fences_think_and_chatter():
    assert extract_json('<think>hmm {x}</think>Sure!\n```json\n{"a": [1, 2]}\n```\nDone') == {"a": [1, 2]}
    assert extract_json("Here: [ {\"t\": 1} ] ok") == [{"t": 1}]


def test_strip_think():
    assert strip_think("<think>x</think>answer") == "answer"


def test_parse_date_variants_are_utc_aware():
    assert parse_date("2026-03-12T09:00:00Z").hour == 9
    d = parse_date("Thu, 12 Mar 2026 09:00:00 +0530")
    assert d.hour == 3 and d.minute == 30 and d.tzinfo is not None   # converted, not just stripped
    assert parse_date("garbage") is None and parse_date("") is None


def test_dedupe_counts_coverage():
    a = [art("Iran strikes oil facility in Gulf", "http://a.com/1"),
         art("Iran strikes oil facility in the Gulf", "http://b.com/2", src="Reuters"),
         art("Completely different story", "http://c.com/3")]
    out = deduplicate(a)
    assert len(out) == 2 and out[0].coverage == 2


def test_fluff_headline_ranked_lower():
    good = art("Strait of Hormuz closed after attack")
    fluff = art("Six Stocks That Could Soar in an Era of Instability")
    assert score(good, "geopolitics", 24, NOW) > score(fluff, "geopolitics", 24, NOW)


def test_relevance():
    assert relevant("indian politics", "Indian parliament passes bill on politics")
    assert not relevant("indian politics", "Football transfer news")


def test_history_blocks_duplicates_and_survives_corruption(tmp_path):
    p = tmp_path / "h.jsonl"
    p.write_text('{"url": "https://www.Site.com/a/?utm=1", "title": "Big Story Here"}\nNOT JSON\n', encoding="utf-8")
    h = History(str(p))
    assert h.is_processed("http://site.com/a", "x")                  # same URL, different decoration
    assert h.is_processed("http://other.com/z", "Big story here")    # same headline, different URL
    assert not h.is_processed("http://other.com/y", "Unrelated")
    h.add("t", "http://n.com/1", "New")
    assert History(str(p)).is_processed("http://n.com/1")


def test_normalize_url():
    assert normalize_url("https://www.A.com/x/?q=1#f") == normalize_url("http://a.com/x")


def test_relevance_filter_drops_unrelated_sources():
    from blogwriter.research import is_relevant_hit, story_vocab
    from blogwriter.web import Source
    a = art("Gustavo de Arístegui: Geopolitical analysis of 27 October")
    v = story_vocab(a)
    assert is_relevant_hit(Source("Gustavo de Aristegui - Wikipedia", "http://x", "Spanish diplomat"), v)
    assert not is_relevant_hit(Source("On this Day: October 27 in Financial Markets", "http://y", "1997 mini crash"), v)
    assert not is_relevant_hit(Source("Claudia Sheinbaum", "http://z", "President of Mexico"), v)


def test_relevance_uses_article_text_for_short_headlines():
    from blogwriter.research import is_relevant_hit, story_vocab
    from blogwriter.web import Source
    a = art("UAE Stocks Rose As Earnings Outshone Geopolitics")
    v = story_vocab(a, "Abu Dhabi and Dubai indexes climbed as banks reported stronger quarterly profits.")
    assert is_relevant_hit(Source("Dubai index gains as banks post profits", "http://x", "Abu Dhabi bourse"), v)
    assert not is_relevant_hit(Source("Claudia Sheinbaum", "http://z", "President of Mexico"), v)


def test_market_wraps_ranked_below_hard_news():
    hard = art("Saudi, Turkish and Pakistani chiefs hold talks in Tehran")
    for t in ("UAE Stocks Rose As Earnings Outshone Geopolitics", "WTI Crude Holds Below $100 as Geopolitics Limit Losses",
              "EUR/USD in the Red: Fed Rate, IPO and Geopolitics Support US Dollar"):
        assert score(hard, "geopolitics", 24, NOW) > score(art(t), "geopolitics", 24, NOW)


def test_on_topic_beats_off_topic():
    on = art("Gustavo de Arístegui: Geopolitical analysis of 27 October")
    off = art("The One Health Framework: A New Era for Mainstream Capital")
    assert score(on, "geopolitics", 24, NOW) > score(off, "geopolitics", 24, NOW) + 0.15


def test_entertainment_reviews_ranked_below_news():
    news = art("Iran and US resume nuclear talks in Oman")
    review = art("The Fix movie review: Liam Neeson, Zachary Levi's geopolitical thriller loses the plot")
    assert score(news, "geopolitics", 24, NOW) > score(review, "geopolitics", 24, NOW)


# ---- evidence ledger ------------------------------------------------------
PAGE = ("The IEA said on 11 March that member countries agreed to the largest-ever release of emergency oil "
        "stocks. About 20% of the world's LNG supply passes through the Strait of Hormuz, the agency noted.")


def test_quote_must_appear_in_source():
    from blogwriter.research import quote_supported
    assert quote_supported("agreed to the largest-ever release of emergency oil stocks", PAGE)
    assert quote_supported("Agreed to the LARGEST-EVER release of emergency oil stocks.", PAGE)   # case/punctuation
    assert not quote_supported("Saudi Arabia secretly funded the rebels through Tehran banks", PAGE)
    assert not quote_supported("too short", PAGE)


def test_fact_rejected_when_numbers_not_in_quote():
    from blogwriter.research import verify_fact
    quote = "About 20% of the world's LNG supply passes through the Strait of Hormuz"
    assert verify_fact({"claim": "About 20% of LNG passes through Hormuz.", "quote": quote}, PAGE) is None
    assert "numbers" in verify_fact({"claim": "About 30% of LNG passes through Hormuz.", "quote": quote}, PAGE)
    assert "not found" in verify_fact({"claim": "x", "quote": "A quote that the page never contained at all"}, PAGE)


def test_unverified_figures_are_stripped():
    from blogwriter.writer import strip_unsupported_numbers
    allowed = "release of emergency oil stocks on 11 March; 20% of LNG"
    text = ("## 2024 Heading kept\n\nOn 11 March the stocks were released. The conflict began on 28 February 2024. "
            "About 20% of LNG is affected.")
    out = strip_unsupported_numbers(text, allowed)
    assert "28 February" not in out and "2024 Heading" in out
    assert "11 March" in out and "20%" in out


def test_video_figures_are_shortened_never_cut():
    from blogwriter.video import _figure
    allowed = "UPI handled 241.62 billion transactions worth ₹314 trillion, up 1,234,567,890.5 units"
    assert _figure("241.62 billion", allowed) == "241.62B"
    assert _figure("₹ 314 trillion", allowed) == "₹ 314T"
    assert _figure("1,234,567,890.5 units", allowed) == ""      # too long to show whole: dropped, not cut


def _dossier():
    from blogwriter.research import Dossier
    d = Dossier(article={"title": "T", "published": "2026-10-30T00:00:00+00:00", "source": "BBC", "description": ""},
                article_text="")
    d.sources = [{"id": 1, "title": "a", "url": "http://bbc.com/a", "text": "x"},
                 {"id": 2, "title": "b", "url": "http://iea.org/b", "text": "y"}]
    d.facts = [{"claim": "Fact one.", "quote": "q" * 30, "source": 2, "angle": "Timeline", "corroboration": 2},
               {"claim": "Fact two.", "quote": "q" * 30, "source": 1, "angle": "Timeline", "corroboration": 0},
               {"claim": "Fact three.", "quote": "q" * 30, "source": 1, "angle": "Timeline", "corroboration": 1},
               {"claim": "Fact four.", "quote": "q" * 30, "source": 1, "angle": "Economic", "corroboration": 0}]
    d.angles = {"Timeline": {"facts": 3}, "Economic": {"facts": 1}, "Political": {"facts": 0}}
    return d


def test_dossier_views_prefer_corroborated_facts_and_cap_per_angle():
    d = _dossier()
    text = d.facts_text("Timeline")
    assert text.index("Fact one") < text.index("Fact three") < text.index("Fact two")
    assert "iea.org" in text and "corroborated by 2" in text
    assert [f["claim"] for f in d.key_facts(3)] == ["Fact one.", "Fact three.", "Fact four."]   # max 2 per angle
    assert d.usable_angles() == ["Timeline", "Economic"]
    assert "Fact four" in d.notes_for("Political")        # empty angle falls back to all verified facts


def test_corroboration_counts_only_other_domains():
    from blogwriter.research import Researcher
    r = Researcher(llm=None, log=lambda m: None)
    r.dossier = _dossier()
    fact = {"claim": "IEA members released emergency oil stocks in March", "source": 1}
    texts = {1: "IEA members released emergency oil stocks in March",
             2: "The IEA reported its members released emergency oil stocks in March this year",
             3: "Football results"}
    r.dossier.sources.append({"id": 3, "title": "c", "url": "http://sport.com/c", "text": ""})
    assert r._corroboration(fact, texts) == 1


def test_abbreviations_do_not_split_sentences():
    from blogwriter.writer import strip_unsupported_numbers, SENTENCE_END
    s = "It hit Clinton, Franklin, St. Lawrence and Essex. U.S. Customs said 15,000 trucks cross."
    assert len(SENTENCE_END.split(s)) == 2
    out = strip_unsupported_numbers(s, "15,000 trucks")
    assert out == s                                  # nothing orphaned or lost
    out2 = strip_unsupported_numbers(s, "no numbers here")
    assert out2 == "It hit Clinton, Franklin, St. Lawrence and Essex."


def test_rich_vocab_demands_more_overlap():
    from blogwriter.research import is_relevant_hit, story_entities, story_vocab
    from blogwriter.web import Source
    text = ("Nepal and India border crossings closed after landslides blocked roads near Birgunj and Raxaul, "
            "officials in Kathmandu said, as customs traders warned of shortages across the Terai region.")
    v = story_vocab(art("Border Crossings Remain Closed Due to Natural Obstacles"), text)
    ents = frozenset(story_entities(text))
    assert {"india", "birgunj", "kathmandu"} <= ents
    # the real failure: a US-Canada page matched on generic words (border, crossings, roads)
    us = Source("List of Canada-United States border crossings", "http://x", "barricaded roads")
    assert is_relevant_hit(us, v)                      # generic words alone would let it through...
    assert not is_relevant_hit(us, v, ents)            # ...but it names none of the story's places
    assert is_relevant_hit(Source("Nepal India border crossings closed by landslides", "http://y", "Birgunj"), v, ents)


def test_output_sizes_follow_the_evidence():
    from blogwriter.config import MODES
    from blogwriter.pipeline import scaled_mode
    d = _dossier()                                    # 4 facts, no article text
    m = scaled_mode(MODES["standard"], d)
    assert m.article_words < MODES["standard"].article_words and m.blog_words < MODES["standard"].blog_words
    d.facts = d.facts * 20                            # 80 facts: plenty of evidence, mode targets win
    big = scaled_mode(MODES["standard"], d)
    assert big.article_words == MODES["standard"].article_words


def _writer():
    from blogwriter.llm import LLMError
    from blogwriter.writer import Writer

    class NoLLM:                                      # forces the deterministic fallbacks
        def complete_json(self, *a, **k):
            raise LLMError("offline")
    return Writer(NoLLM(), log=lambda m: None)


def test_documentary_follows_the_story_arc_and_skips_unsupported_sections():
    from blogwriter.config import MODES
    d = _dossier()
    d.facts = [{"claim": f"Fact {i}.", "quote": "q" * 30, "source": 1, "angle": a, "corroboration": 0}
               for i, a in enumerate(["Story"] * 5 + ["Timeline"] * 3 + ["Economic"] * 2 + ["Political"] * 1)]
    plan = _writer().plan_documentary(d, MODES["standard"])
    titles = [c["title"] for c in plan]
    # Economic (2) and Political (1) are each below the 3-fact minimum, but their 3 facts are pooled, not lost
    assert titles == ["The Story", "How It Unfolded", "Other Developments and Perspectives"]
    assert plan[0]["facts"] == 5 and plan[0]["angles"] == ["Story"]
    assert plan[-1]["facts"] == 3 and set(plan[-1]["angles"]) == {"Economic", "Political"}


def test_documentary_is_capped_by_mode_and_never_empty():
    from blogwriter.config import MODES
    d = _dossier()
    d.facts = []
    plan = _writer().plan_documentary(d, MODES["fast"])
    assert len(plan) == 1                              # falls back to a single chapter on whatever is verified
    d.facts = [{"claim": "x.", "quote": "q" * 30, "source": 1, "angle": a, "corroboration": 0}
               for a in ["Story", "Timeline", "Stakeholders", "Political", "Economic", "Historical"] for _ in range(3)]
    assert len(_writer().plan_documentary(d, MODES["fast"])) == MODES["fast"].chapters


def test_chapter_notes_list_every_fact_of_its_angles():
    d = _dossier()
    notes = d.notes_for(["Timeline", "Economic"])
    for claim in ("Fact one.", "Fact two.", "Fact three.", "Fact four."):
        assert claim in notes
    assert d.count(["Timeline", "Economic"]) == 4 and d.count("Timeline") == 3


def test_real_market_blurb_headline_is_penalized():
    news = art("Iran and US resume nuclear talks in Oman")
    blurb = art("Silver/AUD (XAGAUD) Moved Sharply on Oct 30: Inventories, the Dollar, or Geopolitics?")
    assert score(news, "geopolitics", 24, NOW) > score(blurb, "geopolitics", 24, NOW) + 0.2


def test_dossier_views_work_before_corroboration_is_scored():
    """Regression: the gap round builds a brief mid-research, before corroboration exists on the facts."""
    d = _dossier()
    for f in d.facts:
        del f["corroboration"]
    assert "Fact one" in d.brief() and "Fact two" in d.facts_text("Timeline")
    assert len(d.key_facts(3)) == 3 and "Fact four" in d.notes_for("Economic")


def test_thin_sections_below_pool_minimum_are_dropped():
    from blogwriter.config import MODES
    d = _dossier()
    d.facts = [{"claim": f"F{i}.", "quote": "q" * 30, "source": 1, "angle": a, "corroboration": 0}
               for i, a in enumerate(["Story"] * 4 + ["Economic"] * 2)]       # 2 thin facts < 3: no pooled chapter
    assert [c["title"] for c in _writer().plan_documentary(d, MODES["standard"])] == ["The Story"]


def test_strict_grounding_drops_a_chapter_the_factcheck_emptied():
    from blogwriter.writer import Writer

    class Emptying:
        def complete(self, *a, **k):
            return "No."                                  # fact-check deleted everything
    w = Writer(Emptying(), log=lambda m: None)
    draft = "An unsupported claim about secret funding. " * 20
    assert w.ground(draft, "notes", "Title", "notes", strict=True) == ""
    # the article and blog (non-strict) fall back to the draft rather than vanishing
    assert w.ground(draft, "notes", "Title", "notes", strict=False).startswith("An unsupported claim")


def test_restated_facts_are_recognised_as_duplicates():
    from blogwriter.research import same_fact
    assert same_fact("BP's underlying replacement cost profit quadrupled to $8.46bn from $2.2bn a year ago.",
                     "BP reported underlying replacement cost profit of $8.46bn, almost quadrupling from $2.2bn a year ago.")
    assert same_fact("BP described the quarter as a banner quarter for refining.",
                     "BP described the quarter as a 'banner quarter' for the refining business.")
    assert not same_fact("BP's profit rose to $8.46bn.", "BP's refining margin rose to $46.7 per barrel.")
    assert not same_fact("Qatari mediators returned to Tehran.", "Vance sent a letter to Rezaei.")


def test_source_files_contain_no_stray_control_characters():
    """Regression: an escape-sequence slip once put backspace characters inside a regex."""
    import glob
    for path in glob.glob(os.path.join(os.path.dirname(os.path.dirname(__file__)), "blogwriter", "*.py")):
        text = open(path, encoding="utf-8").read()
        bad = [c for c in text if ord(c) < 32 and c not in "\n\r\t"]
        assert not bad, f"{os.path.basename(path)} contains control characters {bad!r}"


# ---- step 2: audience ranking ----------------------------------------------
class FakeLLM:
    def __init__(self, reply=None, error=None):
        self.reply, self.error = reply, error

    def complete_json(self, *a, **k):
        if self.error:
            from blogwriter.llm import LLMError
            raise LLMError(self.error)
        return self.reply


def test_audience_rank_promotes_the_story_that_will_provoke_reaction():
    from blogwriter.rank import audience_rank
    dull = art("Committee publishes annual procurement guidelines")
    dull.score = 0.9                                  # objectively "fresh" and well covered...
    hot = art("Leaked memo shows ministers lied about war casualties")
    hot.score = 0.5
    out = audience_rank(FakeLLM([{"id": 1, "score": 2, "why": "routine"}, {"id": 2, "score": 9, "why": "scandal"}]),
                        [dull, hot], "politics", log=lambda m: None)
    assert out[0] is hot and out[0].audience == 9 and out[0].why == "scandal"


def test_audience_rank_falls_back_to_objective_order_when_llm_fails():
    from blogwriter.rank import audience_rank
    a, b = art("A"), art("B")
    a.score, b.score = 0.7, 0.4
    assert audience_rank(FakeLLM(error="down"), [a, b], "x", log=lambda m: None) == [a, b]


def test_audience_rank_tolerates_missing_and_garbage_ratings():
    from blogwriter.rank import audience_rank
    a, b = art("A"), art("B")
    a.score = b.score = 0.5
    out = audience_rank(FakeLLM([{"id": 1, "score": "high"}, {"id": 99, "score": 9}, "junk"]), [a, b], "x",
                        log=lambda m: None)
    assert len(out) == 2 and all(5.0 == x.audience for x in out)       # unrated items get a neutral 5


# ---- step 1: top 20 incl. a few research papers ------------------------------------
def test_pick_returns_top_20_with_papers_capped():
    from blogwriter.news import NewsCollector
    from blogwriter.config import Settings

    class NoHistory:
        def is_processed(self, *a):
            return False
    c = NewsCollector(Settings(), log=lambda m: None)
    items = [art(f"Paper number {i} on quantum error correction") for i in range(8)]
    for it in items:
        it.api = "arxiv"
    news = [art(f"Distinct news headline number {i} about elections") for i in range(25)]
    c.collect = lambda topic, window: items + news
    top = c.pick("x", NoHistory(), days=1)
    assert len(top) == 20 and sum(1 for a in top if a.api == "arxiv") == 4
    assert len(c.pool) == 33                           # the whole fresh pool is kept for the research step


# ---- step 5: email -----------------------------------------------------------------
def _mail_settings(**kw):
    from blogwriter.config import Settings
    base = dict(smtp_host="smtp.example.com", smtp_port=587, smtp_user="me@example.com", smtp_password="pw",
                mail_from="me@example.com", mail_to=["you@example.com"])
    base.update(kw)
    return Settings(**base)


def test_message_has_all_attachments_and_headers(tmp_path):
    from blogwriter.mailer import build_message
    files = []
    for name in ("documentary_report.html", "article.md", "blog.md"):
        p = tmp_path / name
        p.write_text("content of " + name, encoding="utf-8")
        files.append(str(p))
    msg = build_message(_mail_settings(mail_to=["a@x.com", "b@x.com"]), "Subject here", "Body here",
                        files + [str(tmp_path / "missing.pdf")])
    assert msg["To"] == "a@x.com, b@x.com" and msg["From"] == "me@example.com" and msg["Subject"] == "Subject here"
    assert sorted(p.get_filename() for p in msg.iter_attachments()) == ["article.md", "blog.md", "documentary_report.html"]


def test_email_is_skipped_when_smtp_is_not_configured():
    from blogwriter.config import Settings
    from blogwriter.mailer import send_email
    logs = []
    assert send_email(Settings(), "s", "b", [], logs.append) is False
    assert "not configured" in logs[0]


def test_email_failure_never_raises(monkeypatch):
    import smtplib
    from blogwriter.mailer import send_email

    def boom(*a, **k):
        raise smtplib.SMTPAuthenticationError(535, b"bad credentials")
    monkeypatch.setattr(smtplib, "SMTP", boom)
    logs = []
    assert send_email(_mail_settings(), "s", "b", [], logs.append) is False
    assert "FAILED" in logs[0] and "SMTPAuthenticationError" in logs[0]


def test_email_really_travels_over_smtp(tmp_path):
    """End to end over a real socket: a local SMTP sink receives the message with its attachments."""
    pytest = __import__("pytest")
    controller_mod = pytest.importorskip("aiosmtpd.controller")
    from blogwriter.mailer import send_email

    received = []

    class Sink:
        async def handle_DATA(self, server, session, envelope):
            received.append(envelope)
            return "250 OK"
    import socket
    with socket.socket() as probe:                    # ask the OS for a free port, then hand it to the sink
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    controller = controller_mod.Controller(Sink(), hostname="127.0.0.1", port=port)
    controller.start()
    try:
        attach = tmp_path / "blog.md"
        attach.write_text("# hello blog", encoding="utf-8")
        ok = send_email(_mail_settings(smtp_host="127.0.0.1", smtp_port=port,
                                       smtp_user="", smtp_password=""),
                        "Wire test", "Hello body", [str(attach)], lambda m: None)
    finally:
        controller.stop()
    assert ok is True and len(received) == 1
    raw = received[0].content.decode("utf-8", "replace")
    assert received[0].rcpt_tos == ["you@example.com"] and "Subject: Wire test" in raw and "blog.md" in raw


def test_unverified_pull_quote_is_dropped_and_verified_one_kept():
    from blogwriter.writer import strip_unverified_quotes
    allowed = "The minister said the agreement is a turning point for the whole Arctic region."
    text = ("Intro.\n\n> \"the agreement is a turning point for the whole Arctic region\" - Minister\n\n"
            "> \"we will never accept any foreign base on our island soil\" - Someone\n\nEnd.")
    out = strip_unverified_quotes(text, allowed)
    assert "turning point" in out and "foreign base" not in out and out.startswith("Intro.")


def test_documentary_html_has_cover_chapters_and_endmatter():
    from blogwriter.render import to_html
    md = ("# Big Story\n\n*A documentary report* · **Research date:** today\n\n## Key findings\n\n1. A fact\n\n"
          "## Contents\n\n1. One\n2. Two\n\n---\n\n## One\n\nFirst para.\n\n## Two\n\nSecond.\n\n---\n\n"
          "## How this report was researched\n\n- method\n\n## Sources\n\n1. [x](http://x)\n")
    html = to_html(md, "Big Story", {"Sources": 1})
    assert html.count("class='chapter'") == 2 and "Chapter Two" in html
    assert "class='cover'" in html and "class='findings'" in html and "class='endmatter'" in html
    assert "A documentary report</em>" not in html and "<h1>Big Story</h1>" in html


def test_upload_run_to_s3_returns_links_and_never_raises(tmp_path):
    import boto3
    from moto import mock_aws
    from blogwriter.config import Settings
    from blogwriter.storage import upload_run
    (tmp_path / "documentary_report.pdf").write_bytes(b"%PDF-1.4 test")
    (tmp_path / "blog.md").write_text("# hi", encoding="utf-8")
    s = Settings(s3_endpoint="https://s3.us-east-1.amazonaws.com", s3_bucket="reports-bkt", s3_access_key="x",
                 s3_secret_key="y", s3_region="us-east-1")
    with mock_aws():
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="reports-bkt")
        links = upload_run(s, str(tmp_path), ["documentary_report.pdf", "blog.md", "missing.md"], log=lambda m: None)
        assert set(links) == {"documentary_report.pdf", "blog.md"} and "X-Amz-Signature" in links["blog.md"]
        obj = boto3.client("s3", region_name="us-east-1").get_object(
            Bucket="reports-bkt", Key=f"reports/{tmp_path.name}/documentary_report.pdf")
        assert obj["ContentType"] == "application/pdf"
        from dataclasses import replace
        pub = replace(s, s3_public_url="https://pub.example.dev")
        assert upload_run(pub, str(tmp_path), ["blog.md"], log=lambda m: None)["blog.md"] == \
            f"https://pub.example.dev/reports/{tmp_path.name}/blog.md"
        bad = replace(s, s3_bucket="no-such-bucket")        # failure is logged, not raised
        assert upload_run(bad, str(tmp_path), ["blog.md"], log=lambda m: None) == {}
    assert upload_run(Settings(), str(tmp_path), ["blog.md"], log=lambda m: None) == {}   # not configured


class _Resp:
    def __init__(self, payload, status=200, headers=None):
        self._p, self.status_code, self.headers, self.text = payload, status, headers or {}, str(payload)

    def json(self):
        return self._p

    def raise_for_status(self):
        assert self.status_code < 400


def _fake_gumroad(monkeypatch, calls, fail_attach=False):
    import requests

    def post(url, **kw):
        calls.append(("POST", url))
        if url.endswith("/files/presign"):
            return _Resp({"success": True, "upload_id": "u", "key": "k", "file_url": "https://s3/f.pdf",
                          "parts": [{"part_number": 1, "presigned_url": "https://s3/part1"}]})
        if url.endswith("/files/complete"):
            return _Resp({"success": True, "file_url": "https://s3/done.pdf"})
        return _Resp({"success": True, "product": {"id": "ab=", "short_url": "https://x.gumroad.com/l/ab"}})

    def put(url, **kw):
        calls.append(("PUT", url))
        if url == "https://s3/part1":
            return _Resp({}, headers={"ETag": '"e1"'})
        if fail_attach and url.endswith("/products/ab%3D"):
            return _Resp({"success": False, "message": "bad file"}, 422)
        return _Resp({"success": True})

    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "put", put)
    monkeypatch.setattr(requests, "delete", lambda url, **kw: calls.append(("DELETE", url)) or _Resp({"success": True}))


def test_gumroad_creates_draft_attaches_file_and_publishes_only_when_asked(tmp_path, monkeypatch):
    from dataclasses import replace
    from blogwriter.config import Settings
    from blogwriter.gumroad import list_product
    f = tmp_path / "r.pdf"
    f.write_bytes(b"%PDF-1.4 test")
    s = Settings(gumroad_token="tok")
    calls = []
    _fake_gumroad(monkeypatch, calls)
    out = list_product(s, "Title", "**hi**", str(f), log=lambda m: None)
    assert out == {"url": "https://x.gumroad.com/l/ab", "id": "ab=", "published": False, "price": 99.0, "currency": "inr"}
    assert [m for m, u in calls if u.endswith("/disable")] and not [u for m, u in calls if u.endswith("/enable")]
    calls.clear()
    out = list_product(replace(s, gumroad_publish=True), "Title", "x", str(f), log=lambda m: None)
    assert out["published"] and calls[-1][1].endswith("/products/ab%3D/enable")
    assert list_product(Settings(), "T", "x", str(f), log=lambda m: None) == {}      # no token: skipped


def test_gumroad_failure_is_logged_and_the_half_made_product_deleted(tmp_path, monkeypatch):
    from blogwriter.config import Settings
    from blogwriter.gumroad import list_product
    f = tmp_path / "r.pdf"
    f.write_bytes(b"%PDF-1.4 test")
    calls, logs = [], []
    _fake_gumroad(monkeypatch, calls, fail_attach=True)
    assert list_product(Settings(gumroad_token="tok"), "T", "x", str(f), log=logs.append) == {}
    assert ("DELETE", "https://api.gumroad.com/v2/products/ab%3D") in calls and "FAILED" in logs[-1]


def test_five_w_one_h_chapter_is_built_from_labelled_groups_and_needs_three_answers():
    d = _dossier()
    d.facts = [{"claim": f"{a} fact {i}.", "quote": "q" * 30, "source": 1, "angle": a, "corroboration": 0}
               for a in ["Story", "Timeline", "Causes", "Mechanism"] for i in range(2)]
    ch = _writer().at_a_glance(d)
    assert ch["title"].startswith("The Story at a Glance")
    assert set(ch["angles"]) == {"Story", "Timeline", "Causes", "Mechanism"} and ch["facts"] == 8
    for label in ("WHAT HAPPENED:", "WHEN IT HAPPENED:", "WHY IT HAPPENED:", "HOW IT HAPPENED:"):
        assert label in ch["notes"]
    assert "WHO IS INVOLVED" not in ch["notes"] and "### Who is involved" not in ch["structure"]
    d.facts = d.facts[:4]                              # only Story + Timeline answered: not enough for the chapter
    assert _writer().at_a_glance(d) is None


def test_blog_source_gives_every_chapter_a_share_so_the_ending_is_not_cut():
    from blogwriter.writer import Writer
    d = _dossier()
    report = "\n\n".join(f"## Chapter {i}\n\n" + ("word " * 600) + f"END{i}" for i in range(10))
    src = Writer._source(d, report, max_chars=6000)
    assert len(src) < 7000 and all(f"Chapter {i}" in src for i in range(10))     # none of them dropped


def test_index_lists_recurring_names_with_chapter_numbers():
    from blogwriter.pipeline import index_md
    chapters = ["## One\n\nTalks held in Oman, said Foreign Minister Abbas Araghchi. Officials in Tehran agreed.",
                "## Two\n\nThe Strait of Hormuz stayed open, while Tehran waited. Mentioned by Abbas Araghchi again.",
                "## Three\n\nA one-off name like Zanzibar appears once, but the Strait of Hormuz returns."]
    idx = index_md(chapters)
    assert "**Tehran** — chapters 1, 2" in idx
    assert "**Abbas Araghchi** — chapters 1, 2" in idx
    assert "**Strait of Hormuz** — chapters 2, 3" in idx
    assert "Zanzibar" not in idx and "**The" not in idx


def test_evidence_register_and_acknowledgements_are_built_from_verified_facts():
    from blogwriter.pipeline import acknowledgements_md, evidence_md
    from blogwriter.news import Article
    d = _dossier()
    ev = evidence_md(d)
    assert ev.count("\n") == 3 and "bbc.com" in ev and "http://iea.org/b" in ev and "“" in ev
    ack = acknowledgements_md(Article("T", "d", "http://x", NOW, "Reuters", "rss"), d)
    assert "Reuters" in ack and "bbc.com" in ack and "iea.org" in ack and "no original reporting" in ack.lower()


def test_report_html_has_acknowledgements_summary_index_and_evidence_pages():
    from blogwriter.render import to_html
    md = ("# Big\n\n*A documentary report* · x\n\n## Acknowledgements\n\nThanks.\n\n## Executive Summary\n\nSum.\n\n"
          "## Key findings\n\n1. F\n\n## Contents\n\n1. One\n\n---\n\n## One\n\nBody.\n\n---\n\n"
          "## Index\n\n- **Iran** — chapter 1\n\n## Evidence register\n\n1. e\n\n## Sources\n\n1. s\n")
    html = to_html(md, "Big")
    assert "class='ack'" in html and "class='summary'" in html
    assert html.count("class='chapter'") == 1                      # front and end matter are not chapters
    assert "id='index'" in html and "id='evidence-register'" in html and html.count("class='newpage'") == 2


def test_pdf_page_counter(tmp_path):
    from blogwriter.render import pdf_pages
    p = tmp_path / "x.pdf"
    p.write_bytes(b"%PDF-1.4\n1 0 obj<</Type /Pages /Kids [2 0 R]>>\n2 0 obj<</Type /Page /Parent 1 0 R>>\n"
                  b"3 0 obj<</Type/Page/Parent 1 0 R>>")
    assert pdf_pages(str(p)) == 2 and pdf_pages(str(tmp_path / "missing.pdf")) == 0


def test_retry_after_reads_the_providers_own_wait():
    import pytest
    from blogwriter.llm import retry_after
    assert retry_after("Rate limit reached. Please try again in 7.8s.") == pytest.approx(8.8)
    assert retry_after("try again in 1m3.2s") == pytest.approx(64.2)
    assert retry_after("try again in 250ms") == pytest.approx(1.25)
    assert retry_after("try again in 2h4m0s") == 3600                    # capped; a daily quota is not waited out
    assert retry_after("no hint in this message") == 60


def _clocked_llm(monkeypatch, endpoints):
    import blogwriter.llm as L
    from blogwriter.config import Settings
    clock, slept = [1000.0], []
    monkeypatch.setattr(L.time, "time", lambda: clock[0])
    monkeypatch.setattr(L.time, "sleep", lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s)))
    c = L.LLMClient(Settings(), log=lambda m: None)
    monkeypatch.setattr(c, "_endpoints", lambda: endpoints)
    return c, slept


def test_llm_waits_out_a_short_rate_limit_instead_of_losing_the_run(monkeypatch):
    import blogwriter.llm as L
    calls = []

    def limited_once(system, prompt, max_tokens, temperature):
        calls.append(1)
        if len(calls) == 1:
            raise L._Hard("HTTP 429 rate limited", cooldown=20)
        return "the answer"
    c, slept = _clocked_llm(monkeypatch, [("groq#1", limited_once)])
    assert c.complete("hi") == "the answer" and len(calls) == 2
    assert len(slept) == 1 and 20 <= slept[0] <= 22


def test_llm_does_not_wait_for_a_long_outage(monkeypatch):
    import blogwriter.llm as L
    from blogwriter.llm import LLMError

    def daily_quota(system, prompt, max_tokens, temperature):
        raise L._Hard("HTTP 429 daily quota", cooldown=3600)
    c, slept = _clocked_llm(monkeypatch, [("groq#1", daily_quota)])
    try:
        c.complete("hi")
        assert False, "should have failed"
    except LLMError:
        pass
    assert slept == []


def _publish_settings(**kw):
    from blogwriter.config import Settings
    base = dict(devto_api_key="dk", hashnode_token="ht", hashnode_publication_id="pub1",
                wordpress_url="https://wp.example", wordpress_user="u", wordpress_app_password="p w",
                ghost_url="https://ghost.example", ghost_admin_key="abc123:" + "ab" * 16,
                telegram_bot_token="tg", telegram_chat_id="@chan")
    base.update(kw)
    return Settings(**base)


def _fake_posting(monkeypatch, sent, fail=()):
    import requests

    def post(url, **kw):
        sent.append((url, kw))
        for bad in fail:
            if bad in url:
                return _Resp({"message": "boom"}, 500)
        if "dev.to" in url:
            return _Resp({"url": "https://dev.to/me/post", "id": 1})
        if "hashnode" in url:
            node = "publishPost" if "publishPost" in kw["json"]["query"] else "createDraft"
            return _Resp({"data": {node: {"post": {"url": "https://me.hashnode.dev/p"}, "draft": {"id": "d"}}}})
        if "wp-json" in url:
            return _Resp({"link": "https://wp.example/p"})
        if "ghost" in url:
            return _Resp({"posts": [{"url": "https://ghost.example/p"}]})
        return _Resp({"ok": True})                                   # telegram
    monkeypatch.setattr(requests, "post", post)


BLOG = "# Blog headline\n\nBody of the blog."
ARTICLE = "# Article headline\n\n*Standfirst.*\n\n## Section\n\nText."
META = {"title": "Blog headline", "description": "A short description.", "tags": ["Iran War", "oil", "G20", "x y", "five", "six"]}


def test_posts_blog_to_devto_and_hashnode_article_to_wordpress_and_ghost_then_announces(monkeypatch):
    import json as _json
    from blogwriter.publish import post_all
    sent, logs = [], []
    _fake_posting(monkeypatch, sent)
    done = post_all(_publish_settings(), BLOG, ARTICLE, META, log=logs.append)
    assert done == {"Dev.to": "https://dev.to/me/post", "Hashnode": "https://me.hashnode.dev/p",
                    "WordPress": "https://wp.example/p", "Ghost": "https://ghost.example/p"}
    by = {u.split("/")[2]: kw for u, kw in sent}
    dev = by["dev.to"]["json"]["article"]
    assert dev["title"] == "Blog headline" and dev["body_markdown"] == "Body of the blog." and dev["published"] is True
    assert dev["tags"] == ["iranwar", "oil", "g20", "xy"] and by["dev.to"]["headers"]["api-key"] == "dk"
    assert by["gql.hashnode.com"]["json"]["variables"]["i"]["publicationId"] == "pub1"
    assert by["gql.hashnode.com"]["json"]["variables"]["i"]["tags"][0] == {"slug": "iran-war", "name": "iran-war"}
    wp = by["wp.example"]["json"]
    assert wp["title"] == "Article headline" and wp["status"] == "publish" and "<h2>Section</h2>" in wp["content"]
    assert by["wp.example"]["headers"]["Authorization"].startswith("Basic ")
    assert by["ghost.example"]["json"]["posts"][0]["status"] == "published"
    tg = by["api.telegram.org"]["json"]
    assert tg["chat_id"] == "@chan" and "Blog headline" in tg["text"] and "https://dev.to/me/post" in tg["text"]


def test_drafts_when_not_live_and_telegram_stays_silent(monkeypatch):
    from blogwriter.publish import post_all
    sent = []
    _fake_posting(monkeypatch, sent)
    done = post_all(_publish_settings(publish_live=False), BLOG, ARTICLE, META, log=lambda m: None)
    assert len(done) == 4 and not [u for u, _ in sent if "telegram" in u]
    by = {u.split("/")[2]: kw for u, kw in sent}
    assert by["dev.to"]["json"]["article"]["published"] is False
    assert "createDraft" in by["gql.hashnode.com"]["json"]["query"]
    assert by["wp.example"]["json"]["status"] == "draft" and by["ghost.example"]["json"]["posts"][0]["status"] == "draft"


def test_one_platform_failing_does_not_stop_the_others_and_unconfigured_ones_are_skipped(monkeypatch):
    from blogwriter.config import Settings
    from blogwriter.publish import post_all
    sent, logs = [], []
    _fake_posting(monkeypatch, sent, fail=("dev.to",))
    done = post_all(_publish_settings(), BLOG, ARTICLE, META, log=logs.append)
    assert "Dev.to" not in done and {"Hashnode", "WordPress", "Ghost"} <= set(done)
    assert any("Dev.to FAILED" in m for m in logs)
    sent.clear()
    assert post_all(Settings(), BLOG, ARTICLE, META, log=logs.append) == {} and sent == []


def test_ghost_admin_token_is_a_valid_hs256_jwt():
    import base64, hashlib, hmac, json as _json
    from blogwriter.publish import _ghost_token
    secret = "ab" * 16
    head, payload, sig = _ghost_token(f"kid1:{secret}").split(".")
    pad = lambda s: s + "=" * (-len(s) % 4)
    assert _json.loads(base64.urlsafe_b64decode(pad(head))) == {"alg": "HS256", "typ": "JWT", "kid": "kid1"}
    assert _json.loads(base64.urlsafe_b64decode(pad(payload)))["aud"] == "/admin/"
    want = hmac.new(bytes.fromhex(secret), f"{head}.{payload}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(pad(sig)) == want


def test_index_drops_names_that_appear_in_most_chapters_and_merges_possessives():
    from blogwriter.pipeline import index_md
    chapters = [f"## C{i}\n\nTalks held in {n}, said analysts. Officials in Tehran agreed. The {n}'s view."
                for i, n in enumerate(["Oman"] * 2 + ["Cairo"] * 4, 1)]
    chapters[0] += " Then the Nile Delta flooded, and the Nile Delta stayed wet."
    idx = index_md(chapters)
    assert "**Tehran**" not in idx                    # in all 6 chapters: too general to index
    assert "**Oman** — chapters 1, 2" in idx and "**Nile Delta**" in idx and "Oman’s" not in idx


def test_closing_chapter_title_is_not_repeated_in_its_body():
    from blogwriter.writer import Writer

    class Echo:
        def complete(self, *a, **k):
            return "## Summary and Conclusion\n\n**Summary and Conclusion**\n\n- **One** - a finding about T."
    w = Writer(Echo(), log=lambda m: None)
    out = w.conclusion(_dossier(), [{"title": "One"}], ["## One\n\nText about T."], __import__("blogwriter.config", fromlist=["MODES"]).MODES["fast"])
    assert out.count("Summary and Conclusion") == 1 and out.startswith("## Summary and Conclusion\n\n- **One**")


def test_zip_run_bundles_existing_files_only(tmp_path):
    import zipfile
    from blogwriter.storage import zip_run
    (tmp_path / "documentary_report.pdf").write_bytes(b"%PDF-1.4 x")
    (tmp_path / "blog.md").write_text("# b", encoding="utf-8")
    name = zip_run(str(tmp_path), ["documentary_report.pdf", "blog.md", "article.md"])
    assert name == tmp_path.name + ".zip"
    with zipfile.ZipFile(tmp_path / name) as z:
        assert sorted(z.namelist()) == ["blog.md", "documentary_report.pdf"]
        assert z.read("documentary_report.pdf") == b"%PDF-1.4 x"


def test_gumroad_price_is_automatic_unless_fixed(monkeypatch):
    from blogwriter.config import Settings
    from blogwriter.gumroad import parse_price
    monkeypatch.delenv("GUMROAD_PRICE", raising=False)
    assert Settings().gumroad_price == "auto" and Settings.from_env().gumroad_price == "auto"
    assert parse_price("99 INR") == (99.0, "inr") and parse_price("3.90 usd") == (3.9, "usd")
    assert parse_price("149") == (149.0, "inr") and parse_price("nonsense") == (99.0, "inr")


def test_stock_phrases_detected_as_whole_words_only():
    from blogwriter.writer import stock_phrases
    assert set(stock_phrases("Moreover, this pivotal deal will delve into the landscape of trade.")) >= \
        {"moreover", "pivotal", "delve", "landscape of"}
    assert stock_phrases("The harnessed horse ran. Fostering is fine? Notablyx.") == []   # no partial-word hits


def test_plain_words_simplifies_prose_but_not_headings_or_quotes():
    from blogwriter.writer import plain_words
    text = ("## Moreover, a heading — kept\n\nThey utilised the port. Moreover, talks commenced on Monday — "
            "late.\n\n> \"We will utilise every tool\" - Minister")
    out = plain_words(text)
    assert out.startswith("## Moreover, a heading — kept")
    assert "They used the port. Talks started on Monday, late." in out
    assert "utilise every tool" in out          # a quotation is never altered


def test_key_findings_carry_counted_confidence_labels():
    from blogwriter.pipeline import confidence, key_findings_md
    assert [confidence({"corroboration": c}) for c in (0, 1, 2, 5)] == ["Low", "Moderate", "High", "High"]
    md = key_findings_md(_dossier())
    assert "**High confidence.** Fact one." in md and "(3 independent sources)" in md
    assert "**Low confidence.**" in md and "(1 independent source)" in md and "Confidence is counted" in md


def test_blog_cta_links_product_after_opening_and_at_the_end():
    from blogwriter.pipeline import add_cta, blog_cta
    teaser, closing = blog_cta({"url": "https://x.gumroad.com/l/abc", "published": True}, "99 INR", 9, 41, 18)
    assert "₹99" in closing and "18-page" in closing and "9 chapters" in closing and "41 verified facts" in closing
    out = add_cta("# Headline\n\nFirst paragraph.\n\n## Section\n\nMore.", teaser, closing)
    paras = out.strip().split("\n\n")
    assert paras[0] == "# Headline" and paras[1] == "First paragraph." and paras[2] == teaser
    assert out.rstrip().endswith("(https://x.gumroad.com/l/abc)**") and out.count("x.gumroad.com") == 2


def test_number_check_drops_table_rows_with_untraceable_numbers():
    from blogwriter.writer import strip_unsupported_numbers
    table = ("| Who | How they are affected | When |\n|---|---|---|\n| Farmers | Lost 40% of exports | Now |\n"
             "| Shippers | Paid 999 more per box | Now |\n| Banks | Face new rules | Longer term |")
    out = strip_unsupported_numbers(table, "Farmers lost 40% of their exports.")
    assert "Farmers" in out and "Banks" in out and "999" not in out and out.startswith("| Who |")


def test_impact_table_keeps_only_fact_checked_rows():
    from blogwriter.writer import Writer

    class Tabler:
        def __init__(self):
            self.calls = 0

        def complete(self, prompt, *a, **k):
            self.calls += 1
            rows = ("| Who | How they are affected | When |\n|---|---|---|\n| Farmers | Lost exports | Now |\n"
                    "| Shippers | Pay more | Now |\n| Banks | New rules | Longer term |\n| Ports | Paid 777 | Now |\n"
                    "| Airlines | Rerouted flights | Now |")
            return rows if self.calls == 1 else rows.replace("| Banks | New rules | Longer term |\n", "")
    w = Writer(Tabler(), log=lambda m: None)
    out = w.impact_table(_dossier())
    assert out.splitlines()[0] == "| Who | How they are affected | When |"
    assert "Farmers" in out and "Airlines" in out
    assert "Banks" not in out and "777" not in out             # removed by the fact-check and by the number check
    assert out.count("\n") == 4                                # header, separator, three rows

    class TooFew(Tabler):
        def complete(self, prompt, *a, **k):
            return "| Who | How they are affected | When |\n|---|---|---|\n| Farmers | Lost exports | Now |"
    assert Writer(TooFew(), log=lambda m: None).impact_table(_dossier()) == ""


def test_brief_lines_get_callout_class_in_html():
    from blogwriter.render import to_html
    md = "# T\n\n## One\n\n**In brief:** The main point.\n\nBody text.\n"
    html = to_html(md, "T")
    assert "<p class=\"brief\"><strong>In brief:</strong>" in html


def test_groq_keys_are_rotated_per_request_but_provider_order_is_kept():
    from blogwriter import llm as L
    from blogwriter.config import Settings
    c = L.LLMClient(Settings(), log=lambda m: None)
    eps = [("groq#1", 1), ("groq#2", 2), ("groq#3", 3), ("nvidia:m#1", 4), ("ollama", 5)]
    firsts = []
    for turn in range(1, 5):
        c._turn = turn
        order = [n for n, _ in c._rotated(eps)]
        assert order[3:] == ["nvidia:m#1", "ollama"] and sorted(order[:3]) == ["groq#1", "groq#2", "groq#3"]
        firsts.append(order[0])
    assert firsts == ["groq#2", "groq#3", "groq#1", "groq#2"]


def test_limit_detail_names_the_limit_without_the_org_id():
    from blogwriter.llm import limit_detail
    body = ('{"error":{"message":"Rate limit reached for model `openai/gpt-oss-20b` in organization `org_01abc` '
            'service tier `on_demand` on tokens per minute (TPM): Limit 8000, Used 7100, Requested 1900. '
            'Please try again in 7.5s."}}')
    out = limit_detail(body)
    assert out == "TPM: used 7100 + requested 1900 of 8000" and "org_" not in out


def test_page_target_sizes_the_report():
    from blogwriter.config import MODES, mode_for_pages
    assert mode_for_pages(3).name == "fast" and mode_for_pages(5).name == "standard"
    assert mode_for_pages(40).name == "deep"
    m = mode_for_pages(20)
    assert m.chapters == 14 and m.chapter_words == MODES["standard"].chapter_words
    small, big = mode_for_pages(10), mode_for_pages(40)
    assert small.chapters * small.chapter_words < m.chapters * m.chapter_words < big.chapters * big.chapter_words
    assert 3 <= mode_for_pages(1).chapters and mode_for_pages(200).chapters == 16


def test_new_providers_are_used_only_with_keys_and_rotate_per_provider(monkeypatch):
    import requests
    from blogwriter import llm as L
    from blogwriter.config import Settings
    s = Settings(groq_keys=["g1"], vaaya_keys=["c1", "c2"], gemini_keys=["m1"], github_keys=["t1"],
                 providers=["groq", "vaaya", "gemini", "openrouter", "github"])
    c = L.LLMClient(s, log=lambda m: None)
    names = [n for n, _ in c._endpoints()]
    assert names == ["groq#1", "vaaya#1", "vaaya#2", "gemini#1", "github#1"]      # no OpenRouter keys
    c._turn = 1
    assert [n for n, _ in c._rotated(c._endpoints())][1:3] == ["vaaya#2", "vaaya#1"]

    sent = []

    class Resp:
        status_code, text = 200, ""

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}
    monkeypatch.setattr(requests, "post", lambda url, **kw: (sent.append((url, kw["json"])), Resp())[1])
    dict(c._endpoints())["github#1"]("", "hi", 8000, 0.2)
    dict(c._endpoints())["gemini#1"]("", "hi", 1000, 0.2)
    assert "models.github.ai" in sent[0][0] and sent[0][1]["max_tokens"] == 4000       # the free tier's cap
    assert "generativelanguage" in sent[1][0] and sent[1][1]["reasoning_effort"] == "low"


def test_usage_is_counted_per_provider_and_groq_leads_by_default(monkeypatch):
    import requests
    from blogwriter import llm as L
    from blogwriter.config import Settings
    assert Settings().providers[0] == "groq"
    c = L.LLMClient(Settings(vaaya_keys=["c1", "c2"], providers=["vaaya"]), log=lambda m: None)

    class Resp:
        status_code, text = 200, ""

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
                    "usage": {"total_tokens": 120}}
    monkeypatch.setattr(requests, "post", lambda url, **kw: Resp())
    c.complete("a")
    c.complete("b")
    assert c.usage == {"vaaya": {"calls": 2, "tokens": 240}}       # both keys counted under one provider


def test_reader_level_and_niche_reach_the_writer_and_bad_inputs_are_refused():
    import pytest
    from blogwriter.pipeline import BlogPipeline, PipelineError
    from blogwriter.writer import audience
    assert audience() == ""
    text = audience("advanced", "upsc")
    assert "UPSC" in text and "expert" in text
    p = BlogPipeline.__new__(BlogPipeline)
    with pytest.raises(PipelineError):
        BlogPipeline.run(p, "x", lang="fr")
    with pytest.raises(PipelineError):
        BlogPipeline.run(p, "x", source="tweets")


def test_a_video_run_makes_only_the_video_no_report_and_no_report_email(tmp_path, monkeypatch):
    monkeypatch.setenv("MIN_FACTS", "1")          # the few facts of this fake research are enough here
    from types import SimpleNamespace
    from blogwriter import pipeline as P
    from blogwriter.config import Settings
    from blogwriter.news import Article
    sent, written, made = [], [], []
    monkeypatch.setattr(P, "send_email", lambda *a, **k: sent.append(a[1]) or True)
    p = P.BlogPipeline.__new__(P.BlogPipeline)
    # STUDY_NOTES=off: a video run makes only the video (with notes on, the default, it also writes the notes)
    p.s, p.log = Settings(output_dir=str(tmp_path), study_notes=False), lambda m: None
    p.llm = SimpleNamespace(last_endpoint="x", usage={})
    p.history = SimpleNamespace(add=lambda *a: None)
    p.news = SimpleNamespace(pool=None)
    art = Article(title="Central limit theorem", url="https://en.wikipedia.org/wiki/Central_limit_theorem",
                  source="Wikipedia", published=None, description="d", api="topic")
    dossier = SimpleNamespace(facts=[{"claim": "c"}], sources=[{"url": "u"}], rejected=0, to_dict=lambda: {"facts": [], "sources": []})
    p.researcher = SimpleNamespace(seed=lambda t: (art, "text " * 200), run=lambda *a, **k: dossier)
    p.writer = SimpleNamespace(reader="", plan_documentary=lambda *a: written.append("report") or [])
    monkeypatch.setattr(P, "scaled_mode", lambda m, d: m)
    import blogwriter.video as V
    monkeypatch.setattr(V.VideoMaker, "__init__", lambda self, *a: None)
    monkeypatch.setattr(V.VideoMaker, "make", lambda self, d, **k: made.append(d) or {"long": "x.mp4"})
    r = P.BlogPipeline.run(p, "Central Limit Theorem", source="topic", publish=False, video=True, style="education")
    assert written == [] and sent == [] and made == [r["dir"]] and r["report"] is False
    assert sorted(os.listdir(r["dir"])) == ["candidates.json", "metadata.json", "research.json"]
    meta = json.load(open(os.path.join(r["dir"], "metadata.json"), encoding="utf-8"))
    assert meta["title"] == "Central limit theorem" and meta["verified_facts"] == 1 and meta["source"] == "topic"
    # publishing (Gumroad, blogs) needs the report, and --report asks for it: then the report is written
    for kw in ({"publish": True}, {"publish": False, "report": True}):
        written.clear()
        try:
            P.BlogPipeline.run(p, "Central Limit Theorem", source="topic", video=True, **kw)
        except Exception:
            pass                                   # the fake writer stops right after planning the report
        assert written == ["report"]


def test_topic_seed_prefers_a_relevant_encyclopedia_page_then_the_web(monkeypatch):
    from blogwriter import research as R
    r = R.Researcher(llm=None, log=lambda m: None)
    lead = "India and the Maldives have close relations shaped by trade, tourism and security. " * 10
    monkeypatch.setattr(R, "wikipedia_leads", lambda q, n: [("India–Maldives relations",
                                                             "https://en.wikipedia.org/wiki/IM", lead)])
    article, text = r.seed("india maldives relations")
    assert article.url.endswith("/IM") and text == lead and article.api == "topic"
    assert article.title == "India maldives relations"

    monkeypatch.setattr(R, "wikipedia_leads", lambda q, n: [("Cricket", "https://en.wikipedia.org/wiki/C", "A bat and ball game. " * 40)])
    monkeypatch.setattr(R, "web_search", lambda q, n: [R.Source("Maldives india ties", "https://reddit.com/x", "s"),
                                                       R.Source("India Maldives relations explained",
                                                                "https://news.example/im", "india maldives")])
    monkeypatch.setattr(R, "fetch_text", lambda url, limit: "Full page text. " * 50)
    article, text = r.seed("india maldives relations")
    assert article.url == "https://news.example/im" and text.startswith("Full page")


def test_translation_keeps_a_failed_section_in_english_and_headings_are_read_back():
    from blogwriter.llm import LLMError
    from blogwriter.pipeline import heading_of
    from blogwriter.writer import Writer

    class FakeLLM:
        def complete(self, prompt, **kw):
            if "SECOND" in prompt:
                raise LLMError("down")
            return "## అనువాదం\n\nతెలుగు వచనం ఇక్కడ ఉంది మరియు ఇది పొడవుగా ఉంది"
    w = Writer(FakeLLM(), log=lambda m: None)
    assert w.translate("anything", "en") == "anything"
    out = w.translate("## First\n\nSome text here.\n\n## SECOND\n\nMore text here.", "te")
    assert out.startswith("## అనువాదం") and "## SECOND\n\nMore text here." in out
    assert heading_of(out, "x") == "అనువాదం" and heading_of("no heading", "fallback") == "fallback"


def test_video_captions_are_split_and_timed_and_srt_is_well_formed():
    from blogwriter.video import chunks, srt
    lines = chunks("one two three four five six seven eight", 10.0, 14.0, 15)
    assert [l[2] for l in lines] == ["one two three", "four five six", "seven eight"]
    assert lines[0][0] == 10.0 and abs(lines[-1][1] - 14.0) < 1e-9
    assert srt([(61.5, 62.25, "hi")]) == "1\n00:01:01,500 --> 00:01:02,250\nhi\n"


def test_video_script_keeps_only_verified_numbers_and_adds_the_closing_scene():
    from blogwriter.config import Settings
    from blogwriter.video import VideoMaker

    class FakeLLM:
        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            return {"title": "T", "thumb_text": "Big deal", "description": "D", "tags": ["a"],
                    "scenes": [{"kind": "hook", "narration": "A 115 billion dollar deal.", "number": "$115B",
                                "subjects": ["Marvell Technology"], "facts": [1]},
                               {"kind": "fact", "narration": "Shares rose 7 percent. It was big.", "number": "7%",
                                "subjects": [], "facts": [1]},
                               {"kind": "fact", "narration": "Talks began in 2024.", "number": "", "facts": []},
                               {"kind": "quote", "narration": "He said it fits.", "number": "", "facts": [1]},
                               {"kind": "fact", "narration": "Lumentum makes optics.", "number": "", "facts": []},
                               {"kind": "map", "narration": "Both firms are American.", "countries": ["USA"]}],
                    "short": [{"scene": 0, "narration": "A 115 billion dollar deal."}, {"scene": 9, "narration": "x"}]}

    facts = [{"claim": "Marvell agreed to buy Lumentum for $115 billion", "quote": "", "source": "1"}]
    sources = [{"url": "https://www.reuters.com/x"}]
    from blogwriter import video
    plain = VideoMaker(Settings(), FakeLLM(), log=lambda m: None).script("T", facts, sources)
    # DESCRIPTION_REPORT off (the default): the description has no links, so the outro never points there
    assert plain["scenes"][-1]["kicker"] == "Subscribe" and not video.POINTS_DOWN.search(plain["scenes"][-1]["narration"])
    assert "Adyora" in plain["scenes"][-1]["narration"] and "on Adyora" in plain["short"][-1]["narration"]
    plan = VideoMaker(Settings(description_report=True), FakeLLM(), log=lambda m: None).script("T", facts, sources)
    narr = [s["narration"] for s in plan["scenes"]]
    assert plan["scenes"][0]["number"] == "$115B" and plan["scenes"][0]["source"] == "reuters.com"
    assert plan["scenes"][1]["number"] == "" and narr[1] == "It was big."      # 7 is not a verified number
    assert "Talks began in 2024." not in narr                                   # nor is 2024
    assert plan["scenes"][-1]["kind"] == "outro" and "every source is linked" in narr[-1]
    assert plan["scenes"][-1]["kicker"] == "Sources below" and "report" not in narr[-1]     # no report to promise
    assert [b["scene"] for b in plan["short"]] == [0, len(plan["scenes"]) - 1]   # bad index dropped, ending added
    sold = VideoMaker(Settings(description_report=True), FakeLLM(), log=lambda m: None).script("T", facts, sources,
                                                                                               report=True)
    assert "every source linked" in sold["scenes"][-1]["narration"] and "verified facts" not in sold["scenes"][-1]["narration"] and sold["scenes"][-1]["kicker"] == "Full report below"


def test_posting_guide_lists_the_sources_and_only_the_languages_made():
    from blogwriter.video import posting_guide
    plan = {"title": "T", "tags": ["a"]}
    srcs = [{"url": "https://a.org/x"}, {"url": "https://b.com/y"}, {"url": "https://a.org/x"}, {"url": ""}]
    guide = posting_guide(plan, {"en": ["line", "Title", "Desc"]}, 1, [], "", {"sources": 2, "verified_facts": 3},
                          srcs, linked=True)
    assert "Add language" not in guide and "short_en.mp4" in guide
    assert guide.count("- https://a.org/x") == 1 and "- https://b.com/y" in guide
    # by default (DESCRIPTION_REPORT off) the description carries no links at all, and gets hashtags
    plain = posting_guide({"title": "T", "tags": ["standard deviation", "a"]}, {"en": ["line", "Title", "Desc"]}, 1, [],
                          "", {"sources": 2, "verified_facts": 3}, srcs)
    assert "http" not in plain and "#StandardDeviation" in plain and "Short title: Title #Shorts" in plain


def test_video_translation_must_keep_the_line_count_or_the_language_is_skipped():
    from blogwriter.config import Settings
    from blogwriter.video import VideoMaker

    class FakeLLM:
        def __init__(self, reply):
            self.reply = reply

        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            return self.reply

    good = VideoMaker(Settings(), FakeLLM(["एक", "दो"]), log=lambda m: None)
    assert good.translate_lines(["one", "two"], "hi") == ["एक", "दो"]
    bad = VideoMaker(Settings(), FakeLLM(["एक"]), log=lambda m: None)
    assert bad.translate_lines(["one", "two"], "hi") is None


def test_video_scene_visuals_need_verified_data_or_fall_back_to_a_photo():
    from blogwriter.video import check_scene
    allowed = "Marvell paid $115 billion in 2024; revenue rose 46% in 2025 and 13% in 2026"
    quotes = "we are building the future of light"
    countries = {"india": "India", "united states of america": "United States of America"}
    stat = check_scene({"kind": "stat", "number": "$115B", "label": "deal value", "headline": "A huge bet"}, allowed,
                       quotes, countries)
    assert stat["kind"] == "stat" and stat["number"] == "$115B"
    assert check_scene({"kind": "stat", "number": "$999B"}, allowed, quotes, countries)["kind"] == "photo"
    cmp = check_scene({"kind": "compare", "items": [{"label": "2025", "display": "46%"}, {"label": "2026", "display": "13%"},
                                                    {"label": "x", "display": "77%"}]}, allowed, quotes, countries)
    assert cmp["kind"] == "compare" and [i["value"] for i in cmp["items"]] == [46.0, 13.0]   # 77% is not verified
    tl = check_scene({"kind": "timeline", "events": [{"date": "2024", "label": "deal"}, {"date": "2025", "label": "growth"},
                                                     {"date": "2031", "label": "invented"}]}, allowed, quotes, countries)
    assert tl["kind"] == "photo"                                   # only two verified dates left
    m = check_scene({"kind": "map", "countries": ["USA", "India", "Atlantis"]}, allowed, quotes, countries)
    assert m["countries"] == ["United States of America", "India"]
    q = check_scene({"kind": "quote", "quote": "We are building the future of light.", "speaker": "CEO"}, allowed,
                    quotes, countries)
    assert q["kind"] == "quote" and q["speaker"] == "CEO"
    assert check_scene({"kind": "quote", "quote": "Made up words here"}, allowed, quotes, countries)["kind"] == "photo"
    assert check_scene({"kind": "quote", "quote": "We are building the future of light.", "speaker": "Wikipedia"},
                       allowed, quotes, countries)["kind"] == "photo"           # an encyclopedia line is no quote
    h = check_scene({"kind": "photo", "headline": "A $300B rival appears", "highlight": "rival"}, allowed, quotes, countries)
    assert "$300B" not in h["headline"] and h["highlight"] == "rival"


def test_video_timeline_overlaps_scenes_by_the_transition():
    from blogwriter.video import FPS, TRANSITION, timeline
    frames, starts, total = timeline([2.0, 0.0, 3.0], ["hook", "chapter", "photo"])
    assert frames[1] == 75 and starts[1] == frames[0] - TRANSITION
    assert total == sum(frames) - 2 * TRANSITION and frames[0] >= 2 * FPS + TRANSITION


def test_video_charts_are_drawn_only_as_the_verified_figures_allow():
    from blogwriter.video import check_scene
    allowed = "Revenue was $4.5B in 2022, $5.9B in 2023 and $7.1B in 2024; data centers are 74% and carriers 12%"
    chk = lambda sc: check_scene(sc, allowed, "", {})
    line = chk({"kind": "line", "items": [{"label": "2022", "display": "$4.5B"}, {"label": "2023", "display": "$5.9B"},
                                          {"label": "2024", "display": "$7.1B"}]})
    assert line["kind"] == "line" and [i["value"] for i in line["items"]] == [4.5, 5.9, 7.1]
    # an invented year label drops its point, and two points are not a trend: they become a comparison
    short = chk({"kind": "line", "items": [{"label": "2022", "display": "$4.5B"}, {"label": "2031", "display": "$5.9B"},
                                           {"label": "2024", "display": "$7.1B"}]})
    assert short["kind"] == "compare" and len(short["items"]) == 2
    donut = chk({"kind": "donut", "items": [{"label": "Data centers", "display": "74%"}, {"label": "Carriers", "display": "12%"}]})
    assert donut["kind"] == "donut"
    mixed = chk({"kind": "bars", "items": [{"label": "Revenue", "display": "$7.1B"}, {"label": "Share", "display": "74%"},
                                           {"label": "Other", "display": "12%"}]})
    assert mixed["kind"] == "kpis"                      # different units cannot share one axis
    steps = chk({"kind": "steps", "items": [{"label": "Chip sends data"}, {"label": "Laser makes light"},
                                            {"label": "Fiber carries it"}]})
    assert steps["kind"] == "steps" and len(steps["items"]) == 3
    assert chk({"kind": "steps", "items": [{"label": "one"}, {"label": "two"}]})["kind"] == "photo"


def test_video_plan_shapes_the_script_and_acts_become_stings():
    from blogwriter.config import Settings
    from blogwriter.video import KICKERS, VideoMaker, check_brief

    brief = check_brief({"style": "story", "structure": "a mystery told clue by clue", "minutes": 4, "maths": True,
                         "acts": [{"title": "The missing ship", "job": "set up the mystery"}],
                         "opening": "Start on the empty harbour."}, "auto")
    assert brief["style"] == "story" and brief["minutes"] == 4 and brief["maths"]
    assert check_brief(None, "education")["style"] == "education"          # a failed plan keeps the asked style
    assert check_brief({"minutes": "lots"}, "news")["minutes"] == 4.0
    assert check_brief({"minutes": "lots"}, "education")["minutes"] == 10 and check_brief({"minutes": 30}, "auto")["minutes"] == 20

    class FakeLLM:
        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            if prompt.startswith(("These are the narration lines", "You are the comedy writer")):      # the lengthening pass: lines kept as they are
                return {"lines": json.loads(prompt.split("Lines (JSON): ", 1)[1].split("\n")[0])}
            if "MORE vertical Shorts" in prompt:
                return {"shorts": []}
            assert "Lemmino" in prompt and "clue by clue" in prompt and "Start on the empty harbour." in prompt
            assert "MATHS INTUITION" in prompt and r"\frac{1}{n}" in prompt and "28 to 40 scenes" in prompt
            assert "{shape}" not in prompt and "{shots}" not in prompt and "{{" not in prompt
            return {"title": "T", "thumb_text": "x", "description": "D", "tags": [],
                    "outro": "So the ship was never lost. Every source is in the description, so check it yourself.",
                    "scenes": [{"kind": "hook", "narration": "Why does light win?"},
                               {"kind": "chapter", "narration": "Part one.", "headline": "The idea"},
                               {"kind": "photo", "narration": "Light is fast."},
                               {"kind": "photo", "narration": "Copper is slow.", "act": "How it works"},
                               {"kind": "photo", "narration": "So data goes optical."},
                               {"kind": "photo", "narration": "That is the answer."}],
                    "short": []}

    # this plan's outro points at the description, which only DESCRIPTION_REPORT=on allows
    plan = VideoMaker(Settings(description_report=True), FakeLLM(), log=lambda m: None).script("T", [], [], brief=brief)
    kicker = plan["scenes"][1]["chapter"]["kicker"]
    assert [s["narration"] for s in plan["scenes"]][:2] == ["Why does light win?", "Light is fast."]   # no title shot
    assert plan["scenes"][1]["chapter"]["title"] == "The idea" and kicker in [k(0) for k in KICKERS]
    assert plan["scenes"][2]["chapter"]["kicker"] != kicker and "chapter" not in plan["scenes"][3]
    assert plan["scenes"][-1]["narration"].startswith("So the ship was never lost.")


def test_every_video_gets_its_own_readable_design():
    from blogwriter import design

    good = {"palette": {"bg": "#0b1020", "panel": "#131a30", "line": "#2a3352", "text": "#f5f3ee", "muted": "#9aa3b8",
                        "accent": "#ffb000", "hot": "#ff5a5f", "cool": "#3ec9f0", "violet": "#a77bff"},
            "display": "Fraunces", "body": "Inter", "upper": False, "background": "waves",
            "cuts": ["iris", "sweep", "nope"], "pace": "calm"}
    d = design.check(good)
    assert d and d["named_cuts"] == ["iris", "sweep"] and d["cuts"] == d["fx"]["transitions"] and not d["light"] and d["speed"] < 1 and d["weight"] == 700
    faint = design.check({**good, "palette": {**good["palette"], "text": "#20263a", "accent": "#3a2a10"}})
    assert design.contrast(faint["text"], faint["bg"]) >= 7 and design.contrast(faint["accent"], faint["bg"]) >= 3
    assert design.check({**good, "palette": {**good["palette"], "panel": "#ffffff"}}) is None    # cards vanish
    assert design.check({**good, "body": "Lora"})["body"] == "Lora"
    assert design.check({**good, "body": "BebasNeue"}) is None                                   # not a luxury face (and one weight only)
    assert design.check({**good, "display": "Comic Sans"}) is None and design.check("no") is None
    looks = set()
    for k in range(40):                     # the fallback is new every time and always passes the same checks
        g = design.generate(f"title {k}")
        raw = {"palette": {c: g[c] for c in design.COLOURS}, "display": g["display"], "body": g["body"],
               "background": g["back"], "cuts": g["named_cuts"], "pace": g["pace"]}
        assert design.check(raw), g
        looks.add((g["bg"], g["display"], g["back"]))
    assert len(looks) == 40
    logs = []
    got = design.design(lambda *a, **k: good, "T", "story", "", logs.append)
    assert got["source"] == "designed" and logs
    boom = design.design(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")), "T", "story", "", logs.append)
    assert boom["source"] == "generated"


def test_graphics_take_the_nearest_real_icon():
    from blogwriter import graphics
    assert graphics.icon("chart line") == "chart-line" and graphics.icon("brain") == "brain"
    assert graphics.icon("conditional-probability") == "dice-5"              # an idea word names its icon
    assert graphics.icon("valley-icon", "Error valley") == "mountain" and graphics.icon("", "Advertising") == "megaphone"
    assert graphics.icon("xqzv", "zzz") == "sparkles"
    every = graphics.all_icons()
    assert not [n for n in graphics.ICONS | set(graphics.CONCEPTS.values()) if n not in every]


def test_video_dubbed_lines_are_sped_up_to_fit_the_english_picture():
    from blogwriter.sound import mix_filter
    graph, _ = mix_filter([0.2, 3.0], [], [], [1.25, 1.0])
    assert "atempo=1.250,adelay=delays=200" in graph and graph.count("atempo") == 1




def test_graphics_are_checked_timed_and_translated():
    from blogwriter import graphics
    from blogwriter.video import _verified, on_screen, with_text
    scenes = [
        {"kind": "photo", "headline": "Your phone pays the shop", "number": "", "label": "", "kicker": "", "quote": "",
         "narration": "Your phone sends money through NPCI to the shop in two seconds."},
        {"kind": "stat", "headline": "UPI dominates", "number": "84%", "label": "of digital payments", "kicker": "",
         "quote": "", "narration": "UPI carries 84% of digital payments."},
        {"kind": "photo", "headline": "Same again", "number": "", "label": "", "kicker": "", "quote": "",
         "narration": "Phones and shops again."},
        {"kind": "bars", "headline": "Not eligible", "number": "", "label": "", "kicker": "", "quote": "", "narration": "x"},
    ]
    flow = {"type": "flow", "nodes": [{"icon": "smartphone", "label": "Your phone"}, {"icon": "network", "label": "NPCI"},
                                      {"icon": "store", "label": "The shop"}]}
    reply = [{"scene": 0, **flow}, {"scene": 1, "type": "grid", "icon": "users"}, {"scene": 2, **flow},
             {"scene": 3, **flow},
             {"scene": 0, "type": "flow", "nodes": [{"icon": "not-an-icon", "label": "x"}]}]
    assert graphics.assign(scenes, reply, _verified, lambda m: None) == 3
    assert scenes[1]["graphic"] == {"type": "grid", "icon": "users", "number": "84%", "label": "of digital payments"}
    assert "graphic" not in scenes[3]                                  # charts keep their templates
    assert graphics.check({"type": "versus", "nodes": [{"icon": "user", "label": "500 rivals"},
                                                       {"icon": "user", "label": "B"}]}, scenes[0], _verified) is None
    # a single-concept shot (the model picked a flow but gave one grounded step) is kept as a one-node highlight,
    # not dropped to plain text; a comparison with only one side is still dropped
    one = graphics.check({"type": "flow", "nodes": [{"icon": "store", "label": "The shop"}]}, scenes[0], _verified)
    assert one == {"type": "flow", "nodes": [{"icon": "store", "label": "The shop"}]}
    spot = graphics.check({"type": "spotlight", "center": {"icon": "network", "label": "NPCI"}, "nodes": []}, scenes[0], _verified)
    assert spot == {"type": "flow", "nodes": [{"icon": "network", "label": "NPCI"}]}
    words = [(0.0, 0.3, "Your"), (0.3, 0.7, "phone"), (0.7, 1.0, "sends"), (1.0, 1.2, "money"), (1.2, 1.6, "through"),
             (1.6, 2.0, "NPCI"), (2.0, 2.2, "to"), (2.2, 2.4, "the"), (2.4, 2.8, "shop")]
    g = graphics.timed(scenes[0]["graphic"], scenes[0]["headline"], words, 120, 30, 6)
    assert [n["at"] for n in g["nodes"]] == [12, 51, 75] and "at" not in scenes[0]["graphic"]["nodes"][0]
    texts = on_screen(scenes[0])
    assert texts[-3:] == ["Your phone", "NPCI", "The shop"]
    hindi = with_text(scenes[0], texts[:-3] + ["आपका फ़ोन", "एनपीसीआई", "दुकान"])
    assert [n["label"] for n in hindi["graphic"]["nodes"]] == ["आपका फ़ोन", "एनपीसीआई", "दुकान"]


def test_queue_adds_plans_and_retries_topics(tmp_path, monkeypatch):
    from blogwriter import videoqueue as queue
    monkeypatch.setattr(queue, "QUEUE", str(tmp_path / "topics.jsonl"))
    monkeypatch.setattr(queue, "DONE", str(tmp_path / "done.jsonl"))
    assert queue.split_topics(" Linear regression ;; the Titanic\nlinear REGRESSION ") == \
        ["Linear regression", "the Titanic"]
    new = queue.add(["Linear regression", "The Titanic"], style="education", level="basic")
    assert [i["source"] for i in new] == ["topic", "topic"] and queue.add(["linear regression"]) == []
    jobs = queue.plan(["geopolitics", "technology"], take=1)
    assert [j["topic"] for j in jobs] == ["geopolitics", "technology", "Linear regression"]
    assert jobs[0]["style"] == "news" and jobs[0]["publish"] and jobs[2]["style"] == "education"
    first = new[0]["id"]
    assert [queue.done(first, ok=False) for _ in range(2)] == ["retry", "retry"]
    assert queue.done(first, ok=False) == "gave up" and [i["topic"] for i in queue.read()] == ["The Titanic"]
    assert queue.done(new[1]["id"], ok=True) == "made" and queue.read() == []
    assert [d["status"] for d in queue.read(queue.DONE)] == ["gave up", "made"]
    assert queue.done("nope", ok=True) == "missing"


def test_graph_expressions_are_parsed_safely_and_checked():
    from blogwriter import mathexpr
    f = mathexpr.compile_expr("a*x^2 - 2*sin(pi*x) + exp(-x^2/2)")
    assert abs(f(1.0, 2.0) - (2 - 0 + 2.718281828 ** -0.5)) < 1e-6
    assert mathexpr.compile_expr("-x^2")(3, 0) == -9
    for bad in ("__import__('os')", "x y", "2x", "sin x", "x +", "foo(x)", "open(x)", ""):
        try:
            mathexpr.compile_expr(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    g = mathexpr.check_graph({"curves": [{"fn": "a*x^2", "tex": "y=ax^2"}, {"fn": "nope(x)"}], "x": [-3, 3],
                              "param": {"from": 0.5, "to": 2}, "mark": "tangent"})
    assert g == {"curves": [{"fn": "a*x^2", "tex": "y=ax^2"}], "x": [-3.0, 3.0], "mark": "tangent",
                 "param": {"from": 0.5, "to": 2.0}}
    assert mathexpr.check_graph({"curves": [{"fn": "1/(x-x)"}], "x": [0, 1]}) is None     # never finite
    assert mathexpr.check_graph({"curves": [{"fn": "x"}], "x": [2, 1]}) is None
    assert "param" not in mathexpr.check_graph({"curves": [{"fn": "exp(x)"}], "x": [0, 2], "param": {"from": 1, "to": 2}})


def test_derive_and_graph_shots_are_checked_timed_and_translated():
    from blogwriter import graphics
    from blogwriter.video import check_scene, on_screen, with_text
    base = {"narration": "n", "headline": "", "kicker": ""}
    d = check_scene({**base, "kind": "derive", "steps": [{"tex": "J = (y - wx)^2", "note": "the cost"},
                                                        "\frac{dJ}{dw} = -2x(y - wx)", {"tex": "\href{x}{y}"}]},
                    "", "", set())
    assert d["kind"] == "derive" and [s["note"] for s in d["steps"]] == ["the cost", ""]
    one = check_scene({**base, "kind": "derive", "steps": [{"tex": "x", "note": "start"}]}, "", "", set())
    assert one["kind"] == "equation" and one["parts"] == [{"tex": "x", "label": "start"}] and "steps" not in one
    assert check_scene({**base, "kind": "derive", "steps": []}, "", "", set())["kind"] == "photo"
    assert check_scene({**base, "kind": "equation", "parts": [{"tex": "w \\leftarrow w - \\alpha g", "label": "step"}]},
                       "", "", set())["kind"] == "equation"
    g = check_scene({**base, "kind": "graph", "graph": {"curves": [{"fn": "x^2", "tex": "y=x^2"}], "x": [-2, 2]},
                     "xlabel": "time", "ylabel": "distance"}, "", "", set())
    assert g["kind"] == "graph" and g["xlabel"] == "time"
    assert check_scene({**base, "kind": "graph", "graph": {"curves": [{"fn": "import os"}]}}, "", "", set())["kind"] == "photo"
    texts = on_screen(d)
    assert texts[-2:] == ["the cost", ""]
    assert [s["note"] for s in with_text(d, texts[:-2] + ["लागत", ""])["steps"]] == ["लागत", ""]
    assert with_text(g, on_screen(g)[:-2] + ["समय", "दूरी"])["ylabel"] == "दूरी"
    steps = graphics.timed_steps([{"tex": "a", "note": ""}, {"tex": "b", "note": "derivative"},
                                  {"tex": "c", "note": ""}], [(0.2, 0.5, "derivative")], 300, 30, 6)
    ats = [s["at"] for s in steps]
    assert ats == sorted(ats) and all(b - a >= 20 for a, b in zip(ats, ats[1:])) and ats[-1] <= 300


def test_lessons_use_type_not_unrelated_stock_photos():
    from blogwriter import graphics
    scenes = [{"kind": "photo", "headline": "Guessing line"}, {"kind": "photo", "headline": "x", "graphic": {"type": "hub"}},
              {"kind": "plot", "headline": "Fit"}, {"kind": "hook", "headline": ""}]
    assert graphics.no_stock_photos(scenes) == 1
    assert scenes[0]["graphic"] == {"type": "kinetic", "nodes": []} and scenes[1]["graphic"]["type"] == "hub"
    assert "graphic" not in scenes[2] and "graphic" not in scenes[3]
    assert graphics.timed(scenes[0]["graphic"], "Guessing line", [], 120, 30, 6)["words"]


def test_nothing_waits_long_for_its_spoken_word():
    from blogwriter import design, graphics
    late = [(5.0, 5.4, "robust"), (6.0, 6.3, "line")]
    parts = graphics.timed_parts([{"tex": "J", "label": "robust loss"}], late, 300, 30, 6)
    assert parts[0]["at"] <= 30
    k = graphics.timed({"type": "kinetic", "nodes": []}, "Can a line predict", late, 300, 30, 6)
    assert max(k["words"]) <= 6 + 16 + 5 * 3 + 3
    pal = {"bg": "#f7fafc", "panel": "#ffffff", "line": "#d0d7de", "text": "#111827", "muted": "#4b5563",
           "accent": "#d92d20", "hot": "#b54708", "cool": "#1570ef", "violet": "#6941c6"}
    d = design.check({"palette": pal, "display": "Inter", "body": "Inter", "background": "stars", "cuts": ["iris", "wipe"]})
    assert d["light"] and d["back"] == "aurora"


def test_unfinished_formulas_are_dropped():
    from blogwriter.video import check_scene, tex_complete
    good = [r"J = \frac{1}{n}\sum_{i=1}^{n}(y_i - \hat{y}_i)^2", r"w \leftarrow w - \alpha \frac{\partial J}{\partial w}",
            r"\hat{y}", "-x"]
    bad = [r"w \leftarrow w - \alpha \frac{\partial}{\partial}", r"\frac{1}{n", "y = ", r"x^{}", r"w \leftarrow"]
    assert all(tex_complete(t) for t in good) and not any(tex_complete(t) for t in bad)
    base = {"narration": "n", "headline": "", "kicker": ""}
    d = check_scene({**base, "kind": "derive", "steps": [{"tex": good[0], "note": "cost"}, {"tex": bad[0], "note": "x"},
                                                        {"tex": good[1], "note": "step"}]}, "", "", set())
    assert [s["tex"] for s in d["steps"]] == [good[0], good[1]]
    e = check_scene({**base, "kind": "equation", "parts": [{"tex": "w", "label": ""}, {"tex": r"\leftarrow", "label": ""}]},
                    "", "", set())
    assert e["kind"] == "photo"


def test_narration_is_speakable_and_typed_hats_are_repaired():
    from blogwriter import graphics
    from blogwriter.video import fix_tex, speakable, word_lines
    assert fix_tex(r"\betâ = (X^{T}X)^{-1}X^{T}y") == r"\hat{\beta} = (X^{T}X)^{-1}X^{T}y"
    assert fix_tex("ŷ = wx + b") == r"\hat{y} = wx + b"
    assert speakable(r"We model the predicted price \hat y as w times x") == "We model the predicted price y hat as w times x"
    assert speakable(r"so \betâ shrinks, and \lambda grows; a rôle") == "so beta hat shrinks, and lambda grows; a rôle"
    assert "\\" not in speakable(r"the cost \frac{1}{n} of it")
    assert speakable("Dengue cases rose") == "den-ghee cases rose"
    assert speakable("Welcome to Adyora.", voice=False) == "Welcome to Adyora."
    assert word_lines([(0, 1, "to"), (1, 2, "adhyora.")], 0, 42)[0][2] == "to Adyora."
    g = graphics.timed({"type": "versus", "nodes": [{"icon": "x", "label": "inflated slope"}, {"icon": "y", "label": "true slope"}]},
                       "", [(9.0, 9.5, "inflated"), (9.6, 10.0, "true")], 400, 30, 6)
    assert all(n["at"] <= 6 + 6 + 240 // 2 + 30 for n in g["nodes"]) and g["nodes"][0]["at"] < 200


def test_grid_graphic_times_its_number():
    from blogwriter import graphics
    g = graphics.timed({"type": "grid", "icon": "users", "number": "46%", "label": "share"}, "", [(2.0, 2.4, "46")],
                       200, 30, 6)
    assert g["at"] == 66


def test_motion_language_is_clamped_and_never_a_preset():
    from blogwriter import design
    fx = design.check_fx({"layers": [{"shape": "star", "count": 500, "size": 9, "speed": "fast", "drift": "orbit",
                                      "opacity": -1, "color": "pink", "blur": 999}],
                          "transitions": [{"shape": "circle", "angle": 400, "blur": 3}], "camera": 50,
                          "text": {"enter": "mask"}, "cards": {"radius": 1000, "fill": "outline"}}, "t")
    L = fx["layers"][0]
    assert L["shape"] in design.SHAPES and L["count"] == 24 and L["size"] == 0.7 and L["drift"] == "orbit"
    assert L["opacity"] == 0.02 and L["color"] in design.FX_COLOURS and L["blur"] == 60
    assert fx["transitions"][0]["shape"] == "circle" and fx["transitions"][0]["angle"] == 60 and len(fx["transitions"]) >= 2
    assert fx["camera"] == 2 and fx["text"]["enter"] == "mask" and fx["cards"] == {**fx["cards"], "radius": 48, "fill": "outline"}
    looks = {str(design.check_fx(None, f"title {k}")) for k in range(30)}
    assert len(looks) == 30                                   # every video its own recipe
    assert design.check_fx(None, "same") == design.check_fx(None, "same")   # and each render of one video identical


def test_thumbnail_uses_the_strongest_visual():
    from blogwriter.video import TRANSITION, hero_shot
    scenes = [{"kind": "hook", "frames": 100, "graphic": {"type": "kinetic"}}, {"kind": "plot", "frames": 150},
              {"kind": "photo", "frames": 120, "graphic": {"type": "hub"}}, {"kind": "graph", "frames": 200}]
    starts = [0, 85, 220, 325]
    assert hero_shot(scenes, starts) == 325 + 200 - TRANSITION - 12           # the graph, fully drawn
    assert hero_shot(scenes[:3], starts) == 85 + 150 - TRANSITION - 12        # else the plot
    assert hero_shot([scenes[0], scenes[2]], [0, 85]) == 85 + 120 - TRANSITION - 12   # else a real graphic
    assert hero_shot([scenes[0]], [0]) is None                                # kinetic type is not a picture


def test_diagrams_are_checked_and_timed_to_their_words():
    from blogwriter import diagram
    from blogwriter.video import _verified, tex_complete
    scene = {"headline": "One outlier drags the line",
             "narration": "When a single outlier appears far above the rest, it drags the whole line toward itself."}
    raw = {"elements": [
        {"type": "dots", "color": "cool", "r": 2.4, "points": [[12, 78], [20, 70], [27, 73], "bad"]},
        {"type": "line", "x1": 8, "y1": 80, "x2": 80, "y2": 40, "move": {"on": "drags", "y2": 26}},
        {"type": "dot", "color": "hot", "x": 188, "y": 12, "r": 3.6, "on": "Outlier,", "glow": {"on": "drags"}},
        {"type": "label", "x": 40, "y": 92, "text": "costs 400 dollars"},          # a number the narration never says
        {"type": "teleport", "x": 1}, {"type": "tex", "x": 50, "y": 50, "tex": r"\frac{1}{"},
        {"type": "icon", "x": 50, "y": 20, "name": "chart line", "size": 99}]}
    d = diagram.check(raw, scene, _verified, tex_complete)
    types = [e["type"] for e in d["elements"]]
    assert types == ["dots", "line", "dot", "icon"]
    dot = d["elements"][2]
    assert dot["x"] == 97 and dot["on"] == "outlier" and dot["glow"] == {"on": "drags"}
    assert d["elements"][1]["move"] == {"on": "drags", "y2": 26.0} and d["elements"][3]["name"] == "chart-line"
    assert d["elements"][3]["size"] == 30 and len(d["elements"][0]["points"]) == 3
    assert diagram.check({"elements": raw["elements"][:2]}, scene, _verified, tex_complete) is None     # too thin
    crowded = {"elements": [{"type": "label", "x": 50, "y": 50, "text": "the whole line"},
                            {"type": "label", "x": 51, "y": 51, "text": "toward itself"}, {"type": "dot", "x": 9, "y": 9}]}
    assert diagram.check(crowded, scene, _verified, tex_complete) is None                         # labels collide
    why = []
    assert diagram.check(crowded, scene, _verified, tex_complete, why) is None
    assert why == ['label "the whole line" and label "toward itself" overlap; move them apart']
    why = []
    diagram.check(raw, scene, _verified, tex_complete, why)
    assert any("costs 400 dollars" in w for w in why) and any("typesets" in w for w in why)
    words = [(0.1 * k, 0.1 * k + 0.08, w) for k, w in enumerate(scene["narration"].split())]
    t = diagram.timed(d, words, 300, 30, 6)
    at = {e["type"]: e["at"] for e in t["elements"]}
    outlier = next(k for k, (_, _, w) in enumerate(words) if w == "outlier")
    assert at["dot"] == min(round(0.1 * outlier * 30) + 6, at["dot"])
    assert t["elements"][1]["move"]["at"] > t["elements"][1]["at"] and "at" not in d["elements"][1]
    assert diagram.texts({"elements": [{"text": "a"}, {"type": "dot"}, {"text": "b"}]}) == ["a", "b"]


def test_diagram_boxes_fit_their_words_and_pieces_never_pile_up():
    from blogwriter import diagram
    from blogwriter.video import _verified, tex_complete
    sc = {"narration": "we show the model an example and the answer", "headline": ""}
    box = {"type": "box", "x": 40, "y": 30, "w": 12, "h": 10, "text": "example"}
    on_top = [box, {"type": "icon", "x": 53, "y": 35, "name": "brain", "size": 12}, {"type": "dot", "x": 10, "y": 10}]
    assert diagram.check({"elements": on_top}, sc, _verified, tex_complete) is None
    apart = [{**box, "x": 10}, {"type": "icon", "x": 53, "y": 35, "name": "brain", "size": 12}, {"type": "dot", "x": 80, "y": 10}]
    d = diagram.check({"elements": apart}, sc, _verified, tex_complete)
    assert d and d["elements"][0]["w"] >= len("example") * 1.45 + 4
    edge = diagram.check({"elements": [{**box, "x": 90, "text": "the answer"}, {"type": "dot", "x": 10, "y": 80},
                                       {"type": "dot", "x": 20, "y": 80}]}, sc, _verified, tex_complete)
    assert edge["elements"][0]["x"] + edge["elements"][0]["w"] <= 97


def test_thumbnail_hero_is_cut_out_by_its_transparency(tmp_path):
    from PIL import Image
    from blogwriter.video import crop_to_content, hero_shot
    im = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    for x in range(100, 300):
        for y in range(80, 120):
            im.putpixel((x, y), (255, 80, 60, 255))
    path = str(tmp_path / "hero.png")
    im.save(path)
    aspect = crop_to_content(path, "#fafafd")
    out = Image.open(path)
    assert out.mode == "RGBA" and 200 < out.size[0] < 260 and 40 < out.size[1] < 80 and aspect > 3
    scenes = [{"kind": "photo", "frames": 90, "diagram": {"elements": []}}, {"kind": "bars", "frames": 90},
              {"kind": "photo", "frames": 90, "graphic": {"type": "hub"}}]
    assert hero_shot(scenes, [0, 90, 180]) == 90 - 15 - 12            # a kept diagram outranks a chart


def test_each_video_draws_its_own_arrival_curve_and_stagger():
    from blogwriter import design
    picks = {design.check_fx(None, seed)["motion"]["ease"] for seed in "abcdefghijklmnop"}
    assert len(picks) >= 4 and picks <= set(design.EASES)                  # varies from video to video
    m = design.check_fx({"motion": {"ease": "outElastic", "frames": 3, "bounce": 7, "from": "sideways"}}, "x")["motion"]
    assert m["ease"] in design.EASES and m["frames"] == 8 and m["bounce"] == 1 and m["from"] in design.FROMS


def test_surface_shots_are_checked_and_carry_their_labels():
    from blogwriter.mathexpr import check_surface
    from blogwriter.video import check_scene, on_screen
    bowl = check_surface({"fn": "x^2 + 3*y^2", "tex": "J = w^2 + 3b^2", "mark": "descent", "start": [2.5, -9]})
    assert bowl["start"] == [2.5, -3.0] and bowl["points"] == []
    assert check_surface({"fn": "x + a"}) is None and check_surface({"fn": "4"}) is None    # unknown symbol, flat
    plane = check_surface({"fn": "0.5*x + 0.3*y", "mark": "residuals", "points": [[1, 1, 2], [9, 9, 9], "bad"]})
    assert plane["mark"] == "" and plane["points"] == []                    # too few points to show residuals
    sc = check_scene({"kind": "surface", "surface": {"fn": "x^2 - y^2", "mark": "minimum"}, "xlabel": "w",
                      "ylabel": "b", "zlabel": "cost"}, "", "", {})
    assert sc["kind"] == "surface" and on_screen(sc)[-3:] == ["w", "b", "cost"]
    assert check_scene({"kind": "surface", "surface": {"fn": "y +"}}, "", "", {})["kind"] == "photo"


def test_diagram_curves_reshape_and_dots_ride_curves():
    from blogwriter import diagram
    from blogwriter.video import _verified, tex_complete
    sc = {"narration": "the ball rolls down until the slope is flat", "headline": ""}
    raw = {"elements": [
        {"type": "curve", "id": "bowl", "points": [[8, 14], [30, 70], [50, 82], [70, 70], [92, 14]],
         "move": {"on": "flat", "points": [[8, 50], [50, 50], [92, 50]]}},
        {"type": "dot", "x": 10, "y": 20, "r": 3, "on": "ball", "move": {"on": "rolls", "along": "bowl", "x": 50, "y": 82}},
        {"type": "dot", "x": 90, "y": 20, "r": 2, "move": {"on": "rolls", "along": "missing"}},
        {"type": "dot", "x": 60, "y": 20, "r": 2, "move": {"on": "rolls", "along": 0}}]}
    d = diagram.check(raw, sc, _verified, tex_complete)
    els = d["elements"]
    assert els[0]["move"]["points"] == [[8.0, 50.0], [50.0, 50.0], [92.0, 50.0]]
    assert els[1]["move"]["along"] == 0 and "move" not in els[2] and els[3]["move"]["along"] == 0
    t = diagram.timed(d, [(0.1 * k, 0.1 * k + 0.08, w) for k, w in enumerate(sc["narration"].split())], 300, 30, 6)
    assert t["elements"][1]["move"]["along"] == 0 and t["elements"][1]["move"]["at"] > t["elements"][1]["at"]


def test_diagram_parts_for_any_topic_samples_physics_counters_crowds_shapes_and_marks():
    from blogwriter import diagram
    from blogwriter.video import _verified, tex_complete
    scene = {"headline": "Averages pile into a bell",
             "narration": "Grab 30 random orders, average them, repeat 400 times, and the averages pile into a bell."}
    raw = {"elements": [
        {"type": "samples", "x": 4, "y": 6, "w": 60, "h": 99, "source": "volcano", "n": 300, "count": 9999, "lo": 70,
         "hi": 10, "unit": "minutes", "text": "averages of 30 orders", "on": "average", "fit": {"on": "bell"}},
        {"type": "counter", "x": 84, "y": 20, "from": 0, "to": 400, "text": "times", "on": "repeat"},
        {"type": "shape", "x": 84, "y": 50, "size": 12, "shape": "blob", "move": {"on": "bell", "shape": "heart", "size": 99}},
        {"type": "crowd", "x": 72, "y": 70, "w": 22, "h": 22, "name": "pizza", "count": 30, "highlight": 300,
         "glow": {"on": "average"}, "fit": {"on": "bell"}},
        {"type": "label", "x": 84, "y": 36, "text": "random orders", "mark": {"on": "random", "style": "zigzag"}}]}
    why = []
    d = diagram.check(raw, scene, _verified, tex_complete, why)
    assert d, why
    s, c, sh, cr, lab = d["elements"]
    # bad values are pulled into range, an unknown source or shape becomes a known one, an upside-down axis resets
    assert (s["source"], s["n"], s["count"], s["h"], s["lo"], s["hi"]) == ("skewed", 100, 600, 91, 0, 100)
    assert s["fit"] == {"on": "bell"} and c["to"] == 400 and c["from"] == 0
    assert sh["shape"] == "circle" and sh["move"] == {"on": "bell", "shape": "heart", "size": 40}
    assert cr["highlight"] == 30 and "fit" not in cr                 # only samples and physics fit a bell
    assert lab["mark"] == {"on": "random", "style": "circle"}
    # a counter may only count to a number the narration says
    why = []
    bad = {"elements": raw["elements"][:1] + [{**raw["elements"][1], "to": 999}] + raw["elements"][2:]}
    assert len(diagram.check(bad, scene, _verified, tex_complete, why)["elements"]) == 4
    assert any("999" in w for w in why)
    # a label on top of a live region is refused
    why = []
    over = {"elements": [raw["elements"][0], {"type": "label", "x": 30, "y": 50, "text": "random orders"},
                         raw["elements"][1]]}
    assert diagram.check(over, scene, _verified, tex_complete, why) is None and any("overlap" in w for w in why)
    # the bell only comes once the pile is nearly complete, whenever its word is said
    words = [(0.1 * k, 0.1 * k + 0.08, w) for k, w in enumerate(scene["narration"].split())]
    t = diagram.timed(d, words, 300, 30, 6)
    ts = t["elements"][0]
    assert ts["fit"]["at"] >= ts["at"] + int(0.75 * (300 - ts["at"])) and t["elements"][4]["mark"]["at"] >= t["elements"][4]["at"]
    physics = diagram.check({"elements": [{"type": "physics", "x": 30, "y": 4, "w": 40, "h": 92, "pegs": 99, "balls": 5,
                                           "bins": "0", "drop": "sideways"},
                                          {"type": "dot", "x": 10, "y": 10}, {"type": "dot", "x": 90, "y": 10}]},
                            scene, _verified, tex_complete)
    p = physics["elements"][0]
    assert (p["pegs"], p["balls"], p["bins"], p["drop"]) == (12, 20, 0, "center")


def test_the_writer_asks_for_pictures_and_lessons_get_the_voice():
    from blogwriter import diagram, video
    sc = video.check_scene({"kind": "diagram", "headline": "Averages pile up", "narration": "x",
                            "picture": "single delivery times fall into a lopsided histogram, then averages pile into a bell"},
                           "", "", {})
    assert sc["kind"] == "diagram" and sc["picture"].startswith("single delivery times")
    rows = diagram.prompt([{"headline": "h", "narration": "n"}, {**sc, "narration": "the averages pile up"}], [1], "t", "m")
    assert "WANTED: single delivery times" in rows
    brief = video.check_brief({"minutes": 10, "examples": "pizza delivery times; cricket scores", "acts": [{"title": "A"}]},
                              "education")
    rules, _ = video.shape_prompt(brief, "education", "Central Limit Theorem", "(none)")
    assert "pizza delivery times; cricket scores" in rules and "sarcastic" in rules and "10-year-old" in rules
    news, _ = video.shape_prompt(video.check_brief({}, "news"), "news", "t", "(none)")
    assert "sarcastic" not in news and video.check_brief({}, "education")["examples"]


def test_long_videos_draw_more_diagrams_and_the_pictures_asked_for_come_first():
    from blogwriter import video
    scenes = [{"kind": "hook", "headline": "h", "narration": "n"}] + \
             [{"kind": "diagram" if k % 3 == 0 else "photo", "headline": f"h{k}", "narration": f"n{k}"} for k in range(60)]
    seen = []

    class Maker(video.VideoMaker):
        def __init__(self):
            self.log = lambda m: None
            self.design_json = None

    import blogwriter.diagram as dg
    real = dg.design
    dg.design = lambda complete, scs, idx, *a, **k: seen.append(list(idx)) or 0
    try:
        Maker().draw_diagrams(scenes, {"style": "education", "minutes": 10, "mood": "", "tone": ""}, "t")
        Maker().draw_diagrams(scenes, {"style": "education", "minutes": 4, "mood": "", "tone": ""}, "t")
    finally:
        dg.design = real
    long, short = seen
    asked = [i for i, s in enumerate(scenes) if s["kind"] == "diagram"]
    assert len(long) == video.DIAGRAM_MAX_LONG and set(asked) <= set(long)
    assert len(short) == video.DIAGRAM_MAX and set(short) <= set(range(1, 61))
    many = scenes + [{"kind": "photo", "headline": "x", "narration": "y"} for _ in range(40)]       # 101 shots: the cap follows the length
    dg.design = lambda complete, scs, idx, *a, **k: seen.append(list(idx)) or 0
    try:
        Maker().draw_diagrams(many, {"style": "education", "minutes": 15, "mood": "", "tone": ""}, "t")
    finally:
        dg.design = real
    assert len(seen[-1]) == video.DIAGRAM_MAX_FULL


def test_subscribe_card_lands_on_a_settled_shot_about_a_third_in():
    from blogwriter.video import subscribe_at
    starts = [0, 400, 900, 1500, 2100, 2700]
    kinds = ["hook", "photo", "graph", "photo", "equation", "outro"]
    assert subscribe_at(starts, kinds, 3000) == 900 + 30
    assert subscribe_at([0, 300], ["hook", "outro"], 600) is None                # too short for one


def test_short_scripts_are_lengthened_line_by_line_and_the_outro_names_the_channel():
    from blogwriter.config import Settings
    from blogwriter.video import VideoMaker

    class FakeLLM:
        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            if prompt.startswith(("These are the narration lines", "You are the comedy writer")):
                lines = json.loads(prompt.split("Lines (JSON): ", 1)[1].split("\n")[0])
                longer = "The video is too short" in prompt                 # only the lengthening pass changes the lines
                return {"lines": [line + " and here is why that matters to you" if longer else line for line in lines]}
            return {"title": "T", "thumb_text": "x", "description": "D", "tags": [], "outro": "",
                    "scenes": [{"kind": "hook", "narration": "Why does light win?"},
                               {"kind": "photo", "narration": "Light is fast."},
                               {"kind": "photo", "narration": "Copper is slow."},
                               {"kind": "photo", "narration": "So data goes optical."},
                               {"kind": "photo", "narration": "That is the answer."}], "short": []}

    plan = VideoMaker(Settings(), FakeLLM(), log=lambda m: None).script("T", [], [])
    narr = [s["narration"] for s in plan["scenes"]]
    assert narr[1] == "Light is fast. and here is why that matters to you"
    assert "subscribe to Adyora" in narr[-1] and plan["scenes"][-1]["channel"] == "Adyora"
    assert plan["short"][-1]["narration"].endswith("on Adyora.")


def test_narration_never_claims_a_life_the_narrator_does_not_have():
    from blogwriter.video import strip_persona
    assert strip_persona("I'm in my garage lab with a messy spreadsheet. Here is the scatter. Let's draw a line.") == \
        "Here is the scatter. Let's draw a line."
    assert strip_persona("In my years as an engineer I saw this. We can check it ourselves.") == "We can check it ourselves."
    assert strip_persona("I'll show you why the line tilts.") == "I'll show you why the line tilts."


def test_worked_examples_keep_their_numbers_only_when_the_arithmetic_is_right():
    from blogwriter.video import arithmetic_ok, check_scene, maths_shown
    assert arithmetic_ok([r"\hat{y} = 2 \cdot 3 + 1 = 7", r"J = \frac{1}{2}(3-1)^2 = 2", r"\frac{1}{3} \approx 0.33"])
    assert not arithmetic_ok([r"\hat{y} = 2 \cdot 3 + 1 = 8"])
    assert arithmetic_ok([r"w \leftarrow w - \alpha \frac{\partial J}{\partial w}"])              # symbols are not judged
    good = check_scene({"kind": "derive", "steps": [{"tex": r"\hat{y} = w x + b", "note": "the model"},
                                                    {"tex": r"\hat{y} = 2 \cdot 3 + 1 = 7", "note": "plug in"}]}, "", "", {})
    assert good["kind"] == "derive" and "7" in maths_shown(good)
    bad = check_scene({"kind": "derive", "steps": [{"tex": r"\hat{y} = w x + b", "note": "the model"},
                                                   {"tex": r"\hat{y} = 2 \cdot 3 + 1 = 9", "note": "plug in"}]}, "", "", {})
    assert bad["kind"] == "photo"


def test_check_shots_need_a_question_options_and_a_real_answer():
    from blogwriter.video import check_scene, on_screen, with_text
    sc = check_scene({"kind": "check", "question": "Which way does w move if the slope is negative?",
                      "options": ["Up", "Down", "It stays"], "answer": 0, "why": "We step against the slope"}, "", "", {})
    assert sc["kind"] == "check" and sc["answer"] == 0 and len(sc["options"]) == 3
    assert on_screen(sc)[-5:] == [sc["question"], sc["why"], "Up", "Down", "It stays"]
    moved = with_text(sc, on_screen(sc)[:-5] + ["Q", "W", "A", "B", "C"])
    assert moved["question"] == "Q" and moved["options"] == ["A", "B", "C"]
    assert check_scene({"kind": "check", "question": "Q?", "options": ["a", "b"], "answer": 5}, "", "", {})["kind"] == "photo"


def test_long_lessons_are_written_part_by_part_from_an_outline():
    from blogwriter.config import Settings
    from blogwriter.video import VideoMaker, check_brief
    asked = []

    class FakeLLM:
        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            asked.append(prompt)
            if "THIS IS A LONG VIDEO" in prompt:
                return {"title": "Gradient descent", "thumb_text": "Roll downhill", "thumb_highlight": "downhill",
                        "description": "D", "tags": ["a"], "outro": "",
                        "parts": [{"title": "The bowl", "beats": ["graph: the cost bowl", "check: which way?"]},
                                  {"title": "The step", "beats": ["derive: one step with numbers"]}]}
            if "Now write ONLY part" in prompt:
                part = 1 if 'part 1 of 2' in prompt else 2
                return {"scenes": [{"kind": "photo", "narration": f"Shot {'abc'[k]} of part {'xy'[part - 1]} explains the idea."}
                                   for k in range(3)]}
            if prompt.startswith("These are the shots of a video"):
                return {"short": [{"scene": 1, "narration": "Watch the ball roll."}]}
            if prompt.startswith(("These are the narration lines", "You are the comedy writer")):
                return {"lines": json.loads(prompt.split("Lines (JSON): ", 1)[1].split("\n")[0])}
            if "first four lines" in prompt:                      # the introduction writer: nothing usable, the script stays
                return {}
            raise AssertionError("unexpected prompt")

    brief = check_brief({"style": "education", "minutes": 10, "acts": [{"title": "The bowl", "job": "x"}]}, "education")
    lesson = {"course": "Machine Learning", "module": "Optimisation", "number": 3, "total": 20, "title": "Gradient descent",
              "goal": "You can take a gradient step.", "key_ideas": ["slope", "step size"], "visuals": ["a bowl"],
              "previous": [{"title": "Cost functions", "key_ideas": ["squared error"]}], "next": "Learning rates"}
    plan = VideoMaker(Settings(), FakeLLM(), log=lambda m: None).script("Gradient descent", [], [], "education", brief,
                                                                         lesson=lesson)
    # 10 minutes need ~70 shots: part 1 (2 of 3 beats) is written in 4 pieces, part 2 in 2, at most 14 shots a request
    assert len(plan["scenes"]) == 19 and plan["scenes"][12]["chapter"]["title"] == "The step"   # 6 x 3 shots + outro
    assert sum("Now write ONLY part" in p for p in asked if "piece" in p) >= 6
    assert any('lesson 3 of 20 in the course "Machine Learning"' in p and "Cost functions" in p and "Learning rates" in p
               for p in asked)
    assert plan["short"][0] == {"scene": 1, "narration": "Watch the ball roll."}


def test_a_thin_outline_still_gives_a_full_length_lesson():
    from blogwriter.config import Settings
    from blogwriter.video import VideoMaker, check_brief
    asked = []

    class FakeLLM:
        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            asked.append(prompt)
            if "THIS IS A LONG VIDEO" in prompt:          # 4 beats for a 10 minute lesson: far too few
                return {"title": "CLT", "outro": "", "parts": [{"title": "One", "beats": ["a", "b"]},
                                                               {"title": "Two", "beats": ["c", "d"]}]}
            if "Now write ONLY part" in prompt:
                n = 32 if "far too short" in prompt else 4     # short at first, full once told
                return {"scenes": [{"kind": "diagram", "narration": " ".join(["word"] * 24)} for _ in range(n)]}
            if prompt.startswith("These are the shots of a video"):
                return {"short": []}
            if prompt.startswith(("These are the narration lines", "You are the comedy writer")):
                return {"lines": json.loads(prompt.split("Lines (JSON): ", 1)[1].split("\n")[0])}
            if "first four lines" in prompt:                      # the introduction writer: nothing usable, the script stays
                return {}
            raise AssertionError("unexpected prompt")

    brief = check_brief({"minutes": 10, "acts": [{"title": "One"}]}, "education")
    plan = VideoMaker(Settings(), FakeLLM(), log=lambda m: None).script("CLT", [], [], "education", brief)
    parts = [p for p in asked if "Now write ONLY part" in p]
    assert "Write 12 to 16 shots" in parts[0] and "piece 1 of 3" in parts[0]   # 35 shots: three requests
    assert any("far too short: 4 shots" in p for p in parts) and len(plan["scenes"]) >= 64


def test_a_long_video_is_always_written_part_by_part_even_without_a_usable_outline():
    from blogwriter.config import Settings
    from blogwriter.video import VideoMaker, check_brief, outline_parts
    assert outline_parts({"acts": [{"name": "A", "beats": "graph: a bell; check: which way?"}]}) == \
        [{"title": "A", "beats": ["graph: a bell", "check: which way?"]}]
    assert outline_parts({"parts": [{"title": "B", "shots": [{"beat": "diagram: dots"}, ""]}]})[0]["beats"] == ["diagram: dots"]
    assert outline_parts({"title": "no parts at all"}) == [] and outline_parts("text") == []
    asked, logs = [], []

    class FakeLLM:
        def complete_json(self, prompt, **kw):
            if prompt.startswith("You are the story editor"):    # the story check: nothing to fix
                return {}
            asked.append(prompt)
            if "THIS IS A LONG VIDEO" in prompt:
                return {"title": "CLT", "scenes": [{"narration": "an outline that is really a script"}]}   # no parts
            if "Now write ONLY part" in prompt:
                return {"scenes": [{"kind": "diagram", "narration": " ".join(["word"] * 24)} for _ in range(30)]}
            if prompt.startswith(("These are the shots of a video", "You are the comedy writer", "These are the narration")):
                return {"short": []} if "shots of a video" in prompt else \
                    {"lines": json.loads(prompt.split("Lines (JSON): ", 1)[1].split("\n")[0])}
            if "first four lines" in prompt:                      # the introduction writer: nothing usable, the script stays
                return {}
            raise AssertionError("one request for a long video must never happen")

    brief = check_brief({"minutes": 10, "acts": [{"title": "Setup", "job": "the jar of sweets"},
                                                {"title": "Twist", "job": "averages make a bell"}]}, "education")
    plan = VideoMaker(Settings(), FakeLLM(), log=logs.append).script("CLT", [], [], "education", brief)
    assert sum("THIS IS A LONG VIDEO" in p for p in asked) == 2                     # asked once more
    assert any("from the plan's acts" in m for m in logs) and len(plan["scenes"]) >= 60


def test_llm_skips_a_provider_a_request_is_too_big_for(monkeypatch):
    import blogwriter.llm as L
    calls = []

    def too_big(name):
        def call(system, prompt, max_tokens, temperature):
            calls.append(name)
            raise L._TooBig("HTTP 413 request too large")
        return call
    c, slept = _clocked_llm(monkeypatch, [("groq#1", too_big("groq#1")), ("groq#2", too_big("groq#2")),
                                          ("gemini#1", lambda *a: calls.append("gemini#1") or "the answer")])
    assert c.complete("a very long prompt") == "the answer"
    assert calls[0].startswith("groq#") and calls[1:] == ["gemini#1"] and slept == []   # one Groq key, then on
    assert c.complete("short") == "the answer" and calls[2].startswith("groq#")       # small requests still go to Groq
    assert L._over_limit("Limit 8000, Used 0, Requested 9200") is False                # needs the full phrase
    assert L._over_limit("on tokens per minute (TPM): Limit 8000, Used 10, Requested 9200") is True
    assert L._over_limit("on tokens per minute (TPM): Limit 8000, Used 7900, Requested 900") is False


def test_vision_models_rest_when_busy_and_replies_are_read_leniently(monkeypatch):
    from blogwriter import footage as F
    from blogwriter.config import Settings
    monkeypatch.setattr(F, "_down", {})
    monkeypatch.setattr(F, "_turns", iter(range(0, 999, 60)))      # every check starts at key 1
    monkeypatch.setenv("DIAGRAM_MODELS", "busy-model,good-model")
    calls, logs = [], []

    def fake_post(url, key, body, timeout=90):
        calls.append((body["model"], key))
        if body["model"] == "busy-model":
            return [{"error": {"code": 503, "message": "This model is currently experiencing high demand."}}]
        if key == "k1":
            return {"error": '429 {"error": {"code": 429, "details": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel"}]}}'}
        if body["model"].startswith("qwen"):
            return {"error": "500 nope"}
        return {"choices": [{"message": {"content": '```json\n{"score": 8, "problem": "a\nb"}\n```'}}]}
    monkeypatch.setattr(F, "post_json", fake_post)
    s = Settings(gemini_keys=["k1", "k2"], groq_keys=["g1"])
    assert F.gemini_json(s, "judge", [b"img"]) == {"score": 8, "problem": "a\nb"}
    assert calls == [("busy-model", "k1"), ("good-model", "k1"), ("good-model", "k2")]
    calls.clear()
    assert F.gemini_json(s, "judge", [b"img"])["score"] == 8
    assert calls == [("good-model", "k2")]                     # the busy model and the spent key are resting
    monkeypatch.setattr(F, "post_json", lambda *a, **k: {"error": "timeout"})
    assert F.gemini_json(s, "judge", log=logs.append) is None and "no model answered" in logs[0]


def test_a_diagram_no_vision_model_could_review_is_kept_and_one_that_cannot_draw_is_dropped(monkeypatch, tmp_path):
    from blogwriter import video
    from blogwriter.config import Settings
    els = [{"type": "dot", "x": 20, "y": 50, "r": 2, "color": "accent", "on": "", "anim": ""},
           {"type": "dot", "x": 50, "y": 50, "r": 2, "color": "accent", "on": "", "anim": ""},
           {"type": "dot", "x": 80, "y": 50, "r": 2, "color": "accent", "on": "", "anim": ""}]
    scenes = [{"kind": "diagram", "headline": f"h{k}", "narration": "n", "diagram": {"elements": [dict(e) for e in els]}}
              for k in range(2)]
    long = [{**s, "frames": 120, "diagram": video.diagram.timed(s["diagram"], [], 120, 30, 6)} for s in scenes]
    look = tmp_path / "look.jpg"
    look.write_bytes(b"jpeg")
    logs = []
    maker = video.VideoMaker(Settings(), None, log=logs.append)
    monkeypatch.setattr(maker, "stills", lambda shots, job: {0: str(look)})        # shot 1 never draws
    monkeypatch.setattr(video, "gemini_json", lambda *a, **k: None)               # no vision model answers
    maker.polish_diagrams(scenes, long, {}, {}, str(tmp_path))
    assert scenes[0].get("diagram") and long[0]["diagram"] and not scenes[1].get("diagram") and long[1]["diagram"] is None
    assert any("kept unreviewed" in m and "0" in m for m in logs) and any("preview did not render" in m for m in logs)


def test_the_reviewer_sees_three_moments_and_fair_or_corrected_diagrams_stay(monkeypatch, tmp_path):
    from blogwriter import video
    from blogwriter.config import Settings
    els = [{"type": "dot", "x": x, "y": 50, "r": 2, "color": "accent", "on": "", "anim": ""} for x in (20, 50, 80)]
    scenes = [{"kind": "diagram", "headline": f"h{k}", "narration": "n", "diagram": {"elements": [dict(e) for e in els]}}
              for k in range(3)]
    long = [{**s, "frames": 120, "diagram": video.diagram.timed(s["diagram"], [], 120, 30, 6)} for s in scenes]
    look = tmp_path / "look.jpg"
    look.write_bytes(b"jpeg")
    frames_asked, images_seen, logs = [], [], []
    maker = video.VideoMaker(Settings(), None, log=logs.append)

    def stills(shots, job):
        frames_asked.extend((k, f) for k, _, f in shots)
        return {k: str(look) for k, _, _ in shots}
    calls = {0: 0, 1: 0, 2: 0}
    better = [{"type": "dot", "x": x, "y": 40, "r": 3, "color": "hot"} for x in (15, 50, 85)]

    def judge(settings, ask, images, **kw):
        i = int(ask.split('Headline (drawn above the canvas): "h')[1][0])
        images_seen.append(len(images))
        calls[i] += 1
        if i == 0:
            return {"score": 5, "problem": "fair", "elements": []}       # fair: stays as it is
        if i == 1:                                                       # weak, corrected, then nobody answers
            return {"score": 4, "problem": "weak", "elements": better} if calls[i] == 1 else None
        return {"score": 3, "problem": "names, does not show", "elements": []}
    monkeypatch.setattr(maker, "stills", stills)
    monkeypatch.setattr(video, "gemini_json", judge)
    maker.polish_diagrams(scenes, long, {}, {}, str(tmp_path))
    assert ("0a", 42) in frames_asked and ("0b", 78) in frames_asked and (0, 100) in frames_asked
    assert set(images_seen) == {3}
    assert scenes[0]["diagram"]["elements"][0]["x"] == 20                # kept at 5/10
    assert scenes[1]["diagram"]["elements"][0]["x"] == 15                # its correction stands
    assert not scenes[2].get("diagram") and long[2]["diagram"] is None   # 3/10 is dropped
    assert any("kept 2 of 3" in m and "1:5*" in m for m in logs)


def test_no_empty_boxes_words_in_formulas_keep_spaces_and_the_level_reaches_the_writer():
    from blogwriter import diagram, video
    scene = {"headline": "The sum", "narration": "Add them all up and divide by the count."}
    raw = {"elements": [{"type": "box", "x": 10, "y": 30, "w": 30, "h": 30},                     # empty: dropped
                        {"type": "curve", "id": "c", "points": [[50, 80], [60, 40], [70, 80]]},
                        {"type": "dot", "x": 50, "y": 80, "move": {"on": "divide", "along": "c", "x": 70, "y": 80}},
                        {"type": "box", "x": 75, "y": 10, "w": 20, "h": 30},                     # holds the label
                        {"type": "label", "x": 85, "y": 25, "text": "the count", "size": "s"}]}
    why = []
    d = diagram.check(raw, scene, video._verified, video.tex_complete, why)
    assert [e["type"] for e in d["elements"]] == ["curve", "dot", "box", "label"]
    assert d["elements"][1]["move"]["along"] == 0 and any("empty box" in w for w in why)
    assert video.words_tex("Normal density") == r"\text{Normal density}"
    assert video.words_tex(r"\bar{X}_n \to N(0,1)") == r"\bar{X}_n \to N(0,1)"
    assert video.words_tex("mean of n draws = 5") == r"\text{mean of n draws} = 5"
    brief = video.check_brief({"minutes": 10, "maths": True, "acts": [{"title": "A"}]}, "education")
    basic, _ = video.shape_prompt({**brief, "level": "basic"}, "education", "CLT", "(none)")
    advanced, _ = video.shape_prompt({**brief, "level": "advanced"}, "education", "CLT", "(none)")
    assert "complete beginners" in basic and "complete beginners" not in advanced and "full picture" in advanced
    assert "never symbol by symbol" in basic
    # the depth is the same for every subject; the planner names the viewer and the kind of practice
    jee, _ = video.shape_prompt(video.check_brief({"maths": True, "audience": "Students preparing for JEE Advanced"}, "education", "advanced"),
                                "education", "Physics: vectors", "(none)")
    design = video.check_brief({"audience": "Engineers before an interview", "practice": "cases"}, "concept")
    other, _ = video.shape_prompt(design, "concept", "System Design: caching", "(none)")
    assert "JEE Advanced" in jee and "worked problems" in jee and "before an interview." in other and "real situations" in other and "JEE" not in other
    assert video.check_brief({"minutes": 9}, "education", "advanced")["minutes"] == video.DEEP_MINUTES


def test_numbers_said_in_words_count_and_a_formula_inside_a_box_is_its_content():
    from blogwriter import diagram
    from blogwriter.video import _verified, check_brief, spelled_numbers, tex_complete
    assert spelled_numbers("forty orders, six hundred and fifty more, twenty-five times") == ["40", "650", "25"]
    assert _verified("averages of 40 samples", "average forty samples") and not _verified("41 samples", "forty samples")
    scene = {"headline": "The sum", "narration": "Add them all up and divide by the count."}
    boxed = {"elements": [{"type": "box", "x": 10, "y": 30, "w": 40, "h": 40},
                          {"type": "tex", "x": 30, "y": 50, "tex": r"\frac{1}{n}\sum x_i", "size": "m"},
                          {"type": "arrow", "x1": 52, "y1": 50, "x2": 80, "y2": 50}]}
    assert diagram.check(boxed, scene, _verified, tex_complete) is not None
    half_out = {"elements": [boxed["elements"][0], {**boxed["elements"][1], "x": 49}, boxed["elements"][2]]}
    assert diagram.check(half_out, scene, _verified, tex_complete) is None
    assert "sarcastic" in check_brief({"narrator": "A patient teacher."}, "education")["narrator"]
    assert check_brief({"narrator": "A deadpan guide."}, "education")["narrator"] == "A deadpan guide."
    assert "sarcastic" not in check_brief({"narrator": "A calm anchor."}, "news")["narrator"]


def test_the_video_is_encoded_once_with_the_best_codec_and_never_lost(monkeypatch, tmp_path):
    from blogwriter import video
    monkeypatch.setattr(video, "ffmpeg_exe", lambda: "ffmpeg")
    monkeypatch.delenv("VIDEO_CODEC", raising=False)
    for listing, best in (("libsvtav1 libx265 libx264", "h264"), ("libx265 libx264", "h264"), ("libx264", "h264"),
                          ("libsvtav1 libx265", "hevc"), ("", "h264")):          # H.264 plays everywhere: always first
        monkeypatch.setattr(video, "footage_encoders", lambda exe, l=listing: l)
        assert video.final_codec() == best
    monkeypatch.setattr(video, "footage_encoders", lambda exe: "libsvtav1 libx265 libx264")
    monkeypatch.setenv("VIDEO_CODEC", "hevc")
    assert video.final_codec() == "hevc"
    monkeypatch.setenv("VIDEO_CODEC", "av1")
    calls, logs = [], []
    dest = tmp_path / "long.mp4"

    def fake_ffmpeg(args, timeout=0):
        calls.append(args)
        if "libsvtav1" in args:
            raise RuntimeError("encoder crashed")
        dest.write_bytes(b"x" * 2_000_000)
    monkeypatch.setattr(video, "ffmpeg", fake_ffmpeg)
    assert video.final_encode("parts.txt", "s.mp3", str(dest), 3840 * 2160, logs.append, concat=True) == "h264"
    first, second = calls
    assert first[:6] == ["-f", "concat", "-safe", "0", "-i", "parts.txt"] and "yuv420p10le" in first
    assert first[first.index("-preset") + 1] == "8"                       # 4K: the faster AV1 preset
    assert second[second.index("-c:v") + 1] == "copy"                     # the rendered pictures are kept
    assert any("AV1 encode failed" in m for m in logs) and any("H264, 2 MB" in m for m in logs)


def test_the_resolution_is_2k_by_default_and_4k_or_8k_on_request(monkeypatch):
    import importlib
    from blogwriter import video
    try:
        for value, height, scale, chunk in ((None, 1440, None, 2700), ("4k", 2160, "2.0", 1200), ("8k", 4320, "4.0", 300),
                                            ("huh", 1440, None, 2700)):
            if value is None:
                monkeypatch.delenv("VIDEO_RESOLUTION", raising=False)
            else:
                monkeypatch.setenv("VIDEO_RESOLUTION", value)
            importlib.reload(video)
            assert video.RESOLUTION == height and video.CHUNK_FRAMES == chunk
            assert scale is None or video.LONG_SCALE == scale
    finally:
        monkeypatch.delenv("VIDEO_RESOLUTION", raising=False)
        importlib.reload(video)


def test_a_quiz_answer_lights_up_when_the_voice_says_it_not_before():
    from blogwriter.video import FPS, LEAD, answer_moment, check_cues
    scene = {"kind": "check", "options": ["It grows larger", "It shrinks", "It stays the same"], "answer": 1}
    words = [(0.0, 0.3, "Sound"), (0.3, 0.6, "familiar?"), (0.7, 0.9, "What"), (0.9, 1.1, "happens"), (1.1, 1.3, "to"),
             (1.3, 1.5, "the"), (1.5, 1.9, "spread?"), (2.0, 2.3, "Well,"), (2.3, 2.5, "here's"), (2.5, 2.7, "the"),
             (2.7, 3.0, "twist:"), (3.0, 3.2, "it"), (3.2, 3.7, "shrinks.")]
    assert answer_moment(words, 2.0, scene) == 3.2                     # on "shrinks", not on "Well,"
    assert answer_moment(words, 2.0, {**scene, "answer": 9}) == 2.0     # no valid answer: where the answer starts
    line = "Sound familiar? What happens to the spread? Well, here's the twist: it shrinks."
    cues = check_cues(line, words, scene, 300)
    assert cues["think"] == LEAD + round(1.9 * FPS)                    # after the LAST question mark
    assert cues["reveal"] == LEAD + round(3.2 * FPS)
    assert check_cues("No question here.", words, scene, 300) == {"think": 120, "reveal": 180}


def test_captions_keep_the_script_words_timed_by_the_cloned_voice(monkeypatch, tmp_path):
    from blogwriter import video
    from blogwriter.config import Settings
    heard = [[0.0, 0.4, "Averages"], [0.4, 0.6, "of"], [0.6, 1.0, "thirty"], [1.0, 1.5, "orders"], [1.5, 2.0, "pile"],
             [2.0, 2.2, "up."]]
    got = video.align_words("Averages of 30 orders pile up.", heard)
    assert [w for _, _, w in got] == ["Averages", "of", "30", "orders", "pile", "up."]
    assert got[2] == (0.6, 1.0, "30") and got[3][0] == 1.0             # "30" was heard as "thirty": it takes the gap
    monkeypatch.setattr(video, "speak_all", lambda jobs: [[(0.0, 1.0, "x")] for _ in jobs])
    logs = []
    monkeypatch.delenv("VOICE_PYTHON", raising=False)
    import pytest
    with pytest.raises(video.VoiceError, match="not installed"):       # no clone: the video stops, never another voice
        video.speak_cloned([("Hi there.", "v", str(tmp_path / "a.mp3"))], Settings(), str(tmp_path), logs.append)
    monkeypatch.setenv("NARRATOR_VOICE", "standard")
    logs.clear()
    assert video.speak_cloned([("Hi.", "v", str(tmp_path / "b.mp3"))], Settings(), str(tmp_path), logs.append) and not logs


def test_a_cloned_take_that_garbles_its_script_is_caught():
    import importlib.util
    import os
    spec = importlib.util.spec_from_file_location("clone_voice", os.path.join("blogwriter", "clone_voice.py"))
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)                       # no models are loaded: only the checking helpers are used
    script = "Ever notice how your pizza app promises thirty minutes, and somehow it is always forty?"
    assert cv.match(script, "Ever notice how your pizza app promises 30 minutes and somehow it is always 40?") == 1.0
    assert cv.match(script, "Ever notice how your PISA app promises 30 minutes and somehow it is always 4D.") < 0.92
    assert cv.tokens("forty two and a hundred") == ["42", "and", "a", "hundred"]
    assert cv.sentences("One. Two? Three!") == ["One.", "Two?", "Three!"]


def test_cloning_that_would_take_too_long_is_stopped(monkeypatch, tmp_path):
    import sys
    from blogwriter import video
    tool = tmp_path / "slow_tool.py"
    tool.write_text("import time, sys\nprint('[clone] models ready in 1s', flush=True)\n"
                    "for k in range(1, 11):\n    time.sleep(0.05)\n    print(f'[clone] {k}/10 ok', flush=True)\n",
                    encoding="utf-8")
    monkeypatch.setattr(video, "CLONE_TOOL", str(tool))
    logs = []
    monkeypatch.setenv("CLONE_BUDGET_MINUTES", "0.001")             # far less than the projected time
    assert video.clone_with_budget(sys.executable, "spec", "ref", ["a line of narration"] * 10, logs.append) is True
    assert any("): stopped" in m for m in logs)
    logs.clear()                                     # a second try stops at its limit; what it finished counts
    assert video.clone_with_budget(sys.executable, "spec", "ref", ["a line"] * 10, logs.append, 0.003) is True
    assert "the others stay as they were" in logs[-1]
    monkeypatch.setenv("CLONE_BUDGET_MINUTES", "60")
    logs.clear()
    assert video.clone_with_budget(sys.executable, "spec", "ref", ["a line"] * 10, logs.append) is False
    assert any("models ready" in m for m in logs) and not any("standard voice" in m for m in logs)


def test_the_document_is_sold_for_99_rupees_and_never_mispriced(monkeypatch):
    from blogwriter import gumroad as G
    from blogwriter.config import Settings
    calls = []

    class R:
        def __init__(self, data, status=200):
            self.data, self.status_code, self.text = data, status, json.dumps(data)

        def json(self):
            return self.data

        def raise_for_status(self):
            pass

    def post(url, timeout=0, data=None, json=None):
        calls.append(("POST", url, data))
        return R({"success": True, "product": {"id": "p1", "short_url": "https://g.co/l/x", "currency": currency[0]}})

    def put(url, timeout=0, data=None, json=None):
        calls.append(("PUT", url, data or json))
        return R({"success": True})
    monkeypatch.setattr(G.requests, "post", post)
    monkeypatch.setattr(G.requests, "put", put)
    monkeypatch.setattr(G, "_upload", lambda token, path: "https://files/x.pdf")
    monkeypatch.setattr(G, "convert", lambda amount, frm, to: 1.12)
    s = Settings(gumroad_token="t", gumroad_publish=True)
    currency = ["inr"]
    assert G.list_product(s, "CLT notes", "d", "x.pdf", log=lambda m: None)["url"] == "https://g.co/l/x"
    created = calls[0][2]
    assert created["price"] == 9900 and created["price_currency_type"] == "inr"
    assert not any(c[0] == "PUT" and isinstance(c[2], dict) and "price" in c[2] for c in calls)     # already right
    calls.clear()
    currency[0] = "usd"                                  # the account sells in dollars: converted, never $99
    logs = []
    G.list_product(s, "CLT notes", "d", "x.pdf", log=logs.append)
    fixed = [c[2] for c in calls if c[0] == "PUT" and isinstance(c[2], dict) and "price" in c[2]]
    assert fixed == [{"access_token": "t", "price": 112}] and any("sells in USD" in m for m in logs)


def test_a_video_run_sells_its_document_but_sends_only_the_video_email(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from blogwriter import pipeline as P
    from blogwriter import video
    from blogwriter.config import Settings
    seen = []
    p = P.BlogPipeline.__new__(P.BlogPipeline)
    p.writer, p.log = SimpleNamespace(reader=""), lambda m: None
    monkeypatch.setattr(P.BlogPipeline, "_run", lambda self, *a, **k: seen.append((a, k)) or {"dir": "x"})
    import blogwriter.video as V
    monkeypatch.setattr(V.VideoMaker, "__init__", lambda self, *a: None)
    monkeypatch.setattr(V.VideoMaker, "make", lambda self, d, **k: {})
    for token, publish, video_on, sells, report, mails in (("t", False, True, True, True, False),   # the default
                                                           ("", False, True, False, True, False),   # no Gumroad: notes still made
                                                           ("t", True, True, True, True, False),    # also posts
                                                           ("t", True, False, True, True, True)):   # report-only run
        p.s = Settings(gumroad_token=token)
        seen.clear()
        P.BlogPipeline.run(p, "CLT", source="topic", publish=publish, video=video_on)
        a, k = seen[0]
        assert (k["sell"], k["report"], k["report_email"], a[8]) == (sells, report, mails, publish)


def test_a_film_look_from_the_library_is_chosen_for_the_subject(monkeypatch):
    from blogwriter import design, looks
    logs = []
    pick = looks.choose(lambda *a, **k: {"look": "Chalkboard", "accent": "pink chalk", "why": "a lesson"},
                        "Central Limit Theorem", "education", "playful", logs.append)
    assert pick == ("chalkboard", "#f48fb1") and "Chalkboard" in logs[-1]
    assert looks.choose(lambda *a, **k: {"look": "free"}, "t", "news", "") is None
    assert looks.choose(lambda *a, **k: {"look": "volcano"}, "t", "news", "", logs.append) is None
    t = looks.theme_for("chalkboard", "#f48fb1", design._finish, design.check_fx, "seed")
    assert t["look"] == {"slug": "chalkboard", "surface": "slate", "stroke": "chalk", "overlay": "", "misregister": "",
                         "mono": False, "hand": "readability"}                  # the chalk writes by hand
    assert looks.theme_for("ascii-crt", "#c8ffd6", design._finish, design.check_fx, "s")["fx"]["text"]["enter"] == "type"
    import os
    for key in {L.get("handwrite") for L in looks.LOOKS.values()} - {None}:      # every hand has its font file
        assert os.path.exists(os.path.join("video", "src", "handfonts", key + ".json")), key
    from blogwriter.video import _verified, tex_complete
    stamped = design.__name__ and __import__("blogwriter.diagram", fromlist=["check"]).check(
        {"elements": [{"type": "label", "x": 30, "y": 40, "text": "averages are always normal"},
                      {"type": "stamp", "x": 72, "y": 40, "text": "myth busted now", "on": "myth"},
                      {"type": "stamp", "x": 70, "y": 70, "text": "twice"},
                      {"type": "dot", "x": 80, "y": 20}, {"type": "dot", "x": 90, "y": 20}]},
        {"headline": "A myth", "narration": "People say averages are always normal. That is a myth."}, _verified, tex_complete)
    kinds = [e["type"] for e in stamped["elements"]]
    assert kinds.count("stamp") == 1 and stamped["elements"][1]["text"] == "MYTH BUSTED"    # one stamp, beside the claim
    over = __import__("blogwriter.diagram", fromlist=["check"]).check(      # a stamp across the claim covers its words: it goes
        {"elements": [{"type": "label", "x": 30, "y": 40, "text": "averages are always normal"},
                      {"type": "stamp", "x": 32, "y": 42, "text": "myth busted now"},
                      {"type": "dot", "x": 80, "y": 20}, {"type": "dot", "x": 90, "y": 20}]},
        {"headline": "A myth", "narration": "People say averages are always normal. That is a myth."}, _verified, tex_complete)
    assert [e["type"] for e in over["elements"]] == ["label", "dot", "dot"]                  # the picture stays
    assert t["accent"] == "#f48fb1" and t["display"] == "Kalam" and t["hand"] == "Kalam" and t["light"] is False
    assert t["fx"]["text"]["enter"] == "write" and {c["shape"] for c in t["fx"]["transitions"]} == {"fade", "split"}
    news = looks.theme_for("newsreel", "#efe7d6", design._finish, design.check_fx, "s")
    assert news["look"]["mono"] and news["upper"]
    monkeypatch.setenv("FILM_LOOK", "blueprint")
    d = design.design(lambda *a, **k: {}, "How a jet engine works", "education", "", logs.append)
    assert d["look"]["surface"] == "blueprint" and d["source"] == "look:blueprint"
    monkeypatch.setenv("FILM_LOOK", "free")
    d = design.design(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")), "t", "news", "", logs.append)
    assert "look" not in d                                           # a design of its own
    assert "Kalam" not in design.OPEN_FONTS and "Inter" in design.OPEN_FONTS   # free designs never pick a look's hand
    for key, L in looks.LOOKS.items():                               # every look uses fonts the renderer loads
        assert all(f in design.FONTS for f in (L["display"], L["body"], L["hand"])), key
        assert design.contrast(L["palette"]["text"], L["palette"]["bg"]) >= 7, key


def test_a_long_render_is_split_evenly_into_parts_for_parallel_machines():
    from blogwriter.video import CHUNK_FRAMES, part_args, render_parts
    parts = render_parts(18000)
    assert parts[0][0] == 0 and parts[-1][1] == 17999 and len(parts) == -(-18000 // CHUNK_FRAMES)
    assert all(b + 1 == c for (_, b), (c, _) in zip(parts, parts[1:]))          # no gap, no overlap
    assert render_parts(100) == [(0, 99)]
    assert "--frames=0-99" in part_args(0, 99, "parts/part00.mp4") and "--props=public/job/long.json" in part_args(0, 1, "x")


def test_a_course_is_planned_sized_and_handed_out_in_waves(tmp_path, monkeypatch):
    import pytest
    from blogwriter import course as c
    monkeypatch.setattr(c, "COURSES", str(tmp_path))
    raw = {"course": "Machine Learning from Zero", "description": "You will build models.",
           "modules": [{"title": "Foundations", "lessons": [
               {"title": "What is a model", "goal": "Say what a model is.", "key_ideas": ["inputs", "outputs"],
                "visuals": ["a box"], "maths": False, "minutes": 9},
               {"title": "What is a model", "goal": "duplicate"},
               {"title": "Linear regression", "key_ideas": ["line", "error"], "maths": True, "minutes": 40}]},
               {"title": "Optimisation", "lessons": [{"title": "Gradient descent", "maths": True}]}]}
    course = c.plan("Machine Learning", "basic", "", lambda *a, **k: raw)
    assert [x["id"] for x in course["lessons"]] == ["L01", "L02", "L03"] and course["lessons"][1]["minutes"] == 20
    c.save(course)
    ctx = c.context(c.load("machine-learning"), "L02")
    assert ctx["number"] == 2 and ctx["total"] == 3 and ctx["previous"][0]["title"] == "What is a model"
    assert ctx["next"] == "Gradient descent"
    wave = c.take_next(course, 2)
    assert [j["id"] for j in wave] == ["L01", "L02"] and wave[0]["topic"] == "What is a model (Machine Learning from Zero)"
    c.mark(course, "L01", True)
    c.mark(course, "L02", False)
    assert c.remaining(course) == 2                                   # L02 is tried again, L03 is still to come
    assert [j["id"] for j in c.take_next(course, 5)] == ["L02", "L03"]
    assert c.budget(30, 4, 0)["per_day"] >= 1 and c.budget(30, 4, 3)["days"] == 10
    assert "Machine Learning from Zero" in c.summary(course)
    with pytest.raises(ValueError):
        c.plan("X", "basic", "", lambda *a, **k: {"modules": []})


def test_each_film_look_cuts_in_its_own_medium_and_tells_the_designer_its_language():
    from blogwriter import design, diagram, looks
    for key, L in looks.LOOKS.items():
        t = looks.theme_for(key, next(iter(L["accents"].values())), design._finish, design.check_fx, "s")
        named = [c for c in t["cuts"] if isinstance(c, str)]
        assert named == list(L["cuts_native"]) and all(c in design.CUTS for c in named)
        assert any(isinstance(c, dict) for c in t["cuts"])            # the look's own shaped cuts stay too
        assert L["moves"] in looks.moves_text(t)
    assert looks.moves_text(None) == "" and looks.moves_text({"look": {"slug": "nope"}}) == ""
    t = looks.theme_for("halftone-dossier", "#c0392b", design._finish, design.check_fx, "s")
    p = diagram.prompt([{"headline": "h", "narration": "n"}], [0], "T", "m", looks.moves_text(t))
    assert "stamp slammed on the verdict" in p and "native move" in p


def test_about_one_video_in_three_gets_a_film_look_and_the_rest_a_design_of_their_own(monkeypatch):
    from blogwriter import design
    picks = lambda *a, **k: {"look": "chalkboard", "accent": "pink", "why": "x"}
    monkeypatch.delenv("FILM_LOOK", raising=False)
    got = [bool(design.design(picks, f"Topic {k}", "education", "", lambda m: None).get("look")) for k in range(60)]
    assert 10 <= sum(got) <= 35                                         # the default mix: some films, mostly cinematic
    monkeypatch.setenv("FILM_LOOK", "off")
    assert not any(design.design(picks, f"Topic {k}", "education", "", lambda m: None).get("look") for k in range(20))
    monkeypatch.setenv("FILM_LOOK", "auto")
    assert design.design(picks, "Central Limit Theorem", "education", "", lambda m: None)["look"]["slug"] == "chalkboard"


def test_the_music_is_composed_from_the_videos_own_mood_and_title():
    from blogwriter import composer
    dark = composer.feel("dark, tense, creeping mystery", "The fall of Rome")
    bright = composer.feel("bright, hopeful, uplifting and clear", "The fall of Rome")
    assert composer.SCALES[dark["scale"]][2] == 3 and dark["scale"] in ("phrygian", "minor", "dorian")
    assert bright["scale"] in ("major", "lydian", "mixolydian") and bright["bright"] > dark["bright"]
    assert composer.feel("calm, gentle, slow", "x")["bpm"] < composer.feel("urgent, fast, energetic", "x")["bpm"]
    assert composer.feel("calm, gentle", "same") == composer.feel("calm, gentle", "same")     # the same seed, the same music
    keys = {(composer.feel("curious", f"topic {k}")["root"], composer.feel("curious", f"topic {k}")["pattern"])
            for k in range(12)}
    assert len(keys) >= 6                                                                # titles choose key and chords
    assert composer.feel("", "nothing to go on")["scale"] in composer.SCALES              # no words: still music


def test_the_music_follows_the_story_and_is_playable_on_small_speakers(tmp_path):
    import wave
    import numpy as np
    from blogwriter import composer, sound
    sections = [(0, 10, "hook"), (10, 24, "stat"), (24, 34, "chapter"), (34, 44, "check"), (44, 56, "outro")]
    out, note = composer.compose(56, "Central Limit Theorem|1", "curious, playful, bright", sections)
    assert out.shape[0] == 2 and out.shape[1] == 58 * sound.SR and np.isfinite(out).all()
    rms = lambda a, b: float(np.sqrt((out[:, int(a * sound.SR):int(b * sound.SR)] ** 2).mean()))
    assert abs(rms(0, 56) - composer.TARGET_RMS) < 0.02 and rms(0, 8) > 0.3 * rms(0, 56)    # present from the first seconds
    mono = out[0, :56 * sound.SR].astype("float64")
    spec = np.abs(np.fft.rfft(mono)) ** 2
    f = np.fft.rfftfreq(len(mono), 1 / sound.SR)
    assert spec[(f >= 250) & (f < 3000)].sum() / spec.sum() > 0.5                          # not just low chords
    top = lambda a, b: float((np.abs(np.fft.rfft(out[0, int(a * sound.SR):int(b * sound.SR)])) ** 2)
                             [int((b - a) * 600):int((b - a) * 3000)].sum())
    assert top(27, 33) < top(14, 22)                                                       # a chapter card: just the pad
    other, _ = composer.compose(56, "Central Limit Theorem|2", "curious, playful, bright", sections)
    assert not np.allclose(out, other)                                                     # never the same music twice
    path = str(tmp_path / "bed.wav")
    sound.music(12, path, seed="s", mood="calm")
    with wave.open(path) as w:
        assert w.getnchannels() == 2 and w.getframerate() == sound.SR and w.getnframes() == 14 * sound.SR


def test_a_music_failure_never_costs_the_video(tmp_path, monkeypatch):
    import wave
    from blogwriter import composer, sound

    def boom(*a, **k):
        raise ValueError("no score")
    monkeypatch.setattr(composer, "compose", boom)
    path = str(tmp_path / "bed.wav")
    note = sound.music(3, path, seed="s", mood="calm", sections=[(0, 3, "hook")])
    assert "silent" in note
    with wave.open(path) as w:
        assert w.getnframes() == 5 * sound.SR


def test_the_plan_carries_how_the_music_should_feel():
    from blogwriter import video
    assert video.check_brief({"sound": "slow, glassy"}, "education")["sound"] == "slow, glassy"
    assert video.check_brief({}, "education")["sound"] == ""
    assert "highpass=f=110,volume=0.160[bedraw]" in sound_mix()


def sound_mix():
    from blogwriter import sound
    return sound.mix_filter([1.0], [], [])[0]


def test_the_music_is_a_faint_floor_under_the_voice_and_can_be_switched_off(monkeypatch):
    from blogwriter import sound
    monkeypatch.delenv("MUSIC_LEVEL", raising=False)
    assert sound.bed_level() == sound.BED_DEFAULT == 0.16 and "volume=0.160[bedraw]" in sound.mix_filter([1.0], [], [])[0]
    assert "volume=0.080[bedraw]" in sound.mix_filter([1.0], [], [], music_gain=0.5)[0]
    monkeypatch.setenv("MUSIC_LEVEL", "0")
    assert sound.bed_level() == 0 and "volume=0.000[bedraw]" in sound.mix_filter([1.0], [], [])[0]
    monkeypatch.setenv("MUSIC_LEVEL", "loud")
    assert sound.bed_level() == 0.16


class _FakeBucket:
    """Just enough of an S3 client for the voice farm."""
    def __init__(self):
        self.objects = {}
        self.on_put = None

    def put_object(self, Bucket, Key, Body):
        self.objects[Key] = Body
        if self.on_put:
            self.on_put(Key)

    def upload_file(self, path, Bucket, Key):
        with open(path, "rb") as f:
            self.objects[Key] = f.read()

    def download_file(self, Bucket, Key, path):
        with open(path, "wb") as f:
            f.write(self.objects[Key])

    def get_object(self, Bucket, Key):
        import io
        return {"Body": io.BytesIO(self.objects[Key])}

    def get_paginator(self, name):
        outer = self

        class P:
            def paginate(self, Bucket, Prefix=""):
                yield {"Contents": [{"Key": k} for k in sorted(outer.objects) if k.startswith(Prefix)]}
        return P()

    def delete_objects(self, Bucket, Delete):
        for o in Delete["Objects"]:
            self.objects.pop(o["Key"], None)


def test_the_narration_is_split_into_even_chunks_for_the_voice_farm():
    from blogwriter import voicefarm
    runs = voicefarm.split([100] * 83, 12)
    assert len(runs) == 12 and runs[0].start == 0 and runs[-1].stop == 83
    assert all(a.stop == b.start for a, b in zip(runs, runs[1:])) and min(len(r) for r in runs) >= 6
    assert [(r.start, r.stop) for r in voicefarm.split([10, 200, 10, 10, 10], 4)] == [(0, 2), (2, 3), (3, 4), (4, 5)]
    assert [(r.start, r.stop) for r in voicefarm.split([5, 5], 12)] == [(0, 1), (1, 2)]      # never an empty chunk


def test_the_voice_farm_clones_in_parallel_and_hands_back_what_a_machine_missed(monkeypatch, tmp_path):
    import json
    import zipfile
    from blogwriter import storage, voicefarm
    from blogwriter.config import Settings
    bucket = _FakeBucket()
    monkeypatch.setattr(storage, "_client", lambda settings: bucket)
    s = Settings(s3_endpoint="e", s3_bucket="b", s3_access_key="k", s3_secret_key="s")
    monkeypatch.setenv("GITHUB_RUN_ID", "77")
    monkeypatch.setenv("RUN_TOPIC", "Central Limit Theorem")
    monkeypatch.delenv("RUN_LESSON", raising=False)
    assert voicefarm.available(s)
    monkeypatch.setenv("VOICE_FARM", "off")
    assert not voicefarm.available(s)
    monkeypatch.setenv("VOICE_FARM", "on")
    monkeypatch.setattr(voicefarm, "CHUNKS", 4)
    prefix = voicefarm.run_prefix("Central Limit Theorem", "")
    assert prefix.startswith("voice-farm/77-1-") and prefix != voicefarm.run_prefix("Another topic", "")

    def machines(key):                      # the voice machines, answering as the lines are put out
        if "/spec-" not in key:
            return
        k = int(key.rsplit("-", 1)[1].split(".")[0])
        if k == 3:
            return                          # this machine never came: no "alive" note
        bucket.objects[f"{prefix}/alive-{k}.txt"] = b"here"
        spec = json.loads(bucket.objects[key])
        if k == 2:                          # this one dies and leaves its marker
            bucket.objects[f"{prefix}/err-{k}.txt"] = b"gone"
            return
        zp = tmp_path / f"w{k}.zip"
        with zipfile.ZipFile(zp, "w") as z:
            z.writestr("jobs.json", json.dumps([{"ok": True, "words": [[0, 1, it["text"].split()[0]]], "match": 1.0} for it in spec]))
            for j in range(len(spec)):
                z.writestr(f"{j}.wav", b"RIFF")
        bucket.objects[f"{prefix}/out-{k}.zip"] = zp.read_bytes()
    bucket.on_put = machines
    monkeypatch.setenv("VOICE_FARM_HELLO_MINUTES", "0")
    logs = []
    texts = ["one a", "two b", "three c", "four d", "five e", "six f", "seven g", "eight h"]
    items = voicefarm.clone(texts, s, str(tmp_path), logs.append, sleep=lambda x: None)
    assert [bool(i.get("missing")) for i in items] == [False] * 5 + [True] * 3          # chunks 2 and 3 were not delivered
    assert items[0]["ok"] and items[0]["words"] == [[0, 1, "one"]] and open(items[3]["out"], "rb").read() == b"RIFF"
    assert list(bucket.objects) == [f"{prefix}/done.txt"]           # nothing but the "no more voices" note is left
    assert any("2 of 4 chunks delivered" in m for m in logs)
    bucket.on_put = None
    monkeypatch.setenv("VOICE_FARM_HELLO_MINUTES", "0")
    assert voicefarm.clone(texts, s, str(tmp_path), logs.append, sleep=lambda x: None) is None   # nobody came: clone here


def test_a_voice_farm_machine_waits_for_its_lines_clones_them_and_reports_failure(monkeypatch, tmp_path):
    import json
    import sys
    import zipfile
    from blogwriter import storage, video, voice_worker
    bucket = _FakeBucket()
    monkeypatch.setattr(storage, "_client", lambda settings: bucket)
    monkeypatch.setenv("S3_ENDPOINT", "e")
    monkeypatch.setenv("S3_BUCKET", "b")
    monkeypatch.setenv("VOICE_PYTHON", sys.executable)
    monkeypatch.setenv("FARM_PREFIX", "voice-farm/77-1-ab12cd34")
    monkeypatch.setenv("FARM_INDEX", "1")
    prefix = "voice-farm/77-1-ab12cd34"
    bucket.list_objects_v2 = lambda Bucket, Prefix: {"Contents": [{"Key": k} for k in bucket.objects if k.startswith(Prefix)]}
    waits = []

    def sleep(sec):                         # the make job puts the lines out while the machine waits
        waits.append(sec)
        bucket.objects[f"{prefix}/spec-1.json"] = json.dumps([{"text": "Hello there."}, {"text": "Bye."}]).encode()

    def sample(settings, work, log):
        ref = tmp_path / "ref.wav"
        ref.write_bytes(b"x")
        return str(ref)

    def clone(python, spec, ref, texts, log):
        jobs = json.load(open(spec, encoding="utf-8"))
        for j in jobs:
            open(j["out"], "wb").write(b"RIFF")
            j.update(ok=True, words=[[0, 1, "hi"]], match=1.0)
        json.dump(jobs, open(spec, "w", encoding="utf-8"))
        return False
    monkeypatch.setattr(video, "voice_sample", sample)
    monkeypatch.setattr(video, "clone_with_budget", clone)
    assert voice_worker.main(sleep=sleep) == 0 and waits == [15]
    assert f"{prefix}/alive-1.txt" in bucket.objects
    z = zipfile.ZipFile(__import__("io").BytesIO(bucket.objects[f"{prefix}/out-1.zip"]))
    assert sorted(z.namelist()) == ["0.wav", "1.wav", "jobs.json"]
    assert "text" not in json.loads(z.read("jobs.json"))[0]           # the script stays out of the hand-over
    monkeypatch.setattr(video, "voice_sample", lambda *a: None)       # no recording: say so, so the make job moves on
    assert voice_worker.main(sleep=sleep) == 1 and f"{prefix}/err-1.txt" in bucket.objects
    bucket.objects.clear()
    bucket.objects[f"{prefix}/done.txt"] = b"done"                    # the make job needs no more voices: leave quietly
    assert voice_worker.main(sleep=sleep) == 0
    monkeypatch.setenv("FARM_PREFIX", "../../etc")
    assert voice_worker.main(sleep=sleep) == 2                        # the inputs are checked


def test_lines_the_farm_did_not_deliver_are_cloned_here_or_the_video_stops(monkeypatch, tmp_path):
    from blogwriter import video, voicefarm
    from blogwriter.config import Settings
    monkeypatch.setattr(voicefarm, "available", lambda s: True)
    wav = tmp_path / "f.wav"
    wav.write_bytes(b"x")
    monkeypatch.setattr(voicefarm, "clone", lambda texts, s, job, log, **k: [
        {"ok": True, "words": [[0, 1, "a"]], "out": str(wav)}, {"missing": True}])
    monkeypatch.setattr(video, "ffmpeg", lambda args, **k: None)
    monkeypatch.setattr(video, "align_words", lambda text, words: [(0.0, 1.0, "a")])
    monkeypatch.setattr(video, "speak_all", lambda jobs: [[(0.0, 2.0, "std")] for _ in jobs])
    monkeypatch.setenv("VOICE_PYTHON", __import__("sys").executable)
    asked = []
    monkeypatch.setattr(video, "clone_here", lambda py, jobs, which, s, job, log, *a: asked.append(which) or None)
    jobs = [("one", "v", str(tmp_path / "1.mp3")), ("two", "v", str(tmp_path / "2.mp3"))]
    import pytest
    with pytest.raises(video.VoiceError, match="time budget"):       # budget stopped it: no video in another voice
        video.speak_cloned(jobs, Settings(), str(tmp_path), lambda m: None)
    assert asked == [[1]]
    wav.write_bytes(b"x")
    second = tmp_path / "g.wav"
    second.write_bytes(b"x")
    monkeypatch.setattr(video, "clone_here", lambda py, jobs, which, s, job, log, *a: {1: {"ok": True, "words": [[0, 1, "b"]], "out": str(second)}})
    out = video.speak_cloned(jobs, Settings(), str(tmp_path), lambda m: None)
    assert out == [[(0.0, 1.0, "a")], [(0.0, 1.0, "a")]]               # both lines in the owner's voice


def test_rich_parts_are_checked_before_they_are_drawn():
    from blogwriter import diagram
    from blogwriter.video import _verified, tex_complete
    scene = {"headline": "A knob", "narration": "A bigger knob makes the curve steeper and friends spread news to strangers in a loop."}
    R = {"x": 8, "y": 8, "w": 84, "h": 76}

    def run(el):
        why = []
        d = diagram.check({"elements": [el, {"type": "label", "x": 50, "y": 94, "text": "steeper"},
                                        {"type": "dot", "x": 20, "y": 95}]}, scene, _verified, tex_complete, why)
        return (d["elements"][0] if d else None), why

    plot, why = run({"type": "plot", "expr": "1/(1+exp(-a*x))", "lo": -6, "hi": 6, "sweep": {"from": 0.5, "to": 4}, "trace": True,
                     "xlabel": "input", "ylabel": "steeper", "shade": [4, -2], **R})
    assert plot and plot["sweep"] == {"from": 0.5, "to": 4.0, "name": "a"} and plot["shade"] == [-2.0, 4.0] and plot["trace"]
    bad, why = run({"type": "plot", "expr": "__import__('os')", **R})
    assert bad is None and any("not a curve" in w for w in why)                   # nothing but the maths grammar
    bad, why = run({"type": "plot", "expr": "log(x)", "lo": -9, "hi": -1, **R})
    assert bad is None and any("not a real number" in w for w in why)
    bad, why = run({"type": "plot", "expr": "x^2", "xlabel": "9000 wells", **R})
    assert bad is None and any("axis name" in w for w in why)                      # a number in a label must be in the narration
    net, _ = run({"type": "network", "layout": "layers", "start": "a", **R,
                  "nodes": [{"id": "a", "text": "friends", "layer": 0}, {"id": "b", "text": "strangers", "layer": 1},
                            {"id": "c", "text": "77 unicorns", "layer": 1}],
                  "edges": [["a", "b"], ["a", "c"], ["a", "zzz"], ["a", "a"]]})
    assert net["layout"] == "layers" and net["edges"] == [["a", "b"], ["a", "c"]]
    assert [n["text"] for n in net["nodes"]] == ["friends", "strangers", ""]       # an invented figure in a label is left out
    assert run({"type": "network", "nodes": [{"id": "a"}, {"id": "b"}], "edges": [["a", "b"]], **R})[0] is None
    tree, _ = run({"type": "tree", "path": "c", **R, "nodes": [{"id": "r", "parent": ""}, {"id": "b", "parent": "r"}, {"id": "c", "parent": "b"}]})
    assert tree["path"] == "c"
    assert run({"type": "tree", **R, "nodes": [{"id": "r", "parent": ""}, {"id": "b", "parent": "x"}, {"id": "c", "parent": "b"}]})[0] is None
    assert run({"type": "tree", **R, "nodes": [{"id": "r", "parent": ""}, {"id": "s", "parent": ""}, {"id": "c", "parent": "r"}]})[0] is None
    grid, _ = run({"type": "grid", "rows": 5, "cols": 5, "scan": 3, "op": "mean", "cells": [[1, 1], [9, 9]], **R})
    assert grid["scan"] == 3 and len(grid["values"]) == 25 and grid["cells"] == [[1, 1], [4, 4]] and grid["op"] == "mean"
    assert run({"type": "grid", "rows": 3, "cols": 3, "scan": 3, **R})[0]["scan"] == 0     # a window must fit inside the board
    venn, _ = run({"type": "venn", "overlap": 5, "sets": [{"text": "friends"}, {"text": "strangers"}], **R})
    assert venn["overlap"] == 0.7 and len(venn["sets"]) == 2
    assert run({"type": "venn", "sets": [{"text": "friends"}], **R})[0] is None
    cyc, _ = run({"type": "cycle", "nodes": ["friends", "news", "strangers"], **R})
    assert cyc["nodes"] == ["friends", "news", "strangers"]
    assert run({"type": "cycle", "nodes": ["friends", "news"], **R})[0] is None
    clicked = diagram.timed({"elements": [{"type": "box", "x": 30, "y": 30, "w": 20, "h": 20, "text": "", "on": "", "click": {"on": "steeper"}}]},
                            [(0.0, 0.3, "A"), (2.0, 2.4, "steeper")], 300, 30, 10)
    assert clicked["elements"][0]["click"]["at"] == 70


def test_the_second_batch_of_rich_parts_is_checked_and_normalised():
    from blogwriter import diagram
    from blogwriter.video import _verified, tex_complete
    scene = {"headline": "Run it", "narration": "Run the loop. Waves add up, the ball rolls, bars race and 40 visitors drop."}
    R = {"x": 8, "y": 8, "w": 84, "h": 76}

    def run(el):
        why = []
        d = diagram.check({"elements": [el, {"type": "label", "x": 50, "y": 94, "text": "loop"}, {"type": "dot", "x": 20, "y": 95}]},
                          scene, _verified, tex_complete, why)
        return (d["elements"][0] if d else None), why

    code, _ = run({"type": "code", "lang": "Python 3", "lines": ["x = 0", "for i in range(3):", "  x += i", ""] + ["y"] * 12,
                   "steps": [{"line": 2, "note": "i is zero right now"}, {"line": 99, "note": "no such line"}], "output": ["3"], **R})
    assert len(code["lines"]) == 9 and code["lang"] == "Python" and code["steps"] == [{"line": 2, "note": "i is zero right"}]
    assert run({"type": "code", "lines": ["only one"], **R})[0] is None
    wave, _ = run({"type": "wave", "preset": "square", "mode": "fourier", **R})
    assert [w["freq"] for w in wave["waves"]] == [1, 3, 5, 7, 9] and wave["mode"] == "fourier"
    assert run({"type": "wave", "waves": [{"freq": 3}], **R})[0] is None
    surf, _ = run({"type": "surface", "expr": "x^2+y^2", "lo": -3, "hi": 3, "descent": True, "start": [9, 9], **R})
    assert surf["descent"] and surf["start"] == [3, 3]
    assert run({"type": "surface", "expr": "x^2+zzz", **R})[0] is None            # only x and y
    bars, _ = run({"type": "bars", "items": [{"text": "a", "value": 40}, {"text": "b", "value": 99}], "to": [50, 10], "show": True, **R})
    assert bars["show"] is False and bars["to"] == [50.0, 10.0]                     # 99 is not in the narration: no numbers shown
    bars, _ = run({"type": "bars", "items": [{"text": "a", "value": 40}, {"text": "b", "value": 40}], "show": True, **R})
    assert bars["show"] is True and "to" not in bars
    assert run({"type": "bars", "items": [{"text": "a", "value": 0}, {"text": "b", "value": 0}], **R})[0] is None
    empty = run({"type": "bars", "items": [{"text": "a", "value": 40}, {"text": "b", "value": 0}], **R})
    assert empty[0] is None and any("empty bar" in w for w in empty[1])               # an empty bar says nothing
    flow, _ = run({"type": "flow", "stages": [{"text": "visitors", "share": 4}, {"text": "buyers", "share": 9}, {"text": "fans", "share": 0}], **R})
    assert [s["share"] for s in flow["stages"]] == [1.0, 1.0, 0.05]                  # shares only shrink; the first is 1
    assert run({"type": "flow", "stages": [{"text": "one"}], **R})[0] is None


def test_the_cloned_voice_is_dried_and_the_mix_is_levelled_by_one_fixed_gain():
    import importlib.util
    import os
    import numpy as np
    from blogwriter import sound
    spec = importlib.util.spec_from_file_location("clone_voice", os.path.join("blogwriter", "clone_voice.py"))
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)
    sr = 24000
    t = np.arange(int(0.5 * sr)) / sr
    burst = np.sin(2 * np.pi * 220 * t) * np.hanning(len(t))                       # a word
    tail = np.exp(-np.arange(int(0.6 * sr)) / (0.12 * sr)) * np.random.default_rng(1).normal(0, 0.08, int(0.6 * sr))
    x = np.concatenate([burst, np.zeros(int(0.6 * sr))])
    x[len(burst):len(burst) + len(tail)] += tail                                    # its room, ringing on after it
    y = cv.dry(x, sr)
    assert len(y) == len(x) and y.dtype == np.float32
    after = slice(len(burst) + int(0.1 * sr), len(burst) + int(0.5 * sr))
    assert np.sqrt((y[after] ** 2).mean()) < 0.75 * np.sqrt((x[after] ** 2).mean())   # the tail is reduced
    assert np.sqrt((y[:len(burst)] ** 2).mean()) > 0.7 * np.sqrt((burst ** 2).mean())  # the word itself stays
    pre = sound.mix_filter([1.0], [], [], None, final=False)[0]
    assert "loudnorm" not in pre and "loudnorm" in sound.mix_filter([1.0], [], [])[0]
    report = 'x\n{\n "input_i" : "-19.50",\n "input_tp" : "-6.05",\n "input_lra" : "3.50",\n "input_thresh" : "-30.32",\n "target_offset" : "-0.15"\n}'
    f = sound.two_pass_filter(report)
    assert "measured_I=-19.5" in f and "linear=true" in f and "offset=-0.15" in f
    assert sound.two_pass_filter("garbage") == "loudnorm=I=-14:TP=-1.5:LRA=11"
    assert sound.two_pass_filter(report.replace("-19.50", "-inf")) == "loudnorm=I=-14:TP=-1.5:LRA=11"


def test_the_narration_is_slower_a_part_change_waits_half_a_second_and_the_short_explains_the_whole_thing(monkeypatch, tmp_path):
    from blogwriter import video
    from blogwriter.config import Settings
    monkeypatch.delenv("NARRATION_PACE", raising=False)
    assert video.narration_pace() == 0.91
    monkeypatch.setenv("NARRATION_PACE", "0.5")
    assert video.narration_pace() == 0.8                              # never slower than 0.8
    monkeypatch.setenv("NARRATION_PACE", "fast")
    assert video.narration_pace() == 0.91
    monkeypatch.delenv("NARRATION_PACE", raising=False)
    plain = video.timeline([3.0, 3.0, 3.0], ["hook", "diagram", "diagram"])
    held = video.timeline([3.0, 3.0, 3.0], ["hook", "diagram", "diagram"], [0, video.HOLD, 0])
    assert video.HOLD == 15 and held[0][1] - plain[0][1] == 15 and held[1][2] - plain[1][2] == 15   # half a second at 30 fps
    wav = tmp_path / "x.wav"
    wav.write_bytes(b"x")
    seen = []
    monkeypatch.setattr(video, "voice_sample", lambda *a: None)
    from blogwriter import voicefarm
    monkeypatch.setattr(voicefarm, "available", lambda s: True)
    monkeypatch.setattr(voicefarm, "clone", lambda texts, s, job, log, **k: [{"ok": True, "words": [[0.0, 1.0, "Hi"], [1.0, 2.0, "there"]], "out": str(wav)}])
    monkeypatch.setattr(video, "ffmpeg", lambda args, **k: seen.append(args))
    out = video.speak_cloned([("Hi there", "v", str(tmp_path / "a.mp3"))], Settings(), str(tmp_path), lambda m: None)
    assert "rubberband=tempo=0.9100:pitch=1.0" in seen[0] and seen[0][-2:] == ["pcm_s16le", str(tmp_path / "a.mp3")]
    assert abs(out[0][1][1] - 2.0 / 0.91) < 1e-6                      # the words move with the slowed voice
    assert isinstance(out[0], video.Cloned)                           # and it is marked as already cut and verified
    assert "WHOLE" in video.SHORT_PICK and "40 seconds" in video.SHORT_PICK and "exactly 4 beats" in video.SHORT_PICK
    assert 45 < video.SHORT_MAX_SECONDS < 60


def test_the_transition_whoosh_is_back_and_can_be_switched_off(monkeypatch):
    from blogwriter import sound
    monkeypatch.delenv("WHOOSH_LEVEL", raising=False)
    assert sound.whoosh_level() == 0.12
    graph = sound.mix_filter([1.0], [5.0, 9.0], [7.0])[0]
    assert "[w0]" in graph and "[w1]" in graph and "[h0]" in graph
    monkeypatch.setenv("WHOOSH_LEVEL", "0")
    assert "[w0]" not in sound.mix_filter([1.0], [5.0, 9.0], [7.0])[0]
    monkeypatch.setenv("WHOOSH_LEVEL", "loud")
    assert sound.whoosh_level() == 0.12


def test_a_lesson_opens_with_a_welcome_a_definition_and_the_road_ahead():
    from blogwriter import video
    brief = {"opening": "a surprising fact", "channel": "Adyora"}
    edu = video.opening_rule(brief, "education", "Central Limit Theorem")
    assert "Welcome to Adyora" in edu and "Central Limit Theorem" in edu and "WHAT IT IS" in edu
    assert "does NOT dive straight into the lesson" in edu and "exactly these four beats" in edu
    assert "WHY IT MATTERS" in edu and "never a quip" in edu and "from today's world" in edu
    assert video.opening_rule(brief, "concept", "Entropy").startswith("The video does NOT dive straight")
    news = video.opening_rule(brief, "news", "A story")
    assert news.startswith("a surprising fact") and "No greeting" in news       # news still opens cold
    assert "open cold" not in video.VOICE


def test_the_clone_is_given_the_cleanest_ten_seconds_of_the_recording_not_its_start():
    import importlib.util
    import os
    import numpy as np
    spec = importlib.util.spec_from_file_location("clone_voice", os.path.join("blogwriter", "clone_voice.py"))
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)
    sr = 24000
    rng = np.random.default_rng(2)
    t = np.arange(sr) / sr
    word = lambda: np.sin(2 * np.pi * 180 * t) * 0.3 * np.hanning(sr)
    pause = lambda hiss: rng.normal(0, hiss, int(0.5 * sr))
    noisy = np.concatenate([np.concatenate([word(), pause(0.02)]) for _ in range(8)])     # a hissy start
    clean = np.concatenate([np.concatenate([word(), pause(0.0004)]) for _ in range(8)])   # a clean middle
    x = np.concatenate([noisy, clean, noisy[: 2 * sr]])
    a, b = cv.best_window(x, sr, seconds=10)
    assert abs(a - len(noisy)) < 2 * sr and abs(b - a - 10 * sr) < 0.05 * sr   # it picks the clean part
    assert cv.best_window(x[: 5 * sr], sr, seconds=10) == (0, 5 * sr)         # a short recording is used whole
    y = cv.dry(x[a:b], sr)
    assert len(y) == b - a and np.isfinite(y).all()
    assert "temperature" in open(os.path.join("blogwriter", "clone_voice.py"), encoding="utf-8").read()


def test_junk_after_a_sentence_is_cut_where_its_speech_really_ends():
    """The voice model adds a burst of hiss a moment after a sentence ("a radio losing its signal"): the line is cut
    at the first true silence after its last word, while the word's own slowly fading last sound is kept (a looser
    cut turned "times" into "time" and "curve" into "cub")."""
    import importlib.util
    import os
    import numpy as np
    spec = importlib.util.spec_from_file_location("clone_voice", os.path.join("blogwriter", "clone_voice.py"))
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)
    sr = 24000
    rng = np.random.default_rng(1)
    t = np.arange(int(1.0 * sr)) / sr
    speech = np.sin(2 * np.pi * 180 * t) * 0.3
    hiss = rng.normal(0, 0.05, int(0.25 * sr))
    quiet = lambda s: rng.normal(0, 0.0005, int(s * sr))
    x = np.concatenate([speech, quiet(0.12), hiss, quiet(0.3)])                   # words end at 1.0 s, hiss at 1.12-1.37 s
    cut = cv.speech_end(x, sr, 1.0) / sr
    assert 1.0 <= cut <= 1.13                                                     # in the gap, before the hiss
    fade = rng.normal(0, 1, int(0.25 * sr)) * np.linspace(0.02, 0.008, int(0.25 * sr))   # an "s": 20 to 30 dB down
    y = np.concatenate([speech, fade, quiet(0.4)])                                # real tails measured: -20 to -35 dB
    assert 1.25 <= cv.speech_end(y, sr, 1.0) / sr <= 1.3                          # kept to the end
    z = np.concatenate([speech, hiss, hiss])                                      # no silence at all: 0.3 s past the word
    assert cv.speech_end(z, sr, 1.0) / sr <= 1.31
    assert cv.speech_end(np.zeros(100), sr, 0.0) == 100                           # nothing to cut in a tiny clip


def test_noise_before_the_first_word_and_after_the_last_is_trimmed_but_a_real_final_s_is_kept():
    """Measured on delivered videos: a quarter to a third of the lines began with 0.3-0.65 s of noise and many ended
    with 0.15-0.4 s. Speech keeps its short unpitched edges (an "s" at the end, an "sh" at the start), nothing more."""
    import importlib.util
    import os
    import numpy as np
    spec = importlib.util.spec_from_file_location("clone_voice", os.path.join("blogwriter", "clone_voice.py"))
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)
    sr = 24000
    rng = np.random.default_rng(3)
    t = np.arange(int(1.0 * sr)) / sr
    voice = sum(np.sin(2 * np.pi * 150 * k * t) / k for k in (1, 2, 3)) * 0.12            # pitched speech, 0.5 to 1.5 s
    noise = lambda s, a: rng.normal(0, a, int(s * sr))
    hiss_in, hiss_out = noise(0.5, 0.01), noise(0.3, 0.01)
    x = np.concatenate([hiss_in, voice, hiss_out, noise(0.3, 0.0003)])
    a, b = cv.speech_span(x, sr, 0.3, 1.5, "data")                                         # a line that ends on a vowel
    assert 0.28 <= a / sr <= 0.36 and 1.5 <= b / sr <= 1.62                                # 0.18 s lead kept; the rest of the noise gone
    a2, b2 = cv.speech_span(x, sr, 0.3, 1.5, "times")                                      # an "s" is allowed 0.14 s
    assert 1.6 <= b2 / sr <= 1.7 and b2 > b
    ok = np.concatenate([noise(0.1, 0.01), voice, noise(0.1, 0.01), noise(0.3, 0.0003)])
    a3, b3 = cv.speech_span(ok, sr, 0.1, 1.1, "data")
    assert a3 == 0 and b3 / sr >= 1.16                                                    # nothing real is lost
    whisper = noise(1.0, 0.002)
    assert cv.speech_span(whisper, sr, 0.1, 0.9, "x") == (0, len(whisper))                 # no pitch found: left as it is
    assert cv.speech_span(np.zeros(100), sr, 0.0, 0.0) == (0, 100)


def test_every_picture_waits_half_a_second_after_the_narration_and_captions_outlast_the_last_word():
    from blogwriter import video
    assert video.GAP == 15                                                        # half a second at 30 fps
    one = video.timeline([3.0], ["diagram"])[0][0]
    assert one == 90 + video.LEAD + 15 + video.TRANSITION
    lines = video.word_lines([(0.0, 1.0, "a"), (1.1, 2.0, "b"), (4.0, 5.0, "c")], 0, 42)
    assert lines[0][1] >= 2.0 and lines[-1][1] > 5.0                              # the last caption outlasts its word
    assert all(lines[k][1] <= lines[k + 1][0] + 1e-9 for k in range(len(lines) - 1))


def test_the_price_follows_the_level_and_the_size_of_the_work():
    from blogwriter.pricing import is_auto, label, price_for, snap
    assert price_for("basic", "general", 29, 63)[0] == 0 and "free" in price_for("basic", "general", 29, 63)[1]
    assert price_for("basic", "general", 50, 80)[0] == 19              # even a long basic report is a token price
    easy, mid, hard = (price_for(lv, "general", 29, 63)[0] for lv in ("basic", "intermediate", "advanced"))
    assert easy < mid < hard == 299
    assert price_for("intermediate", "business", 29, 63)[0] > mid      # professional demand costs more
    assert price_for("advanced", "upsc", 60, 150)[0] >= 499            # a big research report is priced like one
    assert price_for("advanced", "general", 400, 900)[0] == 999 and price_for("intermediate", "general", 400, 900)[0] == 199
    assert price_for("intermediate", "general", 0, 25, words=3000)[0] == 29 and price_for("nonsense", "x", 5, 5)[0] == 29
    assert snap(117) == 99 and snap(124, cap=49) == 49 and snap(124) == 149
    assert is_auto("") and is_auto(" Auto ") and not is_auto("99 INR")
    assert label(0) == "Free" and label(149) == "₹149" and label(3, "usd") == "USD 3"


def test_a_free_notes_page_says_so_and_a_refused_price_walks_up_to_99(monkeypatch):
    from blogwriter import gumroad as G
    from blogwriter.config import Settings
    from blogwriter.pipeline import blog_cta
    assert "free on Gumroad" in blog_cta({"url": "https://x"}, "0 INR", 9, 41, 18)[1]
    assert "for ₹149" in blog_cta({"url": "https://x"}, "149 INR", 9, 41, 18)[1]
    posted = []

    class R:
        def __init__(self, data):
            self.data, self.status_code, self.text = data, 200, "x"

        def json(self):
            return self.data

    def post(url, timeout=0, data=None, json=None):
        posted.append(data["price"])
        if data["price"] < 4900:                        # Gumroad refuses anything under 49 rupees
            return R({"success": False, "message": "price too low"})
        return R({"success": True, "product": {"id": "p", "short_url": "https://g/l", "currency": "inr"}})
    monkeypatch.setattr(G.requests, "post", post)
    monkeypatch.setattr(G.requests, "put", lambda *a, **k: R({"success": True}))
    monkeypatch.setattr(G.requests, "delete", lambda *a, **k: R({"success": True}))
    monkeypatch.setattr(G, "_upload", lambda token, path: "https://f")
    out = G.list_product(Settings(gumroad_token="t"), "T", "d", "x.pdf", log=lambda m: None, price_text="19 INR")
    assert posted == [1900, 2900, 4900] and out["price"] == 49.0 and out["url"] == "https://g/l"
    posted.clear()
    assert G.list_product(Settings(gumroad_token="t"), "T", "d", "x.pdf", log=lambda m: None, price_text="0 INR") == {}
    assert posted == [0]                                # a free product is tried once, never turned into a paid one


def test_the_video_email_describes_the_notes_and_attaches_the_pdf(tmp_path):
    from types import SimpleNamespace
    from blogwriter import video
    meta = {"title": "Central Limit Theorem", "pdf_pages": 29, "report_words": 8891, "verified_facts": 63, "sources": 40,
            "level": "basic", "niche": "general", "chapters": ["At a glance", "The idea"], "price_reason": "a basic topic: free",
            "gumroad": {"url": "https://g/l/x", "published": True, "price": 0, "currency": "inr"}}
    text = video.notes_section(meta)
    assert "attached as study_notes.pdf" in text and "29 pages, 8,891 words, 2 chapters, 63 verified facts" in text
    assert "PRICE: Free" in text and "LIVE" in text and "1. At a glance; 2. The idea" in text
    assert "DRAFT" in video.notes_section({**meta, "gumroad": {**meta["gumroad"], "published": False}})
    from blogwriter.storage import link_for
    pub = SimpleNamespace(storage_configured=True, s3_public_url="https://pub.example.dev")
    assert link_for(pub, "reports/x/documentary_report.pdf") == "https://pub.example.dev/reports/x/documentary_report.pdf"
    assert link_for(SimpleNamespace(storage_configured=False, s3_public_url=""), "k") == "" and link_for(pub, "") == ""
    url = "https://pub.example.dev/reports/x/documentary_report.pdf"
    assert f"PDF download (Cloudflare): {url}" in video.notes_section(meta, url)           # the Cloudflare link, not Gumroad's
    assert "link works 7 days" in video.notes_section(meta, url + "?X-Amz-Signature=abc")
    assert "PDF download" not in video.notes_section(meta)
    assert "Gumroad" not in video.notes_section({**meta, "gumroad": {}}) and video.notes_section({}) == ""   # selling paused
    assert video.notes_key("output/20261109_x", {"stored": {"documentary_report.pdf": "https://signed"}}) == \
        "reports/20261109_x/documentary_report.pdf"
    assert video.notes_key("output/x", {"stored": {}}) == ""
    assert video.fetch_notes(SimpleNamespace(storage_configured=False), "k", str(tmp_path / "n.pdf"), print) == ""
    guide = video.posting_guide({"title": "T", "tags": ["a"]}, {"en": ["l"] * 3 + ["Title", "Desc"]}, 3, [], "https://g/l/x",
                                {"gumroad": {"price": 149, "currency": "inr"}}, linked=True)
    assert "Full study notes (PDF, ₹149): https://g/l/x" in guide


def test_latex_in_prose_becomes_plain_symbols():
    from blogwriter.plainmath import plain_math
    out = plain_math(r"Let (X_1, \dots, X_n) have mean (\mu) and variance (\sigma^2); (\bar X_n - \mu)\sqrt{n} and "
                     r"SE = \frac{\sigma}{\sqrt{n}} as (n \to \infty).")
    assert out == "Let (X₁, …, Xₙ) have mean (μ) and variance (σ²); (X̄ₙ - μ)√n and SE = (σ)/(√n) as (n → ∞)."
    assert "\\" not in out
    plain = "snake_case, 2^10 and $5 stay as they are.\n\nSecond paragraph."
    assert plain_math(plain) == plain


def test_a_concept_gets_study_notes_not_a_news_documentary(monkeypatch):
    from types import SimpleNamespace
    from blogwriter import pipeline as P
    from blogwriter.config import MODES
    from blogwriter.research import Dossier
    from blogwriter.render import to_html
    from blogwriter.writer import Writer
    w = Writer(SimpleNamespace(complete_json=lambda *a, **k: (_ for _ in ()).throw(__import__("blogwriter.llm", fromlist=["LLMError"]).LLMError("no titles"))), lambda m: None)
    d = Dossier(article={"title": "Central Limit Theorem", "published": "", "source": "x"}, article_text="")
    d.sources = [{"id": 1, "url": "http://a.com/x", "title": "t", "text": ""}]
    d.angles = {n: {"facts": 3} for n in ("Story", "Importance", "Mechanism", "Examples", "Timeline", "Political")}
    d.facts = [{"claim": f"c{i}", "quote": "q", "source": 1, "angle": a, "corroboration": 0}
               for i, a in enumerate(["Story"] * 3 + ["Importance"] * 3 + ["Mechanism"] * 3 + ["Examples"] * 3 +
                                     ["Timeline"] * 3 + ["Political"] * 3)]
    news = [c["title"] for c in w.plan_documentary(d, MODES["standard"])]
    w.study = True
    notes = [c["title"] for c in w.plan_documentary(d, MODES["standard"])]
    assert len(news) >= 1 and "What It Is" not in news
    assert notes == ["What It Is", "Why It Matters", "How It Works", "Worked Examples", "Where It Came From"]
    assert "Who is involved" not in w.STUDY_GLANCE and w.at_a_glance(d)["title"].startswith("At a Glance: What It Is")
    html = to_html("# T\n\n*Study notes* · **Research date:** today\n\n## What It Is\n\nx", "T", None, "Study Notes")
    assert "Study Notes</div>" in html and "A Documentary Report" not in html and "Study notes" not in html.split("</h1>")[1][:200]
    llm = SimpleNamespace(complete_json=lambda *a, **k: {"concept": True})
    assert P.is_concept(llm, "Central Limit Theorem") is True
    assert P.is_concept(SimpleNamespace(complete_json=lambda *a, **k: {"concept": False}), "Iran war") is False
    assert P.is_concept(SimpleNamespace(complete_json=lambda *a, **k: 1 / 0), "x", lambda m: None) is False


def test_the_layout_audit_reads_the_renderer_and_repairs_the_mildest_thing_first():
    from blogwriter import layout
    line = 'audit C:\a b\audit_3_60.jpg {"frame":60,"found":[{"kind":"text-on-text","a":"changes?","b":"follower","share":0.7}]}'
    quiet = 'audit C:\a b\audit_3_90.jpg {"frame":90,"found":[]}'
    nothing = "audit C:\a b\audit_3_120.jpg {}"
    heard = layout.parse("noise\n" + line + "\n" + quiet + "\n" + nothing + "\nok x")
    assert heard == {"C:\a b\audit_3_60.jpg": [{"kind": "text-on-text", "a": "changes?", "b": "follower", "share": 0.7}],
                     "C:\a b\audit_3_90.jpg": []}                          # a frame that printed nothing is absent
    assert layout.moments(300)[-1] == 275 and layout.moments(300) == sorted(set(layout.moments(300))) and 0 in layout.moments(20)
    assert layout.shorter("When do followers actually apply changes", "apply") == ("followers actually apply", "apply")
    assert layout.shorter("Short one", "short") == ("Short one", "short")
    assert layout.shorter("one two three four five six seven", "") == ("one two three", "")
    # a diagram loses only the piece that collides (the stamp), and keeps the rest
    els = [{"type": "box", "text": "Candidate", "at": 5}, {"type": "box", "text": "Follower", "at": 9},
           {"type": "arrow", "text": "asks vote", "at": 20}, {"type": "stamp", "text": "REJECTED", "at": 40}]
    scene = {"headline": "Rejecting fuzzy memories before every single vote", "highlight": "fuzzy", "diagram": {"elements": [dict(e) for e in els]}}
    long = {"headline": "Rejecting fuzzy memories before every single vote", "highlight": "fuzzy", "diagram": {"elements": [dict(e) for e in els]},
            "graphic": None}
    found = [{"kind": "text-on-text", "a": "Candidate", "b": "REJECTED"}]
    assert "stamp" in layout.repair(scene, long, 0, lambda g: g, found)
    assert [e["type"] for e in long["diagram"]["elements"]] == ["box", "box", "arrow"] and len(scene["diagram"]["elements"]) == 3
    # nothing named in the findings (or too few pieces left): the headline is cut, then the picture simplified, then the headline dropped
    assert "headline cut" in layout.repair(scene, long, 1, lambda g: g, [])
    assert scene["headline"] == layout.shorter("Rejecting fuzzy memories before every single vote", "fuzzy")[0]
    assert "picture replaced" in layout.repair(scene, long, 2, lambda g: {**g, "timed": True}, [])
    assert long["diagram"] is None and "diagram" not in scene and long["graphic"] == {"type": "kinetic", "nodes": [], "timed": True}
    assert layout.repair(scene, long, 2, lambda g: g, []) == "headline removed" and long["headline"] == ""
    assert layout.repair(scene, long, 3, lambda g: g, []) == ""                  # nothing left to simplify


def test_a_stamp_may_not_cover_other_pieces_of_a_diagram():
    from blogwriter import diagram
    els = [{"type": "box", "x": 10, "y": 40, "w": 25, "h": 18, "text": "Candidate", "size": "m", "color": "cool"},
           {"type": "stamp", "x": 24, "y": 49, "text": "REJECTED", "size": "m", "color": "accent"}]
    assert diagram.collision(els) is not None
    els[1]["x"] = 62
    assert diagram.collision(els) is None


def test_the_layout_audit_covers_the_short_and_the_captions_that_run_over_each_shot():
    from types import SimpleNamespace
    from blogwriter import layout, video
    caps = [{"from": 10, "to": 40, "text": "a"}, {"from": 130, "to": 150, "text": "b"}, {"from": 200, "to": 230, "text": "c"}]
    assert layout.shot_captions(caps, 100, 100) == [{"from": 30, "to": 50, "text": "b"}]         # shifted to the shot's own clock
    # a Short's shot is drawn in the vertical picture, with its own captions, and repaired in place
    seen = []

    def fake(app_dir, shots, job, log, timeout=0, composition="Long", tag=""):
        seen.append((composition, tag, shots[0][1]["captions"]))
        bad = [x for _, p, _ in shots for x in p["scenes"] if x.get("headline") == "a very long headline for a short beat"]
        return {i: ([{"kind": "text-on-text", "a": "x", "b": "caption: y"}] if bad else []) for i in {s[0] for s in shots}}

    real = layout.audit
    layout.audit = fake
    try:
        view = {"kind": "graph", "frames": 200, "headline": "a very long headline for a short beat", "highlight": "long",
                "graphic": {"type": "stack", "nodes": []}}
        me = SimpleNamespace(log=lambda m: None, audit_shots=lambda *a: video.VideoMaker.audit_shots(me, *a))
        video.VideoMaker.audit_short(me, [view], [{"from": 5, "to": 50, "text": "hi"}], [0], [[]], {"bg": "#000"}, "job")
    finally:
        layout.audit = real
    assert seen[0][0] == "Short" and seen[0][1] == "_short_en" and seen[0][2] == [{"from": 5, "to": 50, "text": "hi"}]
    assert view["headline"] == "a very long"                  # cut to three words around the highlight


def _fake_voice(parts, sr=24000):
    """Synthetic speech for the voice checker: a harmonic burst per word, silence or noise between. parts: ("w", secs)
    or ("s", secs of silence) or ("n", secs of noise). -> (samples, [[start, end, word]])"""
    import numpy as np
    rng = np.random.default_rng(1)
    out, words, t = [], [], 0.0
    for kind, secs in parts:
        n = int(secs * sr)
        if kind == "w":
            tt = np.arange(n) / sr
            y = sum(np.sin(2 * np.pi * 140 * h * tt) / h for h in range(1, 12)) * np.sin(np.pi * np.arange(n) / n) ** 0.5 * 0.2
            words.append([round(t, 3), round(t + secs, 3), f"w{len(words)}"])
        elif kind == "n":
            y = rng.normal(0, 0.05, n)
        else:
            y = np.zeros(n)
        out.append(y)
        t += secs
    return np.concatenate(out).astype("float32"), words


def test_the_voice_checker_finds_lost_words_holes_and_noise_and_mends_them():
    import numpy as np
    from blogwriter import voicecheck as vc
    sr = 24000
    # what a take said against the script: recogniser slips and spelling variants pass, lost and garbled words do not
    assert vc.fidelity("Add the four totals, then divide by 4.", "add the 4 totals then divide by four")[0] == 0
    assert vc.fidelity("It's the ultimate fence sitter.", "it's the ultimate fence sitter")[0] == 0
    assert vc.fidelity("Pick a checkout lane at the check out.", "pick a check out lane at the checkout")[0] == 0
    bad, notes = vc.fidelity("It's the ultimate fence sitter.", "it's the ultimate friend sitar")
    assert bad >= 2 and "fence" in notes[0]
    lost, notes = vc.fidelity("which option wins the popularity contest", "which option")
    assert lost == 4 and "wins the popularity contest" in notes[0]
    # a clean take, one with a 1.2 s hole in the middle, one with static between two words
    clean, words = _fake_voice([("w", 0.4), ("s", 0.25), ("w", 0.4), ("s", 0.2), ("w", 0.5)])
    script = " ".join(w[2] for w in words)
    assert vc.judge(script, clean, sr, words)["clean"]
    holed, hw = _fake_voice([("w", 0.4), ("s", 1.2), ("w", 0.4), ("s", 0.2), ("w", 0.5)])
    j = vc.judge(" ".join(w[2] for w in hw), holed, sr, hw)
    assert not j["clean"] and len(j["holes"]) == 1 and abs((j["holes"][0][1] - j["holes"][0][0]) - 1.2) < 0.1
    noisy, nw = _fake_voice([("w", 0.4), ("n", 0.3), ("w", 0.4), ("s", 0.2), ("w", 0.5)])
    j = vc.judge(" ".join(w[2] for w in nw), noisy, sr, nw)
    assert not j["clean"] and len(j["junk"]) == 1 and j["junk"][0][0] > 0.35
    # mended: the hole is shortened, the words keep their order and move with the cut, the noise is faded out
    fixed, fw = vc.mend(holed, sr, hw)
    assert abs(len(fixed) / sr - (len(holed) / sr - (1.2 - vc.HOLE_TO))) < 0.05
    assert fw[1][0] < hw[1][0] - 0.8 and fw[2][0] < hw[2][0] - 0.8 and fw[0] == hw[0]
    assert vc.judge(" ".join(w[2] for w in fw), fixed, sr, fw)["clean"]
    calm, cw = vc.mend(noisy, sr, nw)
    quiet = calm[int(0.56 * sr):int(0.62 * sr)]
    assert np.abs(quiet).max() < 0.2 * np.abs(noisy[int(0.56 * sr):int(0.62 * sr)]).max()
    # the lengths of clips: WAV by its header, MP3 by its bitrate
    import wave
    from blogwriter import video
    path = str(__import__("pathlib").Path(__import__("tempfile").mkdtemp()) / "a.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\x00\x00" * 36000)
    assert abs(video.audio_seconds(path) - 1.5) < 1e-6


def test_the_pace_uses_rubberband_and_falls_back_to_atempo_and_a_cloned_line_is_not_cut_again(monkeypatch, tmp_path):
    from blogwriter import video
    seen = []

    def no_rubberband(args, **k):
        seen.append(args)
        if any("rubberband" in str(a) for a in args):
            raise RuntimeError("no such filter")
    monkeypatch.setattr(video, "ffmpeg", no_rubberband)
    video.slow_down("in.wav", "out.wav", 0.91)
    assert "rubberband=tempo=0.9100:pitch=1.0" in seen[0] and "atempo=0.9100" in seen[1] and seen[1][-1] == "out.wav"
    assert "pcm_s16le" in seen[1] and not any("mp3" in str(a) or "48k" in str(a) for a in seen[1])      # lossless
    seen.clear()
    video.slow_down("in.wav", "out.wav", 1.0)                      # full speed: no stretching at all
    assert len(seen) == 1 and "-af" not in seen[0]
    words = video.Cloned([(0.0, 1.0, "a")])
    assert video.tighten(str(tmp_path / "never_read.wav"), words) is words      # already cut at its real edges and verified


def _stem(path, seconds, spans, speech_db, floor_db, sr=48000):
    """A stereo wav: noise (300-3400 Hz-ish) at speech_db inside spans, a steady hum at floor_db everywhere else."""
    import wave
    import numpy as np
    t = np.arange(int(seconds * sr)) / sr
    x = np.sin(2 * np.pi * 440 * t) * 10 ** (floor_db / 20) * 1.414
    rng = np.random.default_rng(1)
    for a, b in spans:
        k = slice(int(a * sr), int(b * sr))
        x[k] = (np.sin(2 * np.pi * 700 * t[k]) + np.sin(2 * np.pi * 1500 * t[k]) * 0.5) * 10 ** (speech_db / 20) * 0.9
    pcm = (np.clip(np.stack([x, x], 1), -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def test_the_music_level_in_the_pauses_is_measured_and_the_bed_is_lowered_until_it_is_well_under_the_voice(tmp_path, monkeypatch):
    from blogwriter import sound, video
    spans = [(1.0, 4.0), (4.8, 8.0), (9.0, 12.0)]
    voice, bed = str(tmp_path / "v.wav"), str(tmp_path / "b.wav")
    _stem(voice, 13, spans, -18, -90)
    _stem(bed, 13, [], -90, -30)                                     # a bed 12 dB under the voice, steady
    speech, pause, n = sound.pause_margin(voice, bed, spans)
    assert n == 2 and 9 < speech - pause < 15                         # about 12 dB under: too loud
    _stem(bed, 13, [], -90, -45)
    assert 24 < sound.pause_margin(voice, bed, spans)[0] - sound.pause_margin(voice, bed, spans)[1] < 30
    assert sound.pause_margin(voice, bed, [(1.0, 4.0)]) is None       # no pause, nothing to compare
    assert sound.pause_margin(str(tmp_path / "missing.wav"), bed, spans) is None
    # the loop: measured 6 dB under -> lowered by 12.5 dB (to reach 18.5), then measured again and left alone
    answers = iter([(-18.0, -24.0, 5), (-18.0, -36.6, 5)])
    monkeypatch.setattr(video, "ffmpeg", lambda args, timeout=0: None)
    monkeypatch.setattr(sound, "pause_margin", lambda v, b, s: next(answers))
    monkeypatch.setattr(video, "audio_seconds", lambda c: 3.0)
    logs = []
    gain = video.music_gain_for(["a.wav", "b.wav"], [1.0, 6.0], None, [], str(tmp_path / "pre.wav"), logs.append, 12.0)
    assert abs(gain - 10 ** (-12.5 / 20)) < 1e-6 and len(logs) == 2 and "6.0 dB under" in logs[0] and "18.6 dB under" in logs[1]
    # a measurement that cannot be made must not cost the video
    monkeypatch.setattr(video, "ffmpeg", lambda args, timeout=0: (_ for _ in ()).throw(RuntimeError("no ffmpeg")))
    assert video.music_gain_for(["a.wav"], [1.0], None, [], str(tmp_path / "pre2.wav"), logs.append, 5.0) == 1.0
    assert "check failed" in logs[-1]


def test_the_delivered_file_is_checked_the_way_a_player_meets_it(tmp_path):
    import shutil
    import subprocess
    from blogwriter import video
    exe = video.ffmpeg_exe()
    if not (shutil.which(exe) or os.path.exists(exe)):
        pytest.skip("no ffmpeg")
    good, odd = str(tmp_path / "good.mp4"), str(tmp_path / "odd.mp4")
    src = ["-f", "lavfi", "-i", "testsrc=size=320x240:rate=30:duration=2", "-f", "lavfi", "-i", "sine=duration=2"]
    subprocess.run([exe, "-v", "error", "-y", *src, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "30", "-c:a", "aac",
                    "-shortest", good], check=True)
    ok = video.playback_check(good)
    assert ok["codec"] == "h264" and ok["pix_fmt"] == "yuv420p" and ok["size"] == "320x240" and ok["problems"] == []
    assert ok["frames"]["v"] == 60 and ok["irregular"] == {"v": 0, "a": 0} and abs(ok["ends"]["v"] - ok["ends"]["a"]) < 0.25
    subprocess.run([exe, "-v", "error", "-y", *src, "-c:v", "libx264", "-pix_fmt", "yuv444p", "-c:a", "aac", "-shortest", odd],
                   check=True)
    assert any("pixel format yuv444p" in p for p in video.playback_check(odd)["problems"])
    assert "fine" in ok["summary"] and "PROBLEMS" in video.playback_check(odd)["summary"]


def test_after_every_video_only_the_newest_four_video_folders_stay(tmp_path, monkeypatch):
    # the owner: one video file (no 1080p copy), and after each video every folder but the last 3 plus this one goes
    from blogwriter import video
    assert video.KEEP_VIDEOS == 4 and not hasattr(video, "review_copy")
    maker = video.VideoMaker.__new__(video.VideoMaker)
    maker.s, logs, kept = object(), [], []
    maker.log = logs.append
    monkeypatch.setattr(video, "keep_latest_runs", lambda s, keep, log: kept.append(keep))
    monkeypatch.setattr(video, "upload_run", lambda s, out, names, log, prefix: {"long_video_en.mp4": "https://x"})
    maker.deliver(str(tmp_path / "run1"), str(tmp_path), {"long_video_en.mp4": "video"}, {"title": "t"}, email=False)
    assert kept == [4]
    # nothing stored (no storage, a failed upload): nothing is deleted
    monkeypatch.setattr(video, "upload_run", lambda s, out, names, log, prefix: {})
    maker.deliver(str(tmp_path / "run2"), str(tmp_path), {"long_video_en.mp4": "video"}, {"title": "t"}, email=False)
    assert kept == [4]
    # a clean-up that fails never costs the video
    monkeypatch.setattr(video, "upload_run", lambda s, out, names, log, prefix: {"long_video_en.mp4": "https://x"})
    monkeypatch.setattr(video, "keep_latest_runs", lambda s, keep, log: (_ for _ in ()).throw(RuntimeError("bucket")))
    maker.deliver(str(tmp_path / "run3"), str(tmp_path), {"long_video_en.mp4": "video"}, {"title": "t"}, email=False)
    assert "clean-up skipped" in logs[-1]

class _ListingBucket:
    """Just enough of an S3 client for the clean-up: a paginator that lists keys, and delete_objects."""
    def __init__(self, objects, fail=False):
        self.objects, self.deleted, self.fail = objects, [], fail

    def get_paginator(self, name):
        bucket = self

        class P:
            def paginate(self, Bucket, Prefix=""):
                if bucket.fail:
                    raise RuntimeError("network down")
                yield {"Contents": [o for o in bucket.objects if o["Key"].startswith(Prefix)]}
        return P()

    def delete_objects(self, Bucket, Delete):
        self.deleted += [o["Key"] for o in Delete["Objects"]]


def _bucket_objects(now):
    def obj(key, days_old, size=1000):
        return {"Key": key, "LastModified": now - timedelta(days=days_old), "Size": size}
    out = []
    for name, age in (("20261101_a", 10), ("20261104_b", 7), ("20261107_c", 4), ("20261109_d", 2), ("20261111_e", 0.2)):
        out += [obj(f"videos/{name}/long_video_en.mp4", age, 10**9), obj(f"videos/{name}/short_en.mp4", age),
                obj(f"videos/{name}/thumbnail.png", age), obj(f"videos/{name}/notes.pdf", age)]
    out += [obj("videos/loose.txt", 30), obj("reports/20261031_x/documentary_report.pdf", 12),
            obj("reports/20261031_x/article.md", 12), obj("voices/narrator.m4a", 40), obj("voice-farm/1/done.txt", 9)]
    return out


def _settings():
    from blogwriter.config import Settings
    return Settings(s3_endpoint="https://x", s3_bucket="b", s3_access_key="k", s3_secret_key="s")

def test_the_weekly_clean_up_keeps_the_three_newest_videos_and_every_pdf(monkeypatch):
    from blogwriter import storage
    now = datetime.now(timezone.utc)
    fake = _ListingBucket(_bucket_objects(now))
    monkeypatch.setattr(storage, "_client", lambda settings: fake)
    logs = []
    r = storage.keep_latest_runs(_settings(), keep=3, log=logs.append)
    # the 3 newest (e, d, c) stay whole; a and b are emptied, but their PDFs stay
    assert r["kept"] == ["20261111_e", "20261109_d", "20261107_c"] and r["emptied"] == ["20261104_b", "20261101_a"]
    assert sorted(fake.deleted) == sorted(f"videos/{n}/{f}" for n in ("20261101_a", "20261104_b")
                                          for f in ("long_video_en.mp4", "short_en.mp4", "thumbnail.png"))
    assert r["kept_pdfs"] == 2 and r["deleted_files"] == 6 and r["deleted_bytes"] > 2 * 10 ** 9
    # nothing outside videos/<run>/ was touched: reports, the voice sample, the farm, a loose file
    assert not any(k.startswith(("reports/", "voices/", "voice-farm/")) or k == "videos/loose.txt" for k in fake.deleted)
    assert not any(k.lower().endswith(".pdf") for k in fake.deleted)
    fake.deleted.clear()                                     # a folder whose Reels are not out yet stays whole
    monkeypatch.setattr(storage, "get_text", lambda s, key, s3=None: json.dumps([{"folder": "20261104_b", "item": "short", "due": now.timestamp()}]))
    r = storage.keep_latest_runs(_settings(), keep=3, log=logs.append)
    assert "20261104_b" in r["kept"] and not any("20261104_b" in k for k in fake.deleted) and any("20261101_a" in k for k in fake.deleted)


def test_the_clean_up_does_nothing_on_a_dry_run_a_doubt_or_a_fresh_folder(monkeypatch):
    from blogwriter import storage
    now = datetime.now(timezone.utc)
    fake = _ListingBucket(_bucket_objects(now))
    monkeypatch.setattr(storage, "_client", lambda settings: fake)
    r = storage.keep_latest_runs(_settings(), keep=3, dry_run=True, log=lambda m: None)
    assert fake.deleted == [] and r["deleted_files"] == 6 and r["dry_run"] is True
    # a folder younger than a day is never deleted, even when it is not among the newest
    storage.keep_latest_runs(_settings(), keep=1, log=lambda m: None)
    assert not any("20261111_e" in k for k in fake.deleted) and any("20261109_d" in k for k in fake.deleted)
    # a listing that fails deletes nothing, and so does an empty one
    broken, logs = _ListingBucket(_bucket_objects(now), fail=True), []
    monkeypatch.setattr(storage, "_client", lambda settings: broken)
    storage.keep_latest_runs(_settings(), log=logs.append)
    assert broken.deleted == [] and "FAILED" in logs[-1]
    empty = _ListingBucket([])
    monkeypatch.setattr(storage, "_client", lambda settings: empty)
    storage.keep_latest_runs(_settings(), log=logs.append)
    assert empty.deleted == [] and "nothing done" in logs[-1]
    # a refused prefix (anything but videos/...) and a keep below one do nothing
    assert storage.keep_latest_runs(_settings(), prefix="reports/", log=logs.append)["deleted_files"] == 0
    assert storage.keep_latest_runs(_settings(), keep=0, log=logs.append)["deleted_files"] == 0


def test_a_hissy_take_is_rejected_by_the_checker_and_a_hissy_line_is_cleaned_before_mixing(tmp_path, monkeypatch):
    import shutil
    import subprocess
    import wave
    import numpy as np
    from blogwriter import video, voicecheck as vc
    sr = 24000
    voice, words = _fake_voice([x for k in range(8) for x in (("w", 0.3), ("s", 0.08))])
    assert vc.judge(" ".join(w[2] for w in words), voice, sr, words)["clean"]
    # the same voice with broadband noise through every word (the voice model's hiss): rejected, and costly in the score
    rng = np.random.default_rng(3)
    hissy = (voice + rng.normal(0, 0.03, len(voice)) * (np.abs(voice) > 0.01)).astype("float32")
    j = vc.judge(" ".join(w[2] for w in words), hissy, sr, words)
    assert j["hiss"] > vc.HISS_MAX and not j["clean"] and j["score"] > vc.judge("a b c d", voice, sr, words)["score"] + 5
    # the repair: a clean line is left alone, a hissy one is replaced by a cleaner copy, the original stays
    exe = video.ffmpeg_exe()
    if not (shutil.which(exe) or os.path.exists(exe)) or "afftdn" not in subprocess.run(
            [exe, "-hide_banner", "-filters"], capture_output=True, text=True).stdout:
        pytest.skip("no ffmpeg with afftdn")

    def write(path, x):
        with wave.open(path, "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    good, bad = str(tmp_path / "good.wav"), str(tmp_path / "bad.wav")
    write(good, voice * 1.5)
    write(bad, np.clip(hissy * 1.5, -1, 1))
    logs = []
    out = video.repair_hiss([good, bad], logs.append)
    assert out[0] == good and out[1] == bad + ".denoised.wav" and os.path.exists(bad)
    _, y = video.sound._read_mono(out[1])
    assert vc.hiss_ratio(y, sr) < vc.hiss_ratio(hissy * 1.5, sr) - 3
    assert len(logs) == 1 and "line 2 was hissy" in logs[0]
    # silence and very short lines are never "repaired"
    quiet = str(tmp_path / "quiet.wav")
    write(quiet, np.zeros(sr * 2, "float32"))
    assert video.repair_hiss([quiet], logs.append) == [quiet] and len(logs) == 1


def test_websites_are_never_credited_as_the_ones_who_say_things():
    # the owner: "those are web sites, not the scholars"
    from blogwriter.writer import site_stems, strip_site_credits as s
    urls = ["https://en.wikipedia.org/wiki/Median", "https://www.statisticsbyjim.com/basics/x",
            "https://online.stat.psu.edu/stat500"]
    assert site_stems(urls) == ["wikipedia", "statisticsbyjim"]           # "psu" is too short to be sure of
    assert s("According to Wikipedia, the median is the middle value.", urls) == "The median is the middle value."
    assert s("As GeeksforGeeks puts it, a sample is a small group. Easy.") == "A sample is a small group. Easy."
    assert s("The mean is the balance point, according to Statistics by Jim.", urls) == "The mean is the balance point."
    assert s("Wikipedia says that the mode is the most common value.") == "The mode is the most common value."
    assert s("A poll asks a thousand people, as Investopedia notes.") == "A poll asks a thousand people."
    assert s("Even Wikipedia has a page on this. The median ignores outliers.") == "The median ignores outliers."
    for fine in ("Florence Nightingale used charts, and she said data could persuade.", "In nature, averages hide a lot.",
                 "Statistics by itself proves nothing.", "Math is fun, they said.", "The medium sized sample works.",
                 "Reuters reports that the vote was close."):
        assert s(fine, urls) == fine
    # written notes: the credit goes, headings and tables stay, nothing else is dropped
    notes = "## Mean\n\nAccording to Wikipedia, the mean is the sum divided by the count.\n\n| a | b |\n|---|---|"
    assert s(notes, urls, drop=False) == "## Mean\n\nThe mean is the sum divided by the count.\n\n| a | b |\n|---|---|"
    # the script prompt no longer asks for named sources
    from blogwriter import video
    assert "Name sources naturally" not in video.SCRIPT_PROMPT and "Wikipedia says" in video.SCRIPT_PROMPT


def test_lesson_titles_carry_the_topic_and_a_catchy_hook():
    # the owner: titles generic (the topic, for search) and catchy (a hook, for the feed)
    from blogwriter.video import topic_title as t
    t1 = "What statistics is: descriptive vs inferential, population vs sample"
    hooked = "Mean, Median and Mode: Which Average Is Lying to You?"
    assert t(hooked, "Mean, Median and Mode") == hooked                                   # topic first, then a hook
    good = "What Is Statistics? Descriptive vs Inferential, Population vs Sample"
    assert t(good, t1) == good
    # a hook that forgot the topic gets the topic in front, when it fits
    assert t("Why the Bell Curve Shows Up Everywhere", "Central limit theorem") ==         "Central Limit Theorem: Why the Bell Curve Shows Up Everywhere"
    assert t("Descriptive vs Inferential Statistics", t1) != "Descriptive vs Inferential Statistics"   # half the topic
    # fake shock is never kept
    assert t("Mean, Median and Mode: You WON'T BELIEVE This!!", "Mean, Median and Mode") == "Mean, Median and Mode"
    assert t("x", "p-values and the t-test") == "p-values and the t-test: x"
    # a course line is a syllabus entry: the subject and one of its own words make a title
    sd = "System Design: caching strategies, cache-aside, write-through, write-back and LRU eviction"
    assert t("System Design: Caching Tricks Behind Netflix", sd) == "System Design: Caching Tricks Behind Netflix"
    assert t("Caching Tricks Behind Netflix", sd).startswith("System Design: Caching Strategies")   # no subject
    assert t("System Design: How Netflix Streams", sd) != "System Design: How Netflix Streams"      # no detail word
    # a paper: the catalogue label and the credit in brackets are not words the title must carry ("Vaswani Et al." was shown as a title)
    paper = "AI Research Paper: Attention Is All You Need (Vaswani et al., 2017), the Transformer"
    assert t("Transformer Architecture: Why Attention Is All You Need", paper) == "Transformer Architecture: Why Attention Is All You Need"
    assert "et al." in t("x", paper) and "Et" not in t("x", paper)

def test_a_hissy_line_is_spoken_again_and_never_swapped_for_a_hissier_take(tmp_path, monkeypatch):
    # the owner still heard hiss in a quiz: the re-speak with more takes judged only unsure words, so a hissy take
    # with clearer words won
    from blogwriter import video, voicefarm
    from blogwriter.config import Settings
    a, b, c = (tmp_path / n for n in ("a.wav", "b.wav", "c.wav"))
    for f in (a, b, c):
        f.write_bytes(b"x")
    monkeypatch.setattr(voicefarm, "available", lambda s: True)
    monkeypatch.setattr(voicefarm, "clone", lambda texts, s, job, log, **k: [
        {"ok": True, "words": [[0, 1, "hissy"]], "out": str(a), "checks": {"bad": 0, "hiss": -29.3}},
        {"ok": True, "words": [[0, 1, "fine"]], "out": str(b), "checks": {"bad": 0, "hiss": -44.0}}])
    monkeypatch.setattr(video, "ffmpeg", lambda args, **k: None)
    monkeypatch.setattr(video, "align_words", lambda text, words: [tuple(w) for w in words])
    monkeypatch.setenv("VOICE_PYTHON", __import__("sys").executable)
    jobs = [("Can you?", "v", str(tmp_path / "1.wav")), ("Yes.", "v", str(tmp_path / "2.wav"))]
    asked, logs = [], []

    def again(take):
        def clone_here(py, jobs_, which, s, job, log, *a):
            asked.append((which, os.environ.get("CLONE_TAKES")))
            return {0: take}
        return clone_here
    # a re-take that is as hissy (and has a wrong word) is not used
    monkeypatch.setattr(video, "clone_here", again({"ok": True, "words": [[0, 1, "worse"]], "out": str(c),
                                                       "checks": {"bad": 1, "hiss": -30.0}}))
    out = video.speak_cloned(jobs, Settings(), str(tmp_path), logs.append)
    assert asked == [([0], "16")] and out[0][0][2] == "hissy" and out[1][0][2] == "fine"
    assert any("1 hissy" in m for m in logs) and any("still hissy" in m for m in logs)
    # a clean re-take wins, even with one unsure word: hiss is heard by every viewer
    c.write_bytes(b"x")
    b.write_bytes(b"x")                            # the first call used up line 2's audio
    monkeypatch.setattr(video, "clone_here", again({"ok": True, "words": [[0, 1, "clean"]], "out": str(c),
                                                       "checks": {"bad": 1, "hiss": -42.0}}))
    out = video.speak_cloned(jobs, Settings(), str(tmp_path), lambda m: None)
    assert out[0][0][2] == "clean"


def test_quiz_lines_are_held_to_a_stricter_hiss_limit_and_quizzes_can_be_switched_off(tmp_path, monkeypatch):
    import shutil
    import subprocess
    import wave
    import numpy as np
    from blogwriter import video, voicecheck as vc
    assert vc.HISS_STRICT_MAX < vc.HISS_MAX and vc.HISS_STRICT_TO < vc.HISS_FIX_TO
    assert all("lowpass" in f for f in video.HISS_LADDER)            # the band above what hiss_ratio sees is cut too
    exe = video.ffmpeg_exe()
    if not (shutil.which(exe) or os.path.exists(exe)) or "afftdn" not in subprocess.run(
            [exe, "-hide_banner", "-filters"], capture_output=True, text=True).stdout:
        pytest.skip("no ffmpeg with afftdn")
    sr = 24000
    voice, words = _fake_voice([x for k in range(8) for x in (("w", 0.3), ("s", 0.08))])
    rng = np.random.default_rng(5)
    noise = rng.normal(0, 1, len(voice)) * (np.abs(voice) > 0.01)
    # a little hiss: fine in a normal line, too much for a quiz line, where the music stops
    for amount in np.linspace(0.002, 0.03, 40):
        some = (voice + noise * amount).astype("float32")
        if vc.HISS_STRICT_MAX + 0.5 < vc.hiss_ratio(some, sr) < vc.HISS_MAX - 0.5:
            break
    else:
        pytest.skip("no noise level in the band")
    path = str(tmp_path / "line.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes((np.clip(some * 1.5, -1, 1) * 32767).astype("<i2").tobytes())
    logs = []
    assert video.repair_hiss([path], logs.append) == [path] and not logs                 # a normal line: left alone
    out = video.repair_hiss([path], logs.append, strict={0})
    assert out == [path + ".denoised.wav"] and "quiz line 1 was hissy" in logs[0]
    _, y = video.sound._read_mono(out[0])
    assert vc.hiss_ratio(y, sr) < vc.hiss_ratio(some, sr) - 3
    # quizzes are OFF by default (the owner asked to remove them); QUIZZES=on brings them back
    monkeypatch.delenv("QUIZZES", raising=False)
    assert not video.quizzes_on()
    brief = video.check_brief({"minutes": 9}, "education")
    text, _ = video.shape_prompt(brief, "education", "Mean", "1. [x] a | b")
    assert "NO QUIZ" in text
    monkeypatch.setenv("QUIZZES", "on")
    assert video.quizzes_on() and "NO QUIZ" not in video.shape_prompt(brief, "education", "Mean", "1. [x] a | b")[0]


def test_a_line_without_a_website_credit_is_left_exactly_as_written():
    from blogwriter.writer import strip_site_credits as s
    for line in ("the man who decided data needed more folders. ... It is impressive",
                 "a deeply philosophical question:  which item?", "Wait , what?"):
        assert s(line) == line


def test_the_video_email_is_a_clean_page_with_upload_buttons_and_no_pasted_links():
    from urllib.parse import unquote
    from blogwriter import email_page
    links = {"long_video_en.mp4": "https://r2/long?sig=1", "short_en.mp4": "https://r2/short?sig=2",
             "thumbnail.png": "https://r2/t.png", "study_notes.pdf": "https://r2/n.pdf"}
    yt = {"title": "Mean, Median and Mode: Which Average Lies?", "description": "Three averages.\n\n#Statistics",
          "tags": ["statistics", "mean"], "short_title": "Mean, Median and Mode #Shorts"}
    page, text = email_page.build(yt["title"], links, yt, "QUALITY CHECK: 9/10", ["29 pages"], "owner/repo",
                                  "20261113_053132_Mean", 4)
    # links sit behind words: no URL is shown as text, every one is a link
    for url in links.values():
        assert f'href="{url}"' in page and f">{url}<" not in page
    assert page.count(">Download</a>") == 4 and "Upload video to YouTube" in page and "Upload both" in page
    assert "Which Average Lies?" in page and "#Statistics" in page and "29 pages" in page
    # the button opens a ready-filled issue; only pressing Create there uploads
    up = email_page.upload_url("owner/repo", "video", "20261113_053132_Mean", yt["title"])
    assert up.startswith("https://github.com/owner/repo/issues/new?title=") and \
        unquote(up.split("title=")[1].split("&")[0]) == "upload video 20261113_053132_Mean"
    assert "Upload the video:" in text and "Long video (2K): https://r2/long?sig=1" in text
    # no buttons when the repository is unknown (a run on a laptop) or nothing was stored
    assert "Upload video" not in email_page.build("T", {}, None, "", [], "owner/repo", "r", 4)[0]
    assert "Upload video" not in email_page.build("T", links, None, "", [], "", "r", 4)[0]


def test_with_the_relay_one_click_uploads_and_the_key_never_lands_in_the_run_folder(monkeypatch):
    from urllib.parse import parse_qs, urlsplit
    from blogwriter import email_page
    links = {"long_video_en.mp4": "https://r2/long?sig=1", "short_en.mp4": "https://r2/short?sig=2"}
    monkeypatch.setenv("UPLOAD_BUTTON_URL", "https://adyora-upload.example.workers.dev/")
    page, text = email_page.build("T", links, None, "", [], "owner/repo", "20261113_053132_Mean", 4, "k" * 32)
    up = email_page.click_url(email_page.button_base(), "both", "20261113_053132_Mean", "k" * 32)
    assert up.startswith("https://adyora-upload.example.workers.dev/upload?")
    assert parse_qs(urlsplit(up).query) == {"what": ["both"], "run": ["20261113_053132_Mean"], "key": ["k" * 32]}
    assert "github.com" not in page.split("Download")[0] and "One click" in page and "Create" not in page
    assert "Upload the Short: https://adyora-upload" in text
    # no key stored (or no relay): the buttons fall back to the GitHub page
    assert "issues/new" in email_page.build("T", links, None, "", [], "owner/repo", "r", 4)[0]
    monkeypatch.delenv("UPLOAD_BUTTON_URL")
    assert "issues/new" in email_page.build("T", links, None, "", [], "owner/repo", "r", 4, "k" * 32)[0]
    # the relay and the workflow agree on the names
    worker = open(os.path.join(os.path.dirname(__file__), "..", "upload_worker", "worker.js"), encoding="utf-8").read()
    toml = open(os.path.join(os.path.dirname(__file__), "..", "upload_worker", "wrangler.toml"), encoding="utf-8").read()
    assert "videos/${run}/upload_key.txt" in worker and "uploads/${run}/requested-${item}.json" in worker
    assert 'WORKFLOW = "youtube-upload.yml"' in toml and "timingSafeEqual" in worker


def test_an_item_already_on_youtube_is_never_uploaded_twice(monkeypatch, tmp_path):
    import json as _json
    from blogwriter import storage, youtube
    store = {"uploads/20261113_053132_Mean/video.json": _json.dumps({"id": "abc", "url": "https://youtu.be/abc", "title": "T"}),
             "uploads/20261113_053132_Mean/requested-video.json": "{}",
             "uploads/20261113_053132_Mean/requested-short.json": "{}"}
    monkeypatch.setattr(youtube, "access_token", lambda: "tok")
    monkeypatch.setattr(storage, "get_text", lambda s, k, s3=None: store.get(k, ""))
    monkeypatch.setattr(storage, "put_text", lambda s, k, t, mime="", s3=None: store.__setitem__(k, t) or True)
    monkeypatch.setattr(storage, "remove", lambda s, k, s3=None: store.pop(k, None))
    asked = []

    def fake_fetch(run, names, dest, log=print):
        asked.extend(names)
        meta = tmp_path / "youtube.json"
        meta.write_text(_json.dumps({"title": "T", "short_title": "T #Shorts"}), encoding="utf-8")
        short = tmp_path / "short_en.mp4"
        short.write_bytes(b"x")
        return {"youtube.json": str(meta), "short_en.mp4": str(short)}
    monkeypatch.setattr(youtube, "fetch", fake_fetch)
    monkeypatch.setattr(youtube, "upload_video", lambda *a, **k: "s1")
    monkeypatch.setattr(youtube, "privacy_of", lambda *a: "public")
    labels = []
    monkeypatch.setattr(youtube, "set_label", lambda tok, vid, flag, log=print: labels.append((vid, flag)) or "off")
    pairs = []
    monkeypatch.setattr(youtube, "link_pair", lambda tok, v, sh, log=print: pairs.append((v["id"], sh["id"])) or ["- Links: ok"])
    report = youtube.run("upload both 20261113_053132_Mean", log=lambda *_: None)
    assert "long_video_en.mp4" not in asked                       # not even downloaded again
    assert "already on YouTube" in report and "https://youtube.com/shorts/s1" in report
    assert report.startswith("Uploaded") and pairs == [("abc", "s1")] and "Links: ok" in report
    assert labels == [("abc", False), ("s1", False)] and "AI label: video off, Short off" in report
    assert _json.loads(store["uploads/20261113_053132_Mean/short.json"])["url"] == "https://youtube.com/shorts/s1"
    assert not any("requested-" in k for k in store)              # the relay may start a new job again
    # both already there: nothing new, and the run still counts as fine
    report = youtube.run("upload both 20261113_053132_Mean", log=lambda *_: None)
    assert report.startswith("Nothing new uploaded") and report.count("already on YouTube") == 2
    # the emailed result shows words, not pasted links
    sent = {}
    monkeypatch.setattr("blogwriter.mailer.send_email",
                        lambda s, subj, body, att, log=print, html="": sent.update(subj=subj, html=html) or True)
    youtube.email_report("Uploaded to YouTube:\n\n- Short: [T #Shorts](https://youtube.com/shorts/s1) is uploaded, now "
                         "**public**.", "20261113_053132_Mean")
    assert sent["subj"].startswith("[Uploaded]") and '>T #Shorts</a>' in sent["html"] and "<b>public</b>" in sent["html"]


def test_the_upload_job_accepts_only_its_own_requests_and_reports_every_problem(monkeypatch):
    from blogwriter import youtube
    assert youtube.REQUEST.match("upload video 20261113_053132_Statistics_Types_of_data")
    for bad in ("upload video ../../etc", "upload everything 20261113_053132_x", "please upload video x",
                "upload video 20261113_053132_x; rm -rf /"):
        assert youtube.run(bad).startswith("Not an upload request")
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    report = youtube.run("upload video 20261113_053132_Mean")
    assert report.startswith("Nothing uploaded") and "GitHub Secrets" in report
    # the body YouTube gets: Education, not for kids, synthetic media disclosed, the Short's own title
    meta = {"title": "T", "short_title": "T #Shorts", "description": "D", "short_description": "SD", "tags": ["a"]}
    monkeypatch.delenv("YT_SYNTHETIC", raising=False)
    body = youtube.video_body(meta, short=True, privacy="public")
    assert body["snippet"]["title"] == "T #Shorts" and body["snippet"]["categoryId"] == "27"
    monkeypatch.delenv("YT_SYNTHETIC", raising=False)            # the owner's choice: no AI label by default
    assert body["status"] == {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True,
                              "containsSyntheticMedia": False}
    monkeypatch.setenv("YT_SYNTHETIC", "on")
    assert youtube.video_body(meta, False, "public")["status"]["containsSyntheticMedia"] is True
    assert "containsSyntheticMedia" not in youtube.video_body(meta, False, "public", omit=True)["status"]


def test_the_video_and_its_short_point_to_each_other_once(monkeypatch):
    import json as _json
    from blogwriter import youtube
    state = {"v1": {"title": "Long", "categoryId": "27", "description": "About it.", "tags": ["a"]},
             "s1": {"title": "Short #Shorts", "categoryId": "27", "description": "Quick.", "tags": ["a"]}}
    puts = []

    class R:
        def __init__(self, code, data=None):
            self.status_code, self._d, self.text = code, data or {}, ""

        def json(self):
            return self._d

    monkeypatch.setattr(youtube.requests, "get", lambda url, params=None, headers=None, timeout=0:
                        R(200, {"items": [{"snippet": state[params["id"]]}]}))

    def put(url, params=None, headers=None, data=None, timeout=0):
        body = _json.loads(data)
        puts.append(body)
        state[body["id"]] = body["snippet"]
        return R(200)
    monkeypatch.setattr(youtube.requests, "put", put)
    video = {"id": "v1", "url": "https://youtu.be/v1"}
    short = {"id": "s1", "url": "https://youtube.com/shorts/s1"}
    out = youtube.link_pair("tok", video, short)[0]
    assert out.count("(linked)") == 2
    assert state["v1"]["description"].startswith("Short version, 30 seconds: https://youtube.com/shorts/s1\n\nAbout it.")
    assert state["s1"]["description"].startswith("The full lesson: https://youtu.be/v1\n\nQuick.")
    assert state["v1"]["title"] == "Long" and state["v1"]["tags"] == ["a"] and len(puts) == 2
    # a second run changes nothing
    assert youtube.link_pair("tok", video, short)[0].count("(already linked)") == 2 and len(puts) == 2


def test_the_voice_s_top_band_hiss_is_cut_in_the_real_mix_without_moving_or_dulling_the_words(tmp_path):
    """The hiss that slipped through the quizzes sat at 11-12 kHz of the 24 kHz voice, above what hiss_ratio
    measures: the mix itself now removes it, keeps speech up to 10 kHz, and keeps every word where it was."""
    import subprocess
    import wave
    import numpy as np
    from blogwriter import sound
    from blogwriter.footage import ffmpeg_exe
    sr, n = 24000, 24000 * 2
    t = np.arange(n) / sr
    rng = np.random.default_rng(1)
    voice = 0.3 * np.sin(2 * np.pi * 500 * t) + 0.05 * np.sin(2 * np.pi * 9000 * t)
    hiss = np.fft.irfft(np.fft.rfft(rng.normal(0, 0.05, n)) * ((np.fft.rfftfreq(n, 1 / sr) > 11000)), n)
    voice[: sr // 2] = 0                                        # half a second of silence, then the "word"
    clip = tmp_path / "line.wav"
    with wave.open(str(clip), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes((np.clip(voice + hiss * (voice != 0), -1, 1) * 32767).astype("<i2").tobytes())
    silent = tmp_path / "s.wav"
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", "3", str(silent)], check=True)
    graph, _ = sound.mix_filter([1.0], [], [], None, final=False, music_gain=0.0)
    out = tmp_path / "mix.wav"
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(clip), "-i", str(silent), "-i", str(silent),
                    "-i", str(silent), "-filter_complex", graph, "-map", "[out]", "-t", "3", "-ac", "2", "-ar", "48000",
                    "-c:a", "pcm_s16le", str(out)], check=True)
    with wave.open(str(out)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2).mean(1) / 32768
    seg = x[int(1.6 * 48000):int(2.9 * 48000)]                   # averaged spectrum, numpy only (CI has no scipy)
    frames = [seg[i:i + 4096] * np.hanning(4096) for i in range(0, len(seg) - 4096, 2048)]
    p = np.mean([np.abs(np.fft.rfft(fr)) ** 2 for fr in frames], axis=0)
    f = np.fft.rfftfreq(4096, 1 / 48000)
    band = lambda lo, hi: 10 * np.log10(p[(f >= lo) & (f < hi)].mean())          # noqa: E731
    assert band(11000, 12000) - band(400, 600) < -75              # the hiss is gone (it was about -25 here)
    assert band(8800, 9200) - band(400, 600) > -30                # speech up to 10 kHz is kept
    onset = np.argmax(np.abs(x) > 0.5 * np.abs(x).max()) / 48000
    assert abs(onset - 1.5) < 0.01                                # 1.0 s placement + 0.5 s silence, not moved


def test_youtube_never_gets_text_it_refuses():
    from blogwriter import youtube
    meta = {"title": "P-values: Is p < 0.05 Magic? <script>", "description": "When p < 0.05 and n > 30 ... " + "₹" * 3000,
            "tags": ["p<0.05", "a, b"] + [f"tag{i}" for i in range(40)], "short_title": "x #Shorts"}
    sn = youtube.video_body(meta, short=False, privacy="public")["snippet"]
    assert "<" not in sn["title"] + sn["description"] and ">" not in sn["title"] + sn["description"]
    assert "p \u2039 0.05" in sn["title"] and len(sn["title"]) <= 100
    assert len(sn["description"].encode("utf-8")) <= 5000                        # bytes, not characters
    assert len(sn["tags"]) <= 15 and sum(len(t) + 1 for t in sn["tags"]) <= 500 and "a  b" in sn["tags"]


def test_the_ai_label_is_changed_without_touching_the_rest_of_the_status(monkeypatch):
    import json as _json
    from blogwriter import youtube
    state = {"privacyStatus": "public", "embeddable": True, "license": "youtube", "publicStatsViewable": True,
             "selfDeclaredMadeForKids": False, "madeForKids": False, "uploadStatus": "processed",
             "containsSyntheticMedia": True}
    sent = []

    class R:
        def __init__(self, code, data=None):
            self.status_code, self._d, self.text = code, data or {}, ""

        def json(self):
            return self._d
    monkeypatch.setattr(youtube.requests, "get", lambda *a, **k: R(200, {"items": [{"status": dict(state)}]}))

    def put(url, params=None, headers=None, data=None, timeout=0):
        body = _json.loads(data)["status"]
        sent.append(body)
        state.update(body)
        return R(200)
    monkeypatch.setattr(youtube.requests, "put", put)
    assert youtube.set_label("t", "v1", False) == "off"
    assert sent[0] == {"privacyStatus": "public", "embeddable": True, "license": "youtube",
                       "publicStatsViewable": True, "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": False}           # read-only fields are not sent back
    assert youtube.set_label("t", "v1", False) == "already off" and len(sent) == 1
    del state["containsSyntheticMedia"]                         # YouTube may leave the field out: set it anyway
    assert youtube.set_label("t", "v1", False) == "off" and len(sent) == 2


def test_the_story_editor_cuts_repeats_and_rewrites_before_anything_is_made():
    from blogwriter import video
    from blogwriter.config import Settings
    plan = {"scenes": [{"kind": "hook", "narration": "Why does a website say slow down?"},
                       {"kind": "diagram", "narration": "A token bucket refills tokens at a steady rate.", "act": "The bucket"},
                       {"kind": "diagram", "narration": "Remember, a token bucket refills tokens at a steady rate."},
                       {"kind": "list", "narration": "Let's dive in, this is really important."},
                       {"kind": "photo", "narration": "And that is rate limiting."}],
            "short": [{"scene": 2}]}
    replies = [{"issues": [{"shot": 3, "type": "repeat", "what": "shot 2 again"}, {"shot": 5, "type": "ending", "what": "trails off"}],
                "edits": [{"shot": 3, "cut": True}, {"shot": 1, "cut": True}, {"shot": 99, "cut": True},
                          {"shot": 5, "narration": "So that is why the website told you to slow down."}]},
               {"issues": [], "edits": []}]
    asked, logs = [], []
    maker = video.VideoMaker(Settings(), None, log=logs.append)
    maker.design_json = lambda prompt, **kw: (asked.append(prompt), replies.pop(0))[1]
    out = maker.story_pass(plan, "Rate limiting")
    lines = [sc["narration"] for sc in out["scenes"]]
    assert lines[0] == "Why does a website say slow down?"                        # the first shot is never cut
    assert "Remember, a token bucket refills tokens at a steady rate." not in lines   # the repeat is gone
    assert lines[-1] == "So that is why the website told you to slow down."          # the ending lands
    assert out["short"] is None and len(asked) == 2                                  # re-checked after the fix
    assert "2 & 3" in asked[0]                                                       # the detector pointed at the pair
    assert any("repeat" in m for m in logs)


def test_two_topic_hashtags_three_trending_and_a_whats_going_on_line():
    from blogwriter.video import pick_hashtags, trending_line
    plan = {"trend": {"hashtags": ["#Bayes", "#Statistics", "#Probability"], "viral": ["#WorldCup", "#Bayes", "#Budget", "#Monsoon"],
                      "whats_on": "The World Cup final is tonight."}, "tags": []}
    assert pick_hashtags(plan) == ["#Bayes", "#Statistics", "#WorldCup", "#Budget", "#Monsoon"]
    assert trending_line(plan) == "What's going on: The World Cup final is tonight."
    assert pick_hashtags({"trend": {"hashtags": ["#Bayes", "#Stats", "#More"]}, "tags": []}) == ["#Bayes", "#Stats", "#More"]
    assert trending_line({}) == ""


def test_vaaya_joins_the_text_chain_and_the_vision_fallbacks(monkeypatch):
    from blogwriter import footage
    from blogwriter import llm as L
    from blogwriter.config import Settings
    s = Settings(vaaya_keys=["v1"], providers=["vaaya"])
    assert [n for n, _ in L.LLMClient(s, log=lambda m: None)._endpoints()] == ["vaaya#1"]
    seen = []
    monkeypatch.setattr(footage, "post_json", lambda url, key, body, timeout=0: seen.append(url) or
                        {"choices": [{"message": {"content": '{"ok": true}'}}]})
    assert footage.gemini_json(s, "look", [b"x"]) == {"ok": True} and seen == [footage.VAAYA]


def test_every_cloudflare_account_is_its_own_endpoint_for_text_and_pictures(monkeypatch):
    from blogwriter import footage
    from blogwriter import llm as L
    from blogwriter.config import Settings
    s = Settings(cloudflare_accounts=["a1:t1", "a2:t2"], providers=["cloudflare"])
    assert [n for n, _ in L.LLMClient(s, log=lambda m: None)._endpoints()] == ["cloudflare#1", "cloudflare#2"]
    seen = []
    monkeypatch.setattr(footage, "post_json", lambda url, key, body, timeout=0: seen.append((url, key)) or
                        {"choices": [{"message": {"content": '{"ok": true}'}}]})
    assert footage.gemini_json(s, "look", [b"x"]) == {"ok": True}
    assert seen == [(L.CLOUDFLARE_URL.format("a1"), "t1")]


def test_zai_joins_the_text_chain_and_is_the_last_vision_fallback(monkeypatch):
    from blogwriter import footage
    from blogwriter import llm as L
    from blogwriter.config import Settings
    s = Settings(zai_keys=["z1"], providers=["zai"])
    assert [n for n, _ in L.LLMClient(s, log=lambda m: None)._endpoints()] == ["zai#1"]
    footage._down.clear()
    seen = []
    monkeypatch.setattr(footage, "post_json", lambda url, key, body, timeout=0: seen.append(url) or
                        {"choices": [{"message": {"content": '{"ok": true}'}}]})
    assert footage.gemini_json(s, "look", [b"x"]) == {"ok": True} and seen == [footage.ZAI]


def test_ovh_and_kilo_work_without_a_key_and_send_none(monkeypatch):
    import requests
    from blogwriter import llm as L
    from blogwriter.config import Settings
    assert Settings().ovh_models == []                      # off unless asked for: tests never reach the network
    s = Settings(ovh_models=["gpt-oss-20b"], kilo_models=["nvidia/x:free"], providers=["ovh", "kilo"])
    c = L.LLMClient(s, log=lambda m: None)
    assert [n for n, _ in c._endpoints()] == ["ovh:gpt-oss-20b", "kilo:x:free"]
    sent = []

    class Resp:
        status_code, text = 200, ""

        def json(self):
            return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}
    monkeypatch.setattr(requests, "post", lambda url, **kw: sent.append(kw["headers"]) or Resp())
    assert c.complete("hi") == "ok" and "Authorization" not in sent[0]


def test_inferaft_joins_the_text_chain_and_the_vision_fallbacks(monkeypatch):
    from blogwriter import footage
    from blogwriter import llm as L
    from blogwriter.config import Settings
    s = Settings(inferaft_keys=["i1"], providers=["inferaft"])
    assert [n for n, _ in L.LLMClient(s, log=lambda m: None)._endpoints()] == ["inferaft#1"]
    footage._down.clear()
    seen = []
    monkeypatch.setattr(footage, "post_json", lambda url, key, body, timeout=0: seen.append(url) or
                        {"choices": [{"message": {"content": '{"ok": true}'}}]})
    assert footage.gemini_json(s, "look", [b"x"]) == {"ok": True} and seen == [footage.INFERAFT]


def test_requests_take_turns_over_providers_and_picture_keys():
    from blogwriter import footage, llm
    names = ["groq#1", "groq#2", "cloudflare#1", "inferaft#1", "ovh:x"]
    client = llm.LLMClient(llm.Settings())
    first = []
    for turn in (1, 2, 3, 4):
        client._turn = turn
        order = [n for n, _ in client._rotated([(n, None) for n in names])]
        assert sorted(order) == sorted(names)
        first.append(order[0].split("#")[0])
    assert first == ["groq", "cloudflare", "groq", "inferaft"]
    plan = [("u", "m", k, "key") for k in range(3)]
    assert len({footage._spread(plan)[0][2] for _ in range(3)}) == 3


def test_the_welcome_names_the_topic_as_it_is_spoken():
    """The hook read "AI Research Paper: ... (Vaswani et al., 2017)" aloud (2026-12-28)."""
    from blogwriter.video import opening_rule
    said = opening_rule({"channel": "Adyora"}, "education", "AI Research Paper: Attention Is All You Need (Vaswani et al., 2017), the Transformer")
    assert "Today,\n     Attention Is All You Need, the Transformer." in said and "Vaswani" not in said and "Research Paper" not in said


def test_a_run_of_shots_about_a_neighbouring_subject_is_cut_but_a_lone_one_is_not():
    """A lesson on HTTP and QUIC spent 24 shots on MQTT and post-quantum keys (System Design, 2026-12-28)."""
    from blogwriter import cover
    scenes = [{"kind": "hook", "headline": "h"}] + [{"kind": "diagram", "headline": f"s{i}"} for i in range(1, 59)] + [{"kind": "outro", "headline": "end"}]
    one, two = (lambda *a, **k: {"strays": [0, 7, 8, 9, 20, 55, 56, 57]}), (lambda *a, **k: {"strays": [10, 11, 20, 59]})
    where = cover.strays([one, two], scenes, "HTTP and QUIC", lambda m: None)
    heads = [s["headline"] for s in scenes]
    assert all(f"s{i}" not in heads for i in (7, 8, 9, 10, 11)) and all(f"s{i}" in heads for i in (20, 55, 56, 57)) and "h" in heads      # one run of five, no lone shot, not the last three
    assert len(scenes) == 55 and where[12] == 7 and where[59] == 54
    assert cover.strays([lambda *a, **k: 1 / 0], scenes, "x", lambda m: None) == {i: i for i in range(55)}



def test_the_spoken_topic_is_not_the_syllabus_line():
    from blogwriter.video import spoken_topic as t
    assert t("System Design: HTTP, HTTPS, TCP, UDP and QUIC") == "HTTP, HTTPS, TCP, UDP and QUIC, in System Design"
    assert t("Mean, Median and Mode") == "Mean, Median and Mode"


def test_the_definition_does_not_repeat_the_field():
    """"Expected value and variance, in Statistics is a mathematical way..." (Statistics, 2026-12-28)."""
    from blogwriter.video import opening_rule
    said = opening_rule({"channel": "Adyora"}, "education", "Statistics: Expected value and variance")
    assert "Today,\n     Expected value and variance, in Statistics." in said and '"Expected value and variance is ..."' in said


def test_a_power_or_index_left_in_narration_is_said_in_words():
    """"x^{T}" was in a spoken line (Machine Learning, 2026-12-28)."""
    from blogwriter.video import speakable
    assert speakable("yields components of x (not simply x^{T}) and A^{-1} and n^2 and x_i") == "yields components of x (not simply x transpose) and A inverse and n squared and x sub i"
    assert speakable("grows as 2^n") == "grows as 2 to the power n"


def test_a_catchy_title_is_kept_for_a_long_syllabus_line():
    """Four lessons were published under the raw syllabus line (2026-12-28): a catchy title that carries a third of the line's words is the topic."""
    from blogwriter.video import topic_title as t
    chem = "Chemistry: matter, Dalton's atomic theory and the laws of chemical combination"
    assert t("Dalton's Atomic Theory: The Universe's Secret Accounting System", chem) == "Dalton's Atomic Theory: The Universe's Secret Accounting System (Chemistry)"
    assert t("Why Everyone Loves Cats", chem).startswith("Chemistry: Matter")                     # nothing of the topic: the topic itself
    paper = "AI Research Paper: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (Lewis et al., 2020), RAG"
    assert t("Retrieval-Augmented Generation (RAG) Explained: Why Neural Networks Need an Open Book", paper).startswith("Retrieval-Augmented Generation (RAG) Explained")


def test_tex_commands_in_narration_become_words_not_nothing():
    """`\\cos(\\theta)\\,x` was spoken as "(theta) x" (Machine Learning, 2026-12-28)."""
    from blogwriter.video import speakable
    assert speakable(r"We get \cos(\theta)\,x and \sqrt{2} and a \cdot b") == "We get cos (theta) x and square root of 2 and a times b"


def test_a_website_said_as_a_spoken_domain_is_a_credit_too():
    """"As physicsfundamentals dot org says, a car..." (Physics units, 2026-12-29)."""
    from blogwriter.writer import strip_site_credits
    assert strip_site_credits("As physicsfundamentals dot org says, a car going 90 kilometres per hour is moving 25 metres per second.") == "A car going 90 kilometres per hour is moving 25 metres per second."


def test_a_graphic_with_a_slip_of_form_is_mended_not_thrown_away():
    from blogwriter import graphics
    from blogwriter.video import _verified
    scene = {"kind": "diagram", "headline": "Attention heads", "narration": "Each head looks at a row; we mask, then drop, and the visible memory hides the hidden state below."}
    ck = lambda raw: graphics.check(raw, scene, _verified)                                                    # noqa: E731
    assert ck({"type": "pyramid", "levels": ["row1", "row2", "row3"]})["levels"] == ["row A", "row B", "row C"]
    heads = ck({"type": "stack", "nodes": [{"icon": "eye", "label": f"head{k}"} for k in (1, 2, 3)]})
    assert heads["type"] == "stack" and [n["label"] for n in heads["nodes"]] == ["head A", "head B", "head C"]
    flow = ck({"type": "funnel", "items": [{"text": "mask", "value": 1}, {"text": "drop", "value": 2}]})        # a funnel needs three
    assert flow["type"] == "flow" and [n["label"] for n in flow["nodes"]] == ["mask", "drop"]
    berg = ck({"type": "iceberg", "top": [{"icon": "wave", "label": "visible memory"}], "below": [{"label": "hidden state"}, {"label": "row"}]})
    assert berg["type"] == "iceberg" and berg["below"] == ["hidden state", "row"]
    assert ck({"type": "rings", "items": [{"icon": "focus", "value": 512}]}) is None                            # names nothing: still refused
    lone = ck({"type": "pyramid", "levels": ["1999", "2044", "2050"]})
    assert lone is None                                                                                         # invented years stay out
