// Exercise the installed source with scripted agent replies. No T3 server or network.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import test, { after } from "node:test";

const home = mkdtempSync(join(tmpdir(), "research-test-"));
process.env.HOME = home;
assert.equal(homedir(), home);
after(() => rmSync(home, { recursive: true }));
const source = execFileSync("python3", ["-B", "-c", "import deep,sys; sys.stdout.buffer.write(deep.build())"],
  { cwd: new URL(".", import.meta.url) });
let workflow;
globalThis.Schema = { Struct() {}, Array() {}, Literals() {} };
globalThis.T3 = {
  workflow: (_, config, run) => { workflow = run; },
  *title() {},
  *step(key, options, body) {
    return key === expiredAt ? Number.MAX_SAFE_INTEGER : body();
  },
  *wait() { return true; },
};
globalThis.Option = { isNone: signal => !signal };
globalThis.Effect = {
  fn: f => f, sync: f => f, gen: f => f(),
  *all(jobs, options) {
    assert.ok(options.concurrency >= jobs.length);
    const results = [];
    for (const job of jobs) results.push(yield* job);
    return results;
  },
};
await import("data:text/javascript;base64," + source.toString("base64"));

const evidence = [{ claim: "B costs less", source: "R2", basis: "9 < 10" }];
const may = { subject: "May", action: "B", basis: "Price", evidence, missing: "",
  rival: "A", objection: "", revisit: "New prices" };
const june = { ...may, subject: "June" };
const gap = { ...june, action: "Wait", evidence: [], missing: "June fee" };
const check = { next: "Sum fees", newBasis: "R3 + R4", wouldChange: "B costs more" };
const challenge = { premise: "No fees", next: "Read terms", wouldChange: "A wins" };
const review = (decisions, probe = {}) => ({ decisions, next: "", newBasis: "", wouldChange: "", ...probe });

let sequence = 0, expiredAt;
function run(replies, overrides = {}, expire, customReply = null) {
  expiredAt = expire;
  const calls = [];
  const input = {
    subjects: ["May", "June"], question: "Pick by month", project: "sandbox",
    materials: "ORIGINAL RECORDS", scope: "packet", language: "en", rounds: 3, minutes: 2,
    models: Object.fromEntries(["collector", "writer", "verifier"].map(model => [model, { model }])),
    initial: "", challenge: { premise: "", next: "", wouldChange: "" }, ...overrides,
  };
  T3.agent = { *try(key, { brief, runtimeMode }) {
    const kind = key.split("-")[0];
    const repair = key.endsWith("-repair");
    calls.push({ kind, key, repair, brief });
    assert.equal(runtimeMode, "approval-required");
    if (customReply) {
      const override = customReply({ kind, key, repair, brief });
      if (override !== undefined) {
        return { outcome: "completed", value: typeof override === "string" ? override : JSON.stringify(override) };
      }
    }
    const value = kind === "audit" ? replies.shift() : kind === "challenge" ? challenge :
      kind === "draft" ? { options: [{ label: "A", assessment: "Old winner" }], dissent: "" } :
      { answer: "A", evidence: [], alternative: "", uncertainty: "" };
    return { outcome: "completed", value: JSON.stringify(value) };
  } };
  const { directory, status } = workflow(input, { id: "test-" + ++sequence }).next().value;
  assert.ok(directory.startsWith(home + "/"));
  const read = file => readFileSync(join(directory, file), "utf8");
  const state = JSON.parse(read("state.json"));
  const html = read("index.html");
  assert.deepEqual(JSON.parse(html.match(/id="data">(.+?)<\/script>/)[1]).state, state);
  assert.equal(state.status, status);
  assert.equal(state.launched, calls.length);
  return { state, status, calls, report: read("report.md") };
}

test("missing, duplicate, unknown or unsupported decisions never pass", () => {
  for (const rows of [[may], [may, may], [may, { ...june, subject: "July" }],
    [may, { ...june, evidence: [] }], [may, { ...june, action: 1 }]]) {
    assert.equal(run([review(rows)]).status, "failed");
  }
});

test("final evidence follows a changed choice, extra keys are stripped, optional tests stop", () => {
  const result = run([review([{ ...may, extra: "discard" }, june], check)], { rounds: 1 });
  assert.equal(result.status, "accepted");
  assert.equal(result.calls.length, 4);
  assert.match(result.report, /## May\s+B[\s\S]*R2/);
  assert.doesNotMatch(result.report, /Old winner|Sum fees|Provisional/);
  assert.doesNotMatch(JSON.stringify(result.state), /discard/);
});

test("blind branch sees neither proposal nor test, writer skips the raw packet", () => {
  for (const given of [false, true]) {
    const { calls, state } = run([review([may, june])], { initial: "PRIOR", ...(given ? { challenge } : {}) });
    assert.equal(calls.length, given ? 4 : 5);
    assert.equal(state.total, given ? 8 : 9);
    assert.doesNotMatch(calls.find(c => c.kind === "blind").brief, /PRIOR|Read terms/);
    assert.doesNotMatch(calls.find(c => c.kind === "draft").brief, /ORIGINAL RECORDS/);
    assert.match(calls.find(c => c.kind === "audit").brief, /ORIGINAL RECORDS/);
  }
});

test("one probe and scoped review preserve or revise earlier decisions", () => {
  for (const updates of [[june], [{ ...may, action: "A" }, june]]) {
    const { calls, status, state } = run([review([may, gap], check), review(updates)]);
    assert.equal(status, "accepted");
    assert.deepEqual(calls.map(c => c.kind), ["primary", "blind", "draft", "audit", "probe", "audit"]);
    assert.deepEqual(state.audit.decisions, updates.length === 1 ? [may, june] : updates);
  }
  assert.equal(run([review([may, gap], check), review([may])]).status, "failed");
});

test("round limit, missing novelty or a repeated test+basis preserve partial results; same basis with distinct test continues", () => {
  const first = review([may, gap], check);
  const last = run([first], { rounds: 1 });
  assert.equal(last.status, "limited");
  assert.match(last.report, /Limit reached/);
  assert.equal(run([review([may, gap], { ...check, newBasis: "" })]).calls.length, 4);

  // Repeating both next and newBasis (case/whitespace normalized) triggers collision
  const repeated = run([first, review([gap], { ...check, next: "  sum   fees ", newBasis: "r3 + r4" })]);
  assert.equal(repeated.status, "limited");
  assert.equal(repeated.calls.length, 6);
  assert.match(repeated.report, /Repeated test/);

  // Distinct next against the same primary source newBasis does NOT falsely collide
  const sameBasisNewTest = run([
    first,
    review([gap], { ...check, next: "Check June exemption" }),
    review([june]),
  ]);
  assert.equal(sameBasisNewTest.status, "accepted");
  assert.equal(sameBasisNewTest.calls.length, 8);

  assert.equal(run([review([{ ...gap, subject: "May" }, gap])]).status, "blocked");
});

test("deadline before review, before a probe and after a probe", () => {
  const partial = review([may, gap], check);
  assert.equal(run([], {}, "time-3").status, "budget");
  assert.equal(run([partial], {}, "time-4").status, "limited");
  const afterProbe = run([partial], {}, "time-5");
  assert.equal(afterProbe.status, "limited");
  assert.match(afterProbe.report, /unreviewed/);
  assert.equal(run([review([may, june])], { checkpoint: true }).status, "accepted");
});

test("a distinct second probe fits the default limit", () => {
  const { calls, state, status } = run([
    review([may, gap], check),
    review([gap], { ...check, newBasis: "R5", next: "Check exemption" }),
    review([june]),
  ]);
  assert.equal(status, "accepted");
  assert.equal(calls.length, state.total);
  assert.equal(calls.filter(c => c.kind === "draft").length, 1);
});

test("unescaped control characters inside JSON string values are parsed", () => {
  const rawDraft = "{\"options\":[{\"label\":\"A\",\"assessment\":\"Line 1\nLine 2\t\\\"quoted\\\"\r\nLine 3\"}],\"dissent\":\"Note 1\nNote 2\"}";
  const { status, state } = run([review([may, june])], { rounds: 1 }, undefined, ({ kind }) =>
    kind === "draft" ? rawDraft : undefined
  );
  assert.equal(status, "accepted");
  assert.equal(state.history.find(h => h.kind === "draft").value.options[0].assessment, "Line 1\nLine 2\t\"quoted\"\r\nLine 3");
});

test("fenced JSON with stray braces in prose, null/missing optional strings, and normalized subject casing succeed", () => {
  const looseMay = { subject: "  may ", action: "B", basis: "Price", evidence, rival: "A", revisit: "New prices", objection: null };
  const looseJune = { subject: "JUNE", action: "B", basis: "Price", evidence, rival: "A", revisit: "New prices" };
  const fencedAudit = "Note {ignored brace} before block:\n```json\n" +
    JSON.stringify({ decisions: [looseMay, looseJune] }) +
    "\n```\nTrailing {brace} note.";
  const { status, state } = run([], { rounds: 1 }, undefined, ({ kind }) => {
    if (kind === "draft") return "Prose {x}\n```json\n{\"options\":[{\"label\":\"A\",\"assessment\":\"OK\"}]}\n```\n";
    if (kind === "audit") return fencedAudit;
    return undefined;
  });
  assert.equal(status, "accepted");
  assert.deepEqual(state.audit.decisions.map(d => d.subject), ["May", "June"]);
  assert.equal(state.audit.decisions[0].objection, "");
  assert.equal(state.audit.decisions[1].missing, "");
});

test("empty draft options fail at draft (with 1 repair retry) without burning an audit call", () => {
  // Always empty draft -> fails after 1 repair retry, never launches audit
  const failed = run([review([may, june])], { rounds: 1 }, undefined, ({ kind }) =>
    kind === "draft" ? { options: [], dissent: "" } : undefined
  );
  assert.equal(failed.status, "failed");
  assert.equal(failed.calls.filter(c => c.kind === "draft").length, 2);
  assert.equal(failed.calls.filter(c => c.kind === "audit").length, 0);

  // Malformed or empty first draft recovered on 1 schema-repair retry -> accepted
  const recovered = run([review([may, june])], { rounds: 1 }, undefined, ({ kind, repair }) => {
    if (kind === "draft" && !repair) return "not valid json at all";
    if (kind === "draft" && repair) return { options: [{ label: "B", assessment: "Cheaper" }], dissent: "" };
    return undefined;
  });
  assert.equal(recovered.status, "accepted");
  assert.equal(recovered.calls.filter(c => c.kind === "draft" && c.repair).length, 1);
  assert.equal(recovered.calls.filter(c => c.kind === "audit").length, 1);
});

test("empty audit decisions trigger repair retry, and expired budget skips repair retry", () => {
  const repairedAudit = run([], { rounds: 1 }, undefined, ({ kind, repair }) => {
    if (kind === "audit" && !repair) return { decisions: [], next: "", newBasis: "", wouldChange: "" };
    if (kind === "audit" && repair) return review([may, june]);
    return undefined;
  });
  assert.equal(repairedAudit.status, "accepted");
  assert.equal(repairedAudit.calls.filter(c => c.kind === "audit" && c.repair).length, 1);

  const expired = run([], { rounds: 1 }, "retry-time-draft-3", ({ kind, repair }) => {
    if (kind === "draft" && !repair) return { options: [], dissent: "" };
    return undefined;
  });
  assert.equal(expired.status, "budget");
  assert.equal(expired.calls.filter(c => c.kind === "draft" && c.repair).length, 0);
});
