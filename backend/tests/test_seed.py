"""The item bank: right counts, right answer types, and wording identical to the verified source."""

from sqlalchemy import text

from app.seed import instruments


def rows(conn, sql):
    return conn.execute(text(sql)).mappings().all()


def test_item_counts(conn):
    counts = dict(conn.execute(text("SELECT instrument, count(*) FROM questions GROUP BY instrument")).all())
    assert counts == {"WELLBEING": 7, "PHQ8": 8, "GAD7": 7, "PCPTSD5": 6, "SAFETY": 1}


def test_answer_types(conn):
    types = dict(
        conn.execute(
            text("SELECT instrument, string_agg(DISTINCT answer_type, ',') FROM questions GROUP BY instrument")
        ).all()
    )
    assert types == {
        "WELLBEING": "FREQUENCY_5",
        "PHQ8": "FREQUENCY_4",
        "GAD7": "FREQUENCY_4",
        "PCPTSD5": "YES_NO",
        "SAFETY": "YES_NO_DECLINE",
    }


def test_only_wellbeing_prompts_take_text_or_voice(conn):
    """Validated instruments are answered by selecting an option only (D-34)."""
    r = rows(conn, "SELECT instrument FROM questions WHERE allows_text OR allows_voice")
    assert {x["instrument"] for x in r} == {"WELLBEING"} and len(r) == 7


def test_wording_matches_source_module(conn):
    """Guards against someone editing wording in the database by hand, or the module drifting."""
    db = {r["item_code"]: r["prompt_text"] for r in rows(conn, "SELECT item_code, prompt_text FROM questions")}
    expected = {r["item_code"]: r["prompt_text"] for r in instruments.all_question_rows()}
    assert db == expected


def test_safety_question_wording_d40(conn):
    q = conn.execute(text("SELECT prompt_text FROM questions WHERE item_code = 'SAFETY_1'")).scalar_one()
    assert q == (
        "Over the past few weeks, have you had thoughts that you would be better off dead, "
        "or thoughts of hurting yourself in some way?"
    )


def test_pcptsd5_exposure_comes_first(conn):
    codes = [
        r["item_code"]
        for r in rows(conn, "SELECT item_code FROM questions WHERE instrument = 'PCPTSD5' ORDER BY display_order")
    ]
    assert codes[0] == "PCPTSD5_EXPOSURE" and len(codes) == 6


def test_display_order_unique(conn):
    n, distinct = conn.execute(text("SELECT count(*), count(DISTINCT display_order) FROM questions")).one()
    assert n == distinct == 29


def test_no_banned_terms_in_item_bank():
    """AGENTS.md: never use the old role names in participant-facing text."""
    for r in instruments.all_question_rows():
        assert "student" not in r["prompt_text"].lower()
        assert "professional" not in r["prompt_text"].lower()
