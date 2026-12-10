"""Exercise the published Scala examples and compile independent callers of their APIs."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "plugin/skills/scala3"
sys.path.insert(0, str(ROOT / "plugin/skills/verify-markdown-snippets/scripts"))
from extract_snippets import extract
from verify_scala import check_files, scala_flags

SNIPPETS = [
    (page.stem.split("-")[0], snippet)
    for section in ("catalog", "usecases")
    for page in sorted((GUIDE / section).glob("*.md"))
    for snippet in extract(page.read_text())
    if snippet["language"] == "scala"
]
EXAMPLES = [
    pytest.param(s["source"], id=f"{page}-L{s['line']}")
    for page, s in SNIPPETS if "run" in s["attributes"]
]


def source(page, signature):
    [body] = [s["source"] for name, s in SNIPPETS if name == page and signature in s["source"]]
    return body


def run(folder, body, main=None):
    path = folder / "Example.scala"
    path.write_text(body)
    main_args = ["--main-class", main] if main else []
    result = subprocess.run(["scala-cli", "run", "--server=false", *scala_flags(reference_options=True), *main_args, str(path)],
                            cwd=folder, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("body", EXAMPLES)
def test_run_published_example(tmp_path, body):
    run(tmp_path, body)


@pytest.mark.parametrize(("page", "signature", "misuses"), [
    ("UC09", "final class ServerBuilder", [
        ('ServerBuilder().withHost("x").build()', "E172"),
        ('ServerBuilder().withPort(7).build()', "E172"),
        ('new ServerBuilder[String, Int]("", 0, 0)', "E173"),
    ]),
    ("UC13", "final class PersonBuilder", [
        ('PersonBuilder().setAge(1)', "E008"),
        ('PersonBuilder().setName("x").build', "E008"),
        ('new PersonBuilder[Person](Person("x", 1))', "E173"),
    ]),
    ("UC13", "final class Session", [
        ('Session.disconnected.step(Protocol.Query("early"))', "E007"),
        ('Session.disconnected.step(Protocol.Connect("x")).step(Protocol.Disconnect())', "E007"),
        ('new Session[State.Authenticated.type](Vector.empty)', "E173"),
    ]),
    ("UC18", "final class Vec", [
        ('Vec.from[2](List(1.0, 2.0)).get.dot(Vec.from[1](List(1.0)).get)', "E007"),
        ('new Vec[9](Vector.empty, 9)', "E173"),
    ]),
    ("T15", "final class Matrix", [
        ('Matrix.from[1, 2](Nil).get.multiply(Matrix.from[1, 1](Nil).get)', "E007"),
        ('new Matrix[2, 2](Vector.empty, 2, 2)', "E173"),
    ]),
    ("UC01", "object JobService", [
        ('Job.Queued(Nil)', "E007"),
        ('Job.Done("unchecked")', "E007"),
        ('JobService.firstStep(Job.Done(NonBlank.parse("result", "x").toOption.get))', "E007"),
    ]),
    ("UC08", "def processOrPropagate", [
        ('try process("test") catch case e: ValidationError => e.getMessage', "E172"),
    ]),
])
def test_public_api_rejects_misuse(tmp_path, page, signature, misuses):
    module = tmp_path / "Domain.scala"
    module.write_text(source(page, signature))
    caller = tmp_path / "Caller.scala"
    header = "import language.experimental.saferExceptions\n" if page == "UC08" else ""
    caller.write_text(header + "\n".join(f"def misuse{i} = {expr}" for i, (expr, _) in enumerate(misuses)))
    result = check_files([module, caller])
    assert result["ran"] and not result["ok"], result
    assert {(e["file"], e["line"], e["rule"]) for e in result["errors"]} == {
        (str(caller.resolve()), i + header.count("\n"), code) for i, (_, code) in enumerate(misuses, 1)
    }, result["errors"]
    if page == "UC08":
        assert "CanThrow[NetworkError]" in result["errors"][0]["message"]


def test_new_job_state_requires_a_formatter_branch(tmp_path):
    body = source("UC01", "object JobService")
    body = body.replace("enum Job:\n", "enum Job:\n  case Paused\n")
    target = tmp_path / "Domain.scala"
    target.write_text(body)
    match_line = next(i for i, line in enumerate(body.splitlines(), 1) if "def render(job:" in line)
    for options, kind in [((), "warnings"), (("-O", "-Werror"), "errors")]:
        result = check_files([target], options=options)
        assert result["ran"] and result["ok"] == (kind == "warnings"), result
        assert any(e["rule"] == "E029" and e["line"] == match_line and "Paused" in e["message"]
                   for e in result[kind]), result[kind]


def test_scoped_zio_supplies_its_own_scope(tmp_path):
    domain = tmp_path / "Domain.scala"
    domain.write_text(source("UC21", "val scoped:"))
    caller = tmp_path / "Caller.scala"
    caller.write_text("val result: zio.Task[String] = scoped")
    result = check_files([domain, caller])
    assert result["ran"] and result["ok"], result


def test_matchable_diagnostic_depends_on_source_and_warning_settings(tmp_path):
    body = source("T14", "final class Label:")
    example = tmp_path / "Label.scala"
    example.write_text("\n".join(line for line in body.splitlines() if not line.startswith("//>")))
    future = ("-O", "-source:future")
    for options, expected in [((), None), (future, "warnings"), (future + ("-O", "-Werror"), "errors")]:
        result = check_files([example], options=options)
        assert result["ran"] and result["ok"] == (expected != "errors"), result
        issues = [kind for kind in ("warnings", "errors") for e in result[kind] if e["rule"] == "E165"]
        assert issues == ([expected] if expected else [])


def test_boundary_errors(tmp_path):
    body = source("UC01", "object JobService")
    run(tmp_path, body + '''
@main def boundaryChecks(): Unit =
  val q = Fields(Some("queued"), Some(List("fetch")), None)
  val d = Fields(Some("done"), None, Some("artifact"))
  val invalid = List(
    q.copy(state = None) -> FieldError("state", "missing"),
    q.copy(state = Some("other")) -> FieldError("state", "unknown value 'other'"),
    q.copy(steps = None) -> FieldError("steps", "missing"),
    q.copy(steps = Some(Nil)) -> FieldError("steps", "empty"),
    q.copy(steps = Some(List(" "))) -> FieldError("steps[0]", "blank"),
    q.copy(steps = Some(List("fetch", ""))) -> FieldError("steps[1]", "blank"),
    q.copy(result = Some("early")) -> FieldError("result", "unexpected for queued"),
    d.copy(steps = Some(Nil)) -> FieldError("steps", "unexpected for done"),
    d.copy(result = None) -> FieldError("result", "missing"),
    d.copy(result = Some(" ")) -> FieldError("result", "blank")
  )
  for (fields, expected) <- invalid do assert(JobService.parse(fields) == Left(expected))
''', "boundaryChecks")


def test_callback_failure_closes_owned_reader(tmp_path):
    run(tmp_path, source("UC13", "final class DbConnection") + '''
@main def readerChecks(): Unit =
  var delayed: () => Option[String] = () => None
  val failure = new IllegalStateException("caller")
  val outcome = Try(DbConnection.withDb("data") {
    delayed = () => summon[DbConnection].read()
    throw failure
  })
  assert(outcome.failed.toOption.contains(failure))
  assert(Try(delayed()).failed.toOption.exists(_.isInstanceOf[IOException]))
''', "readerChecks")


def test_capture_checked_log_closes_on_exception(tmp_path):
    definition = source("T12", "def usingLogFile").split("// Safe:", 1)[0]
    run(tmp_path, definition + '''
@main def logChecks(): Unit =
  val failure = new IllegalStateException("caller")
  var descriptor: Option[java.io.FileDescriptor] = None
  val outcome = scala.util.Try(usingLogFile { stream =>
    descriptor = Some(stream.getFD)
    throw failure
  })
  assert(outcome.failed.toOption.contains(failure))
  assert(descriptor.exists(fd => !fd.valid()))
''')
