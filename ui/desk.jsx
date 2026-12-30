import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";

const paths = {
  inbox: "M3 5h18v14H3z M3 13h5l2 3h4l2-3h5",
  chart: "M4 20V9m8 11V4m8 16v-8",
  web: "M2 12a10 10 0 1 1 20 0a10 10 0 1 1-20 0 M2 12h20 M12 2q-9 10 0 20q9-10 0-20",
  instagram:
    "M7 3h10q4 0 4 4v10q0 4-4 4H7q-4 0-4-4V7q0-4 4-4 M8 12a4 4 0 1 1 8 0a4 4 0 1 1-8 0 M17 7h.3",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  check: "M4 12l5 5L20 6",
  hand: "M2 20q1-6 8-6t8 6 M6 7a4 4 0 1 1 8 0a4 4 0 1 1-8 0 M18 5v6m-3-3h6",
  clock: "M2 12a10 10 0 1 1 20 0a10 10 0 1 1-20 0 M12 6v6l4 3",
  msg: "M3 4h18v13H8l-5 4z M7 9h10M7 13h6",
  shield: "M12 2l9 4v5q0 7-9 11-9-4-9-11V6z M8 11l3 3 5-6",
};
function Icon({ name, size = 18 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  );
}
const text = (e) => e.text || e.form?.enquiry,
  email = (e) => (e.sender || e.form)?.email || "",
  source = (e) => (e.source === "instagram" ? "Instagram" : "Website");
const ident = (l) => "LF-" + String(l.id).padStart(3, "0");
const title = (l) => l.facts.company || (l.facts.need || "New") + " enquiry";
const sampleNames = [
  "Studio launch",
  "Shop chatbot",
  "Student research",
  "Complaint",
];
const routeMap = {
  book: "Booking invitation",
  follow: "Personalised follow-up",
  park: "Parked for now",
  review: "Human review",
  confirm: "Meeting recorded",
  merge: "Contact matched",
  replay: "Replay ignored",
  block: "Contact suppressed",
};
async function api(url, payload) {
  const r = await fetch(
    "/api/" + url,
    payload
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      : {},
  );
  const data = await r.json();
  if (!r.ok)
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the contact and message fields.",
    );
  return data;
}
function Evaluation({ data }) {
  const [version, set] = useState(1);
  if (!data) return <p>Loading the evaluation…</p>;
  const run = data.runs[version],
    m = run.metrics;
  return (
    <>
      <div className="heading">
        <div>
          <h1>Prompt comparison</h1>
          <p>
            Recorded CPU run · {m.n} inputs · {m.unique_leads} people ·{" "}
            {data.model}
          </p>
        </div>
        <div className="pills">
          {data.runs.map((r, i) => (
            <button
              key={r.version}
              onClick={() => set(i)}
              className={version === i ? "on" : ""}
            >
              Prompt {r.version}
            </button>
          ))}
        </div>
      </div>
      <div className="card pad wide">
        <h2>End-to-end results</h2>
        <table>
          <thead>
            <tr>
              {[
                "Prompt",
                "Score accuracy",
                "Hot recall",
                "Fields",
                "Routing",
                "Duplicates",
                "Mean time",
                "API cost",
              ].map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.runs.map((r) => {
              const n = r.metrics;
              return (
                <tr
                  key={r.version}
                  className={r.version === run.version ? "highlight" : ""}
                >
                  <td>{r.version}</td>
                  <td>{n.overall}%</td>
                  <td>{n.classes.Hot.recall}%</td>
                  <td>{n.field_accuracy}%</td>
                  <td>{n.routing}%</td>
                  <td>{n.repeat_accuracy}%</td>
                  <td>{(n.mean_ms / 1000).toFixed(2)}s</td>
                  <td>$0</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="split">
        <div className="card pad wide">
          <h2>Classification · {run.version}</h2>
          <p>Actual classes down the left. Predictions across the top.</p>
          <table>
            <thead>
              <tr>
                {["Actual", "Hot", "Warm", "Cold", "Precision", "Recall"].map(
                  (x) => (
                    <th key={x}>{x}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {data.labels.map((l, i) => (
                <tr key={l}>
                  <td>{l}</td>
                  {m.confusion[i].map((n, j) => (
                    <td key={j} className={i === j ? "hit" : n ? "miss" : ""}>
                      {n}
                    </td>
                  ))}
                  <td>{m.classes[l].precision}%</td>
                  <td>{m.classes[l].recall}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card pad">
          <h2>Cases to inspect</h2>
          <p>Expected grade and action → observed result</p>
          {run.results
            .filter(
              (r) =>
                r.grade !== r.expected_grade || r.action !== r.expected_action,
            )
            .map((r) => (
              <div className="missrow" key={r.id}>
                <b>{r.id}</b> {r.expected_grade} / {r.expected_action} →{" "}
                {r.grade} / {r.action}
              </div>
            ))}
          <p className="fine">
            Local compute costs excluded. Cases are synthetic and include
            deliberate repeats. Results describe this small test set.
          </p>
        </div>
      </div>
    </>
  );
}
function App() {
  const [desk, setDesk] = useState({ leads: [] }),
    [samples, setSamples] = useState([]),
    [ev, setEv] = useState(),
    [tab, setTab] = useState(0),
    [idx, setIdx] = useState(0),
    [sel, select] = useState(),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState(""),
    [custom, edit] = useState(false),
    [msg, write] = useState(""),
    [address, type] = useState(""),
    [channel, setChannel] = useState("website");
  const [trace, expand] = useState(false),
    [retry, setRetry] = useState(null);
  const refresh = () => api("desk").then(setDesk);
  useEffect(() => {
    Promise.all([
      refresh(),
      api("samples").then(setSamples),
      api("evaluation").then(setEv),
    ]).catch((e) => setNotice(e.message));
  }, []);
  const all = desk.leads,
    l = all.find((v) => v.id === sel) || all[0],
    s = samples[idx]?.event;
  function pick(i) {
    edit(false);
    setIdx(i);
    setNotice("");
    setRetry(null);
  }
  async function submit(payload, url = "events") {
    setBusy(true);
    setNotice("");
    expand(false);
    try {
      const r = await api(url, payload);
      select(r.id);
      await refresh();
      setNotice(routeMap[r.action] || "Status updated");
      setRetry(null);
    } catch (e) {
      setNotice(e.message);
      setRetry({ payload, url });
    } finally {
      setBusy(false);
    }
  }
  function run() {
    const key = crypto.randomUUID();
    submit(
      !custom
        ? s
        : channel === "website"
          ? {
              source: channel,
              event_id: key,
              form: { email: address || null, enquiry: msg },
            }
          : {
              source: channel,
              message_id: key,
              sender: { email: address || null },
              text: msg,
            },
    );
  }
  function booking(opt) {
    submit({}, "leads/" + l.id + "/reply/" + opt);
  }
  const last = l?.events.at(-1),
    draft = l?.messages.at(-1),
    contact = l?.contacts.join(", ");
  const act = (action) => submit({}, "leads/" + l.id + "/" + action);
  return (
    <>
      <header>
        <div className="wrap bar">
          <div className="brand">
            <i>
              <svg width="26" height="26" viewBox="0 0 28 28">
                <path d="M4 4h9v11h11v9H4z" fill="white" />
                <circle cx="20" cy="8" r="4.6" fill="#bbf479" />
              </svg>
            </i>
            LeadFlow
          </div>
          <nav>
            {["Enquiry desk", "Evaluation"].map((t, i) => (
              <button
                key={i}
                className={i === tab ? "active" : ""}
                onClick={() => setTab(i)}
              >
                <Icon name={i ? "chart" : "inbox"} />
                {t}
              </button>
            ))}
          </nav>
          <span className="mode">
            <i />
            {desk.mode === "live" ? "Local Qwen" : "Recorded AI"} ·{" "}
            {desk.prompt}
          </span>
        </div>
      </header>
      <main className="wrap">
        {tab === 1 ? (
          <Evaluation data={ev} />
        ) : (
          <>
            <div className="heading">
              <div>
                <h1>Enquiry desk</h1>
                <p>Inspect a lead from first contact to the next action.</p>
              </div>
              <div className="safe">
                <Icon name="shield" /> Synthetic data · Delivery simulated
              </div>
            </div>
            <div className="stats">
              {[
                ["People", all.length],
                ["Hot", all.filter((x) => x.grade === "Hot").length],
                ["Warm", all.filter((x) => x.grade === "Warm").length],
                ["Cold", all.filter((x) => x.grade === "Cold").length],
                [
                  "Needs review",
                  all.filter((x) => x.status === "Review").length,
                ],
              ].map(([key, n], i) => (
                <div key={key}>
                  <span>
                    <i className={"dot d" + i} />
                    {key}
                  </span>
                  <b>{n}</b>
                </div>
              ))}
            </div>
            <div className="grid">
              <div className="card pad entry">
                <h2>
                  <Icon name="inbox" /> Incoming enquiry
                </h2>
                <div className="pick">
                  <label htmlFor="select">Example</label>
                  <select
                    id="select"
                    disabled={busy}
                    value={custom ? "custom" : idx}
                    onChange={(e) =>
                      e.target.value === "custom"
                        ? edit(true)
                        : pick(+e.target.value)
                    }
                  >
                    {samples.map(({ id, event }, i) => (
                      <option key={id} value={i}>
                        {id} · {sampleNames[i] || text(event).slice(0, 40)}
                      </option>
                    ))}
                    <option value="custom">Write a synthetic enquiry</option>
                  </select>
                </div>
                {custom ? (
                  <>
                    <label htmlFor="channel">Channel</label>
                    <select
                      id="channel"
                      value={channel}
                      onChange={(e) => setChannel(e.target.value)}
                    >
                      <option>website</option>
                      <option>instagram</option>
                    </select>
                    <label htmlFor="email">Fictional email</label>
                    <input
                      id="email"
                      value={address}
                      onChange={(e) => type(e.target.value)}
                      placeholder="buyer@example.test"
                    />
                    <label htmlFor="msg">Enquiry</label>
                    <textarea
                      id="msg"
                      value={msg}
                      onChange={(e) => write(e.target.value)}
                      maxLength={750}
                    />
                    {desk.mode === "replay" && (
                      <p className="fine">
                        Unseen enquiries go to review in recorded mode.
                      </p>
                    )}
                  </>
                ) : (
                  s && (
                    <div className="sample">
                      <b>
                        <Icon
                          name={s.source === "website" ? "web" : "instagram"}
                        />
                        {source(s)} <small>{s.message_id || s.event_id}</small>
                      </b>
                      <p>{text(s)}</p>
                      <small>{email(s) || "No contact supplied"}</small>
                    </div>
                  )
                )}
                <button
                  className="primary full"
                  disabled={busy || !s || (custom && !msg.trim())}
                  onClick={run}
                >
                  {busy ? "Processing…" : "Process enquiry"}
                  <Icon name="arrow" />
                </button>
                <div className="note" role="status">
                  {notice}
                  {retry && (
                    <button onClick={() => submit(retry.payload, retry.url)}>
                      Retry
                    </button>
                  )}
                </div>
                <div className="recent">
                  <h3>
                    Lead history <small>{all.length}</small>
                  </h3>
                  {!all.length && (
                    <p>Process a sample to create your first record.</p>
                  )}
                  {all.map((a) => (
                    <button
                      key={a.id}
                      className={a.id === l?.id ? "row chosen" : "row"}
                      onClick={() => {
                        select(a.id);
                        setNotice("");
                        expand(false);
                      }}
                    >
                      <span>
                        {ident(a)} · {title(a)}
                      </span>
                      <i className={"badge " + a.grade}>{a.grade}</i>
                    </button>
                  ))}
                </div>
              </div>
              {!l ? (
                <div className="card empty">
                  <i>
                    <Icon name="msg" size={34} />
                  </i>
                  <h2>Ready for the first enquiry</h2>
                  <p>
                    Process the sample on the left to see the extracted details,
                    score and response.
                  </p>
                </div>
              ) : (
                <div className="card pad profile">
                  <div className="leadhead">
                    <div>
                      <small>
                        {ident(l)} · {source(last)} · {l.events.length} event
                        {l.events.length !== 1 ? "s" : ""}
                      </small>
                      <h2>{title(l)}</h2>
                    </div>
                    <span className={"badge large " + l.grade}>
                      {l.grade} · {l.points}/100
                    </span>
                  </div>
                  <div className="facts">
                    {[
                      ["Service", l.facts.need],
                      [
                        "Budget",
                        l.facts.inr
                          ? "₹" + l.facts.inr.toLocaleString("en-IN")
                          : null,
                      ],
                      [
                        "Timeline",
                        l.facts.days ? l.facts.days + " days" : null,
                      ],
                      [
                        "Decision-maker",
                        l.facts.decision_maker == null
                          ? null
                          : l.facts.decision_maker
                            ? "Yes"
                            : "No",
                      ],
                      ["Location", l.facts.location],
                      ["Contact", contact],
                    ].map(([k, v]) => (
                      <div key={k}>
                        <small>{k}</small>
                        <strong>{v || "Unknown"}</strong>
                      </div>
                    ))}
                  </div>
                  <div className="why">
                    <div>
                      <h3>Scoring signals</h3>
                      <p>{l.reason}</p>
                    </div>
                    <div className="conf">
                      <small>Confidence</small>
                      <b>{Math.round(l.confidence * 100)}%</b>
                    </div>
                  </div>
                  <div className="action">
                    <div className="inline">
                      <h3>
                        <Icon name={l.status === "Review" ? "hand" : "msg"} />
                        {l.status} {l.booked && " · " + l.booked}
                      </h3>
                      <small>Owner · {l.owner}</small>
                    </div>
                    {["Review", "Assigned", "Opted out", "Closed"].includes(
                      l.status,
                    ) ? (
                      <p>
                        {l.status === "Review"
                          ? "Automation paused. A person should inspect the enquiry before responding."
                          : l.status === "Opted out"
                            ? "Automated messages are blocked."
                            : l.status === "Closed"
                              ? "Human outcome recorded · " + l.feedback
                              : "A sales representative now owns this case."}
                      </p>
                    ) : draft ? (
                      <>
                        <p>{draft.body}</p>
                        <small>
                          {draft.state} · {l.messages.length} of 3 messages
                        </small>
                      </>
                    ) : (
                      <p>
                        No automated message. This record is available for later
                        review.
                      </p>
                    )}
                    {l.status === "Booking" && (
                      <div className="controls">
                        {["A", "B"].map((o) => (
                          <button
                            key={o}
                            disabled={busy}
                            onClick={() => booking(o)}
                          >
                            Simulate reply {o}
                          </button>
                        ))}
                      </div>
                    )}
                    {l.status === "Review" && (
                      <button onClick={() => act("accept")} disabled={busy}>
                        Accept handover
                      </button>
                    )}
                    {l.status === "Assigned" && (
                      <div className="controls">
                        {["won", "lost"].map((k) => (
                          <button
                            key={k}
                            onClick={() => act(k)}
                            disabled={busy}
                          >
                            Mark {k}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                  <button
                    className="trace"
                    aria-expanded={trace}
                    onClick={() => expand(!trace)}
                  >
                    <Icon name="clock" /> Activity &amp; model trace{" "}
                    <b>{trace ? "−" : "+"}</b>
                  </button>
                  {trace && (
                    <div className="trail">
                      {l.history.map((r) => (
                        <div className="trailrow" key={r.id}>
                          <b>{r.state}</b> {r.note}
                        </div>
                      ))}
                      {l.events.map((r, i) => (
                        <details key={i}>
                          <summary>
                            {source(r)} · {r.action} · {r.audit.prompt}
                          </summary>
                          <p>{r.input}</p>
                          <pre>{JSON.stringify(r.audit, null, 2)}</pre>
                        </details>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
