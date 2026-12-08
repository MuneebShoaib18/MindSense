import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError, type CheckinState, type Consent, type Instrument, type Section } from "../api";
import CrisisPanel from "../components/CrisisPanel";
import Eyebrow from "../components/Eyebrow";
import VoiceRecorder from "../components/VoiceRecorder";
import { SAFETY_TEXT } from "../safetyText";

type Step = { kind: "wellbeing"; index: number } | { kind: "q"; inst: Instrument } | { kind: "safety" } | { kind: "review" };
const Q_NAMES: Record<string, string> = { PHQ8: "PHQ-8", GAD7: "GAD-7", PCPTSD5: "PC-PTSD-5" };
const MAX_WORDS = 400;
const words = (t: string) => (t.trim() ? t.trim().split(/\s+/).length : 0);

// Virtual check-in (UC-04; screen 5; frontend_result_states §1). Every answer is saved on the server
// as soon as it is given. Crisis answers open the crisis panel at once (D-43).
export default function CheckIn() {
  const navigate = useNavigate();
  const [consent, setConsent] = useState<Consent | null>(null);
  const [cs, setCs] = useState<CheckinState | null>(null);
  const [step, setStep] = useState(0);
  const [crisis, setCrisis] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Consent>("GET", "/privacy/consent").then(setConsent).catch((e) => setError(e.message));
  }, []);

  const sections = useMemo(() => Object.fromEntries((cs?.sections ?? []).map((s) => [s.instrument, s])) as Record<Instrument, Section>, [cs]);
  const steps: Step[] = useMemo(
    () =>
      cs
        ? [
            ...sections.WELLBEING.items.map((_, index) => ({ kind: "wellbeing" as const, index })),
            ...(["PHQ8", "GAD7", "PCPTSD5"] as const).map((inst) => ({ kind: "q" as const, inst })),
            { kind: "safety" as const },
            { kind: "review" as const },
          ]
        : [],
    [cs, sections],
  );

  const begin = async (mode: "VOICE" | "TEXT") => {
    setBusy(true);
    setError(null);
    try {
      const s = await api<CheckinState>("POST", "/checkins", { inputMode: mode });
      setCs({ ...s, skipped: [], answers: {}, texts: {}, audio: {} });
      setStep(0);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  // Save helpers keep local state in step with the server.
  const saveAnswers = async (values: Record<string, number>) => {
    if (!cs) return;
    setError(null);
    try {
      const r = await api<{ crisis: boolean }>("PUT", `/checkins/${cs.sessionId}/answers`, {
        answers: Object.entries(values).map(([itemCode, value]) => ({ itemCode, value })),
      });
      setCs((p) => {
        if (!p) return p;
        const answers = { ...p.answers, ...values };
        if (values.PCPTSD5_EXPOSURE === 0) for (let i = 1; i <= 5; i++) delete answers[`PCPTSD5_${i}`];
        const inst = Object.keys(values)[0]?.split("_")[0];
        return { ...p, answers, skipped: p.skipped.filter((x) => !inst || !x.startsWith(inst)) };
      });
      if (r.crisis) setCrisis(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Your answer wasn't saved. Please try again.");
    }
  };

  const setSkip = async (inst: Instrument, skipped: boolean) => {
    if (!cs) return;
    const r = await api<{ skipped: Instrument[] }>("PUT", `/checkins/${cs.sessionId}/sections/${inst}/skip`, { skipped });
    setCs((p) => {
      if (!p) return p;
      const answers = { ...p.answers };
      if (skipped) for (const it of sections[inst].items) delete answers[it.itemCode];
      return { ...p, skipped: r.skipped, answers };
    });
  };

  const cancel = async () => {
    if (!cs || !window.confirm("Stop this check-in? Your answers and any recordings will be deleted.")) return;
    await api("POST", `/checkins/${cs.sessionId}/cancel`).catch(() => {});
    navigate("/dashboard");
  };

  const submit = async () => {
    if (!cs) return;
    if (cs.answers.SAFETY_1 === undefined && !window.confirm("You haven't answered the safety question. You can go back or continue.\n\nSubmit anyway?"))
      return;
    setBusy(true);
    try {
      await api("PATCH", `/checkins/${cs.sessionId}/submit`);
      navigate(`/checkins/${cs.sessionId}/status`, { replace: true });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong.");
      setBusy(false);
    }
  };

  // ---- before a session exists ----
  if (!cs) {
    return (
      <main className="main narrow-main">
        <Eyebrow>New check-in</Eyebrow>
        <h1>
          How would you like to <em>answer</em>?
        </h1>
        <div className="sub">It takes about 10 minutes. You can stop at any time.</div>
        {error && <div className="alert e">{error}</div>}
        {consent && !consent.isGranted ? (
          <div className="card">
            <div className="label">Consent needed</div>
            <p style={{ marginBottom: 12 }}>Before your first check-in, please read the screening notice and give your consent.</p>
            <div className="notice" style={{ marginBottom: 16, fontSize: 13 }}>
              {consent.escalationPolicy}
            </div>
            <Link className="btn p" to="/privacy">
              Review and accept
            </Link>
          </div>
        ) : (
          <div className="grid cols">
            {(
              [
                ["VOICE", "Speak your answers", "Record short spoken answers. You can type instead at any point."],
                ["TEXT", "Type your answers", "Choose an option for each prompt and add a few words if you like."],
              ] as const
            ).map(([mode, title, desc]) => (
              <button key={mode} className="card choice" disabled={busy || !consent} onClick={() => begin(mode)}>
                <span className="label">{mode === "VOICE" ? "Voice" : "Text"}</span>
                <h2>{title}</h2>
                <p className="muted">{desc}</p>
              </button>
            ))}
          </div>
        )}
        <p className="muted" style={{ marginTop: 20 }}>
          {SAFETY_TEXT.disclaimer}
        </p>
      </main>
    );
  }

  const cur = steps[step];
  const progress = Math.round((step / (steps.length - 1)) * 100);
  const next = () => setStep((s) => Math.min(s + 1, steps.length - 1));
  const back = () => setStep((s) => Math.max(s - 1, 0));

  return (
    <main className="main narrow-main">
      {crisis && <CrisisPanel onClose={() => setCrisis(false)} />}
      <div className="row" style={{ marginBottom: 10 }}>
        <span className="muted">
          Step {step + 1} of {steps.length}
        </span>
        <button className="btn sm" onClick={cancel}>
          Stop check-in
        </button>
      </div>
      <div className="progress" aria-label={`${progress}% complete`}>
        <i style={{ width: `${progress}%` }} />
      </div>
      {error && <div className="alert e">{error}</div>}

      {cur.kind === "wellbeing" && (
        <WellbeingStep key={cur.index} cs={cs} section={sections.WELLBEING} index={cur.index} save={saveAnswers} setCs={setCs} onCrisis={() => setCrisis(true)} onBack={back} onNext={next} />
      )}
      {cur.kind === "q" && (
        <QuestionnaireStep key={cur.inst} cs={cs} section={sections[cur.inst]} save={saveAnswers} setSkip={setSkip} onBack={back} onNext={next} />
      )}
      {cur.kind === "safety" && <SafetyStep cs={cs} section={sections.SAFETY} save={saveAnswers} setSkip={setSkip} onBack={back} onNext={next} />}
      {cur.kind === "review" && <ReviewStep cs={cs} sections={sections} busy={busy} onBack={back} onSubmit={submit} goTo={(i) => setStep(i)} steps={steps} />}
    </main>
  );
}

// ---------- steps ----------

function Options(props: { section: Section; value: number | undefined; onPick: (v: number) => void; name: string; big?: boolean }) {
  return (
    <div className={props.big ? "options big" : "options"} role="radiogroup" aria-label={props.name}>
      {props.section.options.map((o) => (
        <button key={o.value} type="button" role="radio" aria-checked={props.value === o.value} className={props.value === o.value ? "opt on" : "opt"} onClick={() => props.onPick(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

function WellbeingStep(props: {
  cs: CheckinState;
  section: Section;
  index: number;
  save: (v: Record<string, number>) => Promise<void>;
  setCs: React.Dispatch<React.SetStateAction<CheckinState | null>>;
  onCrisis: () => void;
  onBack: () => void;
  onNext: () => void;
}) {
  const { cs, section, index } = props;
  const item = section.items[index];
  const [typing, setTyping] = useState(cs.inputMode === "TEXT" || !!cs.texts[item.itemCode]);
  const [text, setText] = useState(cs.texts[item.itemCode] ?? "");
  const [textMsg, setTextMsg] = useState<string | null>(null);
  const savedText = useRef(cs.texts[item.itemCode] ?? "");

  const saveText = async () => {
    if (text === savedText.current) return true;
    if (words(text) > MAX_WORDS) {
      setTextMsg(`Please keep it to ${MAX_WORDS} words or fewer.`);
      return false;
    }
    try {
      const r = await api<{ crisis: boolean }>("PUT", `/checkins/${cs.sessionId}/texts/${item.itemCode}`, { text });
      savedText.current = text;
      props.setCs((p) => (p ? { ...p, texts: { ...p.texts, [item.itemCode]: text } } : p));
      setTextMsg("Saved");
      if (r.crisis) props.onCrisis();
      return true;
    } catch (e) {
      setTextMsg(e instanceof ApiError ? e.message : "Not saved. Please try again.");
      return false;
    }
  };

  const goNext = async () => {
    if (await saveText()) props.onNext();
  };

  return (
    <section className="card step">
      <Eyebrow>{`Wellbeing · ${index + 1} of ${section.items.length}`}</Eyebrow>
      <h2 className="prompt">{item.prompt}</h2>
      <div className="muted" style={{ marginBottom: 10 }}>
        How often has this been true for you recently?
      </div>
      <Options section={section} name="How often" value={cs.answers[item.itemCode]} onPick={(v) => props.save({ [item.itemCode]: v })} />

      <div style={{ marginTop: 22 }}>
        <div className="label">Tell us more (optional)</div>
        {cs.inputMode === "VOICE" && !typing ? (
          <VoiceRecorder
            sessionId={cs.sessionId}
            itemCode={item.itemCode}
            savedDuration={cs.audio[item.itemCode]}
            onSaved={(d) => props.setCs((p) => (p ? { ...p, audio: { ...p.audio, [item.itemCode]: d ?? 0 } } : p))}
            onTypeInstead={() => setTyping(true)}
          />
        ) : (
          <>
            <textarea
              rows={4}
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                setTextMsg(null);
              }}
              onBlur={saveText}
              placeholder="A few words about how this has been for you..."
              aria-label="Optional typed answer"
            />
            <div className="row muted" style={{ marginTop: 6 }}>
              <span className={words(text) > MAX_WORDS ? "err" : ""}>
                {words(text)} / {MAX_WORDS} words
              </span>
              <span>{textMsg}</span>
            </div>
            {cs.inputMode === "VOICE" && (
              <button className="btn sm" style={{ marginTop: 8 }} onClick={() => setTyping(false)}>
                Record instead
              </button>
            )}
          </>
        )}
      </div>

      <div className="row" style={{ marginTop: 26 }}>
        <button className="btn" onClick={props.onBack} disabled={index === 0}>
          Back
        </button>
        <button className="btn p" onClick={goNext} disabled={cs.answers[item.itemCode] === undefined}>
          Next
        </button>
      </div>
    </section>
  );
}

function QuestionnaireStep(props: {
  cs: CheckinState;
  section: Section;
  save: (v: Record<string, number>) => Promise<void>;
  setSkip: (i: Instrument, s: boolean) => Promise<void>;
  onBack: () => void;
  onNext: () => void;
}) {
  const { cs, section } = props;
  const inst = section.instrument;
  const [warn, setWarn] = useState(false);
  const skipped = cs.skipped.includes(inst);
  const isPtsd = inst === "PCPTSD5";
  const exposure = cs.answers.PCPTSD5_EXPOSURE;
  const items = isPtsd ? section.items.filter((it) => it.itemCode === "PCPTSD5_EXPOSURE" || exposure === 1) : section.items;
  const answered = items.filter((it) => cs.answers[it.itemCode] !== undefined).length;
  const done = isPtsd ? exposure === 0 || (exposure === 1 && answered === 6) : answered === items.length;

  const goNext = () => {
    if (!skipped && answered > 0 && !done && !warn) {
      setWarn(true);
      return;
    }
    props.onNext();
  };

  const skip = async () => {
    await props.setSkip(inst, true);
    props.onNext();
  };

  return (
    <section className="card step">
      <Eyebrow>{`Questionnaire · ${Q_NAMES[inst]}`}</Eyebrow>
      {skipped ? (
        <>
          <h2>You skipped this questionnaire.</h2>
          <p className="muted" style={{ marginBottom: 16 }}>
            It won't be scored. You can still answer it if you change your mind.
          </p>
          <button className="btn" onClick={() => props.setSkip(inst, false)}>
            Answer it after all
          </button>
        </>
      ) : (
        <>
          {!isPtsd && <h2 className="prompt">{section.stem}</h2>}
          {isPtsd && (
            <p className="muted" style={{ marginBottom: 14, lineHeight: 1.6 }}>
              Sometimes things happen to people that are unusually or especially frightening, horrible, or traumatic.
            </p>
          )}
          <div className="qlist">
            {items.map((it, i) => (
              <div key={it.itemCode} className="qitem">
                {isPtsd && i === 1 && <p className="stem">{section.stem}</p>}
                <div className="qtext">
                  {!isPtsd && <span className="qnum">{i + 1}.</span>}
                  {it.prompt}
                </div>
                <Options section={section} name={it.prompt} value={cs.answers[it.itemCode]} onPick={(v) => props.save({ [it.itemCode]: v })} />
              </div>
            ))}
          </div>
          {warn && !done && (
            <div className="notice warn" style={{ marginTop: 16 }}>
              This questionnaire is not finished, so it won't be scored. Finish it or skip it. Press Next again to continue anyway.
            </div>
          )}
          {section.attribution && <p className="muted attrib">{section.attribution}</p>}
        </>
      )}
      <div className="row" style={{ marginTop: 26 }}>
        <button className="btn" onClick={props.onBack}>
          Back
        </button>
        <div className="row" style={{ gap: 10 }}>
          {!skipped && (
            <button className="btn" onClick={skip}>
              Skip this questionnaire
            </button>
          )}
          <button className="btn p" onClick={goNext}>
            Next
          </button>
        </div>
      </div>
    </section>
  );
}

function SafetyStep(props: {
  cs: CheckinState;
  section: Section;
  save: (v: Record<string, number>) => Promise<void>;
  setSkip: (i: Instrument, s: boolean) => Promise<void>;
  onBack: () => void;
  onNext: () => void;
}) {
  const value = props.cs.answers.SAFETY_1;
  const [declined, setDeclined] = useState(props.cs.skipped.includes("SAFETY"));

  return (
    <section className="card step">
      <Eyebrow>Support question</Eyebrow>
      <p className="muted" style={{ marginBottom: 14 }}>
        This question helps us show you the right support. You can choose not to answer.
      </p>
      <h2 className="prompt">{props.section.items[0].prompt}</h2>
      <Options big section={props.section} name="Safety question" value={value} onPick={(v) => { setDeclined(false); props.save({ SAFETY_1: v }); }} />
      {declined && value === undefined ? (
        <div className="notice" style={{ marginTop: 16 }}>
          That's okay. Support is always available: {SAFETY_TEXT.helplines.map((h) => `${h.name} ${h.number}`).join(" · ")}.
        </div>
      ) : (
        value === undefined && (
          <button
            className="link"
            onClick={async () => {
              await props.setSkip("SAFETY", true);
              setDeclined(true);
            }}
          >
            Continue without answering
          </button>
        )
      )}
      <div className="row" style={{ marginTop: 26 }}>
        <button className="btn" onClick={props.onBack}>
          Back
        </button>
        <button className="btn p" onClick={props.onNext}>
          Next
        </button>
      </div>
    </section>
  );
}

function ReviewStep(props: {
  cs: CheckinState;
  sections: Record<Instrument, Section>;
  steps: Step[];
  busy: boolean;
  onBack: () => void;
  onSubmit: () => void;
  goTo: (i: number) => void;
}) {
  const { cs, sections } = props;
  const status = (inst: Instrument) => {
    if (cs.skipped.includes(inst)) return ["Skipped", "b-grey"];
    const items = sections[inst].items.map((i) => i.itemCode);
    const given = items.filter((c) => cs.answers[c] !== undefined);
    const complete = inst === "PCPTSD5" ? cs.answers.PCPTSD5_EXPOSURE === 0 || given.length === 6 : given.length === items.length;
    if (complete) return ["Completed", "b-low"];
    return given.length ? ["Not finished", "b-mod"] : ["Not started", "b-grey"];
  };
  const wbDone = sections.WELLBEING.items.every((i) => cs.answers[i.itemCode] !== undefined);
  const stepOf = (inst: Instrument) => props.steps.findIndex((s) => s.kind === "q" && s.inst === inst);

  return (
    <section className="card step">
      <Eyebrow>Review</Eyebrow>
      <h2>Ready to submit?</h2>
      <p className="muted" style={{ marginBottom: 16 }}>
        Questionnaires that are not finished won't be scored.
      </p>
      <table>
        <tbody>
          <tr>
            <td>Wellbeing prompts</td>
            <td style={{ textAlign: "right" }}>
              <span className={`badge ${wbDone ? "b-low" : "b-mod"}`}>{wbDone ? "Completed" : "Answers needed"}</span>
            </td>
          </tr>
          {(["PHQ8", "GAD7", "PCPTSD5"] as const).map((inst) => {
            const [label, cls] = status(inst);
            return (
              <tr key={inst}>
                <td>
                  <button className="link" onClick={() => props.goTo(stepOf(inst))}>
                    {Q_NAMES[inst]}
                  </button>
                </td>
                <td style={{ textAlign: "right" }}>
                  <span className={`badge ${cls}`}>{label}</span>
                </td>
              </tr>
            );
          })}
          <tr>
            <td>Support question</td>
            <td style={{ textAlign: "right" }}>
              <span className="badge b-grey">{cs.answers.SAFETY_1 !== undefined ? "Answered" : "Not answered"}</span>
            </td>
          </tr>
        </tbody>
      </table>
      <div className="row" style={{ marginTop: 26 }}>
        <button className="btn" onClick={props.onBack}>
          Back
        </button>
        <button className="btn p" onClick={props.onSubmit} disabled={props.busy || !wbDone}>
          {props.busy ? "Submitting..." : "Submit check-in"}
        </button>
      </div>
    </section>
  );
}
