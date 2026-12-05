"""Item bank content: the single source of truth for every question shown to participants.

RULES (AGENTS.md rule 9, D-31, D-34, D-40, D-41):
- PHQ-8, GAD-7 and PC-PTSD-5 items use the exact published wording. Do not edit, shorten or
  "simplify" them; a changed item is no longer the validated instrument. Published punctuation
  (including the em dashes in PHQ-8 items 6 and 8) is part of the wording and is kept.
- The 7 wellbeing prompts are MindSense's own conversation starters. They are NOT a validated
  instrument and are never scored (D-31).
- The safety question is a voluntary single question, not a validated suicide-risk assessment (D-40).
Sources and the date wording was checked are listed in docs/design/instrument_sources.md.
Re-verify against the official PDFs before release.
"""

# Response option labels (stored as answer_value 0..n)
FREQUENCY_5_LABELS = ["Never", "Rarely", "Sometimes", "Often", "Almost Always"]
FREQUENCY_4_LABELS = ["Not at all", "Several days", "More than half the days", "Nearly every day"]
YES_NO_LABELS = ["No", "Yes"]
YES_NO_DECLINE_LABELS = ["No", "Yes", "Prefer not to answer"]

# Instrument-level text shown above the items
STEMS = {
    "PHQ8": "Over the last 2 weeks, how often have you been bothered by any of the following problems?",
    "GAD7": "Over the last 2 weeks, how often have you been bothered by the following problems?",
    "PCPTSD5": "In the past month, have you...",
}

# PC-PTSD-5 flow text (VA 2022 form): shown after the exposure question
PCPTSD5_IF_NO = "If no, screen total = 0. Please stop here."  # internal rule; the UI simply skips the 5 items
PCPTSD5_IF_YES = "If yes, please answer the questions below."

ATTRIBUTION = {
    "PHQ8": "PHQ-8: Kroenke K, Strine TW, Spitzer RL, Williams JBW, Berry JT, Mokdad AH. "
    "The PHQ-8 as a measure of current depression in the general population. "
    "J Affect Disord. 2009;114:163-173. Developed by Drs. Robert L. Spitzer, Janet B.W. Williams, "
    "Kurt Kroenke and colleagues, with an educational grant from Pfizer Inc.",
    "GAD7": "GAD-7: Spitzer RL, Kroenke K, Williams JBW, Lowe B. A brief measure for assessing generalized "
    "anxiety disorder: the GAD-7. Arch Intern Med. 2006;166:1092-1097.",
    "PCPTSD5": "PC-PTSD-5: Prins A, Bovin MJ, Kimerling R, Kaloupek DG, Marx BP, Pless Kaiser A, Schnurr PP. "
    "Primary Care PTSD Screen for DSM-5 (PC-PTSD-5) [Measurement instrument]. 2015. "
    "Available from the VA National Center for PTSD (https://www.ptsd.va.gov). Public domain.",
}

# Limitation note stored next to every PC-PTSD-5 result (D-41)
PCPTSD5_LIMITATION = (
    "PC-PTSD-5 is a brief screen, not a diagnosis. The cut-off used here is a research setting; "
    "the best cut-off can differ by population and has not been validated for this group."
)

# (item_code, domain, prompt_text)
WELLBEING = [
    ("WB1", "mood", "How have you been feeling emotionally over the past few days?"),
    ("WB2", "low_mood", "How often have you felt sad, low, or hopeless recently?"),
    ("WB3", "anxiety", "How often have you felt nervous, anxious, or overwhelmed?"),
    ("WB4", "sleep", "Have you experienced difficulty falling asleep or staying asleep?"),
    ("WB5", "interest", "Have you lost interest in activities you normally enjoy?"),
    ("WB6", "intrusive_memories", "Have you experienced unwanted or distressing memories of difficult experiences?"),
    ("WB7", "functioning", "How much have your emotions affected your daily activities?"),
]

PHQ8 = [
    ("PHQ8_1", "interest", "Little interest or pleasure in doing things"),
    ("PHQ8_2", "mood", "Feeling down, depressed, or hopeless"),
    ("PHQ8_3", "sleep", "Trouble falling or staying asleep, or sleeping too much"),
    ("PHQ8_4", "energy", "Feeling tired or having little energy"),
    ("PHQ8_5", "appetite", "Poor appetite or overeating"),
    (
        "PHQ8_6",
        "self_worth",
        "Feeling bad about yourself — or that you are a failure or have let yourself or your family down",
    ),
    (
        "PHQ8_7",
        "concentration",
        "Trouble concentrating on things, such as reading the newspaper or watching television",
    ),
    (
        "PHQ8_8",
        "psychomotor",
        "Moving or speaking so slowly that other people could have noticed? Or the opposite — "
        "being so fidgety or restless that you have been moving around a lot more than usual",
    ),
]

GAD7 = [
    ("GAD7_1", "nervousness", "Feeling nervous, anxious, or on edge"),
    ("GAD7_2", "uncontrollable_worry", "Not being able to stop or control worrying"),
    ("GAD7_3", "excessive_worry", "Worrying too much about different things"),
    ("GAD7_4", "relaxing", "Trouble relaxing"),
    ("GAD7_5", "restlessness", "Being so restless that it is hard to sit still"),
    ("GAD7_6", "irritability", "Becoming easily annoyed or irritable"),
    ("GAD7_7", "fear", "Feeling afraid, as if something awful might happen"),
]

PCPTSD5_EXPOSURE = (
    "PCPTSD5_EXPOSURE",
    "exposure",
    "Sometimes things happen to people that are unusually or especially frightening, horrible, or traumatic. "
    "For example: a serious accident or fire; a physical or sexual assault or abuse; an earthquake or flood; "
    "a war; seeing someone be killed or seriously injured; having a loved one die through homicide or suicide. "
    "Have you ever experienced this kind of event?",
)

PCPTSD5 = [
    (
        "PCPTSD5_1",
        "reexperiencing",
        "Had nightmares about the event(s) or thought about the event(s) when you did not want to?",
    ),
    (
        "PCPTSD5_2",
        "avoidance",
        "Tried hard not to think about the event(s) or went out of your way to avoid situations "
        "that reminded you of the event(s)?",
    ),
    ("PCPTSD5_3", "hyperarousal", "Been constantly on guard, watchful, or easily startled?"),
    ("PCPTSD5_4", "numbing", "Felt numb or detached from people, activities, or your surroundings?"),
    (
        "PCPTSD5_5",
        "guilt",
        "Felt guilty or unable to stop blaming yourself or others for the event(s) or any problems "
        "the event(s) may have caused?",
    ),
]

SAFETY = (
    "SAFETY_1",
    "safety",
    "Over the past few weeks, have you had thoughts that you would be better off dead, "
    "or thoughts of hurting yourself in some way?",
)


def all_question_rows() -> list[dict]:
    """Every row for the `questions` table, in display order across the whole check-in."""
    rows: list[dict] = []
    order = 0

    def add(instrument, answer_type, item, allows_text=False, allows_voice=False):
        nonlocal order
        order += 1
        code, domain, prompt = item
        rows.append(
            dict(
                instrument=instrument,
                item_code=code,
                answer_type=answer_type,
                allows_text=allows_text,
                allows_voice=allows_voice,
                domain=domain,
                prompt_text=prompt,
                display_order=order,
            )
        )

    for item in WELLBEING:  # wellbeing prompts carry the optional typed/voice answers used by the ML pipeline
        add("WELLBEING", "FREQUENCY_5", item, allows_text=True, allows_voice=True)
    for item in PHQ8:
        add("PHQ8", "FREQUENCY_4", item)
    for item in GAD7:
        add("GAD7", "FREQUENCY_4", item)
    add("PCPTSD5", "YES_NO", PCPTSD5_EXPOSURE)
    for item in PCPTSD5:
        add("PCPTSD5", "YES_NO", item)
    add("SAFETY", "YES_NO_DECLINE", SAFETY)
    return rows
