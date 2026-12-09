"""Compile and run the TypeScript examples shipped in the skill."""
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugin/skills/verify-markdown-snippets/scripts"))
from extract_snippets import extract
from verify_typescript import TSC_FLAGS, TS_PROJECT, check_files, run_tsc

GUIDE = ROOT / "plugin/skills/typescript"
PAGES = sorted(GUIDE.glob("*/*.md"))
EXAMPLES = [pytest.param(s["source"], id=f"{page.stem}-{s['index']}")
            for page in PAGES for s in extract(page.read_text()) if "run" in s["attributes"]
            and s["language"] in {"typescript", "ts"}]


def example(page_id, definition):
    page, = GUIDE.glob(f"*/{page_id}-*.md")
    source, = (s["source"] for s in extract(page.read_text()) if definition in s["source"])
    return source


def execute(source):
    tmp = TS_PROJECT / "snippet_tmp"
    tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as directory:
        folder = Path(directory)
        module = folder / "example.ts"
        module.write_text(source)
        out = folder / "dist"
        flags = [f for f in TSC_FLAGS if f != "--noEmit"] + ["--noEmitOnError", "--outDir", str(out)]
        checked = check_files([module], flags)
        assert checked["ran"] and checked["ok"], (checked["raw_stderr"], checked["errors"])
        (out / "package.json").write_text('{"type":"module"}')
        subprocess.run(["node", "--unhandled-rejections=strict", str(out / "example.js")],
                       cwd=folder, check=True, timeout=10)


@pytest.mark.parametrize("source", EXAMPLES)
def test_published_example(source):
    execute(source)


def test_job_boundary_and_field_errors():
    execute(example("UC19", "function parseJob(") + """
const inputs: unknown[][] = [[], new Array<string>(1)];
let shorter: unknown[][] = [[]];
for (let size = 1; size <= 3; size++) {
  shorter = shorter.flatMap(xs => ["", "step", 1, null, undefined, {}].map(x => [...xs, x]));
  inputs.push(...shorter);
}
for (const steps of inputs) {
  const r = parseJob({status:"queued", id:"q", steps});
  const valid = steps.length > 0 && Array.from(steps).every(s => typeof s === "string");
  if (r.success !== valid) throw Error("wrong steps result");
}
for (const n of [0, 2.5, -1, NaN, Infinity]) {
  const r = parseJob({status:"completed", id:"done", duration:n});
  if (r.success !== (Number.isFinite(n) && n >= 0)) throw Error("wrong duration");
  if (!r.success && r.error.issues[0]?.path[0] !== "duration") throw Error("wrong error path");
  if (r.success && (lookupJob([r.data], "done") !== r.data ||
      formatJob(r.data) !== "done: " + n)) throw Error("lost completed job");
}
""")


def test_new_variant_requires_formatter_case():
    source = example("UC19", "function parseJob(")
    extended = source.replace("[queued, completed]", '[queued, completed, z.object({ status: z.literal("cancelled"), id: z.string() })]')
    line = next(i for i, s in enumerate(extended.splitlines(), 1) if "job satisfies never" in s)
    checked = run_tsc(extended)
    assert checked["ran"] and any(e["line"] == line and e["rule"] == "TS1360" for e in checked["errors"])


def test_switch_detects_removed_event():
    source = example("UC19", "default: e satisfies never;")
    deleted = '\n'.join(l for l in source.splitlines() if 'case "deleted":' not in l)
    checked = run_tsc(deleted)
    assert checked["ran"] and [e["rule"] for e in checked["errors"]] == ["TS1360"]


def test_wire_dates_and_shape():
    execute(example("UC19", "const wireSchema =") + """
for (const end of [undefined, null, now]) {
  const event: DomainEvent = { occurredAt: now, amount: -7n, history: [now] };
  if (end !== undefined) event.expiresAt = end;
  const again = fromWire(JSON.parse(JSON.stringify(toWire(event))));
  if (("expiresAt" in again) !== ("expiresAt" in event) ||
      again.expiresAt?.getTime() !== end?.getTime() || (again.expiresAt === null) !== (end === null))
    throw Error("lost optional date");
}
for (const malformed of [{...wire, amount:"no"}, {...wire, history:["bad"]}, {...wire, occurredAt:null}]) {
  if (wireSchema.safeParse(malformed).success) throw Error("accepted invalid wire data");
}
""")
    execute(example("UC19", "function greetUser(") + """
const valid = {id:user.id, email:user.email, role:user.role, profile:user.profile, createdAt:user.createdAt.toISOString()};
if (!User.safeParse(valid).success) throw Error("rejected a valid wire user");
for (const change of [{email:"bad"}, {id:"bad"}, {createdAt:null}, {createdAt:0}]) {
  if (UserSchema.safeParse({...valid, ...change}).success) throw Error("accepted invalid wire data");
}
""")


def test_profile_date_and_failure_channels():
    execute(example("UC21", "async function fetchUserProfile") + """
const raw = {id:"a", displayName:"A", avatarUrl:null, joinedAt:"2024-01-01T00:00:00Z"};
const profile = await fetchUserProfile("a", async () => ({ json: async () => raw }));
if (profile.joinedAt.getUTCFullYear() !== 2024) throw Error("expected Date");
const bad = await fetchUserProfile("a", async () => ({ json: async () => ({...raw, joinedAt:null}) }))
  .then(() => false, () => true);
if (!bad) throw Error("accepted null");
""")
    execute(example("UC21", "function buildProfile(") + """
const response = (data: unknown, status = 200) => ({ok: status === 200, status, json: async () => data});
const cases: [Read, AppError["tag"]][] = [
  [async () => { throw TypeError("offline"); }, "NetworkError"],
  [async () => response({}, 503), "NetworkError"], [async () => response({}, 404), "NotFound"],
  [async () => response({}), "ParseError"],
  [async () => ({...response({}), json: async () => { throw SyntaxError("JSON"); }}), "ParseError"],
];
for (const [read, tag] of cases) {
  const result = await buildProfile("a", read)();
  if (!E.isLeft(result) || result.left.tag !== tag) throw Error("wrong error channel");
}
const result = await buildProfile("a", async url => response(url.includes("/users/")
  ? {id:"a", teamId:"b"} : {id:"b", name:"B"}))();
if (!E.isRight(result) || result.right.team.name !== "B") throw Error("lost team");
""")


def test_plain_record_keys_and_open_object_guard():
    execute(example("UC15", "function deepEq(") + """
if (deepEq({x:undefined}, {y:undefined}) || !deepEq({x:undefined}, {x:undefined}))
  throw Error("incorrect own keys");
""")
    execute(example("T14", "function isCat(animal") + """
let barked = false;
const withExtra = { bark() { barked = true; }, meow: 0 };
speak(withExtra);
if (!barked) throw Error("wrong branch");
""")


def test_deadline_clears_timer_and_waits_for_cancellation():
    source = example("UC21", "async function withTimeout<T>(")
    execute(source + """
export {};
let fire: (() => void) | undefined;
Object.assign(globalThis, {
  setTimeout(action: () => void) { fire = action; return 1; },
  clearTimeout(_id: number) { fire = undefined; },
});
function expire() { if (!fire) throw Error("missing deadline"); fire(); }
const fast = await withTimeout(async () => 7, 100);
if (fast !== 7 || fire !== undefined) throw Error("live timer after success");

function gate() {
  let open!: () => void;
  const promise = new Promise<void>(resolve => { open = resolve; });
  return { open, promise };
}
const started = gate(), aborted = gate(), finish = gate();
let cleaned = false;
const ended = withTimeout(async signal => {
  started.open();
  await new Promise<void>(resolve => signal.addEventListener("abort", resolve, { once: true }));
  aborted.open();
  await finish.promise;
  cleaned = true;
}, 100).then(() => { throw Error("missed timeout"); }, cause => {
  if (!cleaned || !(cause instanceof Error) || !cause.message.includes("Timed out"))
    throw Error("lost timeout or returned before cleanup");
});
await started.promise;
expire();
await aborted.promise;
finish.open();
await ended;
if (fire !== undefined) throw Error("live timer after timeout");
""")


def test_freeze_inference():
    checked = run_tsc('const literal: "queued" = Object.freeze({status:"queued"}).status;\n'
                      'const value = {status:"queued"};\n'
                      'const widened: "queued" = Object.freeze(value).status;')
    assert checked["ran"] and [(e["line"], e["rule"]) for e in checked["errors"]] == [(3, "TS2322")]
