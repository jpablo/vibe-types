"""Compile the published modules and exercise them from a separate Lean client."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[1]
GUIDE = ROOT / "plugin/skills/lean"
EXAMPLES = GUIDE / "examples"
sys.path.insert(0, str(ROOT / "plugin/skills/verify-markdown-snippets/scripts"))
from extract_snippets import extract
from verify_lean import check_file


def sample(page, declaration):
    file, = GUIDE.glob(f"*/{page}-*.md")
    source, = [s["source"] for s in extract(file.read_text()) if declaration in s["source"]]
    return source


def write(folder, name, source):
    path = folder / name
    path.write_text(source)
    return path


def build(path):
    result = check_file(path, build=True)
    assert result["ok"], result


def reject(folder, source, expected):
    result = check_file(write(folder, "Invalid.lean", source))
    assert result["ran"] and not result["ok"] and not result["checks"]
    assert result["errors"] and all(expected in e["message"] for e in result["errors"]), result


def run(path):
    result = check_file(path)
    assert result["ok"], result
    lean = subprocess.check_output(["elan", "which", "lean"], cwd=PROJECT, text=True).strip()
    return subprocess.run([lean, "--run", path.name], cwd=path.parent,
                          env={**os.environ, "LEAN_PATH": str(path.parent)},
                          capture_output=True, text=True, timeout=60, check=True).stdout


def test_queue_and_external_callers(tmp_path):
    module = Path(shutil.copy(EXAMPLES / "JobQueue.lean", tmp_path))
    build(module)
    output = run(Path(shutil.copy(EXAMPLES / "QueueClient.lean", tmp_path)))
    assert output.count("Round trip passed") == 3 and "steps[1]" in output
    header = "import JobQueue\nopen JobQueue\n"
    reject(tmp_path, header + "def wrong (c : Completed) := Queued.start c", "Application type mismatch")
    reject(tmp_path, header + 'def empty : Queued := ⟨"x", ⟨[], by decide⟩⟩', "is false")
    reject(tmp_path, header + 'def skip : Running := {id := "x", currentStep := "", remainingSteps := []}', "private")


def test_new_state_requires_formatter_branch(tmp_path):
    src = (EXAMPLES / "JobQueue.lean").read_text()
    src = src.replace("| completed (job : Completed)", "| completed (job : Completed)\n  | cancelled")
    src = src.replace("  toJson\n", '  toJson\n    | .cancelled => Json.str "cancelled"\n')
    build(write(tmp_path, "JobQueue.lean", src))
    result = check_file(Path(shutil.copy(EXAMPLES / "QueueClient.lean", tmp_path)))
    assert result["ran"] and len(result["errors"]) == 1, result
    assert "Missing cases" in result["errors"][0]["message"] and "cancelled" in result["errors"][0]["message"]


def test_resource_cleanup(tmp_path):
    build(Path(shutil.copy(EXAMPLES / "ScopedWriter.lean", tmp_path)))
    assert "cleanup checks passed" in run(Path(shutil.copy(EXAMPLES / "CleanupClient.lean", tmp_path)))


def test_imported_constructors(tmp_path):
    definitions = [sample("UC10", "structure Token"), sample("UC09", "structure ListenConfig"),
                   sample("UC13", "def authenticate")]
    build(write(tmp_path, "Domain.lean", "\n".join(definitions)))
    for code in ('def bad : Token := {value := ""}',
                 'def bad : ListenConfig := {host := "", port := 0}',
                 'def bad : Connection .authenticated := {host := "fake"}'):
        reject(tmp_path, "import Domain\n" + code, "private")
    client = """import Domain
#guard (Token.create "").isNone
#guard ((Token.create "x").map Token.value) == some "x"
#guard (mkListenConfig (port := 0)).isOk == false
#guard (mkListenConfig (port := 65536)).isOk == false
#guard (mkListenConfig (port := 65535)).isOk
#guard (mkListenConfig (host := "")).isOk == false
#guard session "" == none"""
    assert check_file(write(tmp_path, "Client.lean", client))["ok"]


def test_search_and_matrix(tmp_path):
    src = sample("UC24", "def binarySearch") + sample("UC18", "def multiply")
    src += """
#guard (binarySearch #[2, 4, 6, 8, 9] 6).map Fin.val == some 2
#guard (binarySearch #[4] 5).isNone
#guard ((List.finRange 3).all fun col => (List.finRange 2).all fun row =>
  transpose sample col row == sample row col)
"""
    build(write(tmp_path, "Shapes.lean", src))
    reject(tmp_path, "import Shapes\n#check multiply sample sample", "Application type mismatch")


def test_io_boundaries(tmp_path):
    src = sample("UC08", "def processFile") + sample("UC11", "def readConfig")
    src += """
def main : IO Unit := do
  IO.FS.withTempDir fun dir => do
    let file := dir / "input"
    IO.FS.writeFile file "é"
    unless (← processFile file).toOption == some 2 do throw (IO.userError "byte count")
    if (← processFile (dir / "absent")).isOk then throw (IO.userError "missing file")
  match ← (readConfig (throw (IO.userError "offline"))).run with
  | .error (.io detail) => unless detail.contains "offline" do throw (IO.userError detail)
  | _ => throw (IO.userError "missing IO failure")
  match ← (readConfig (pure "")).run with
  | .error .empty => pure ()
  | _ => throw (IO.userError "missing domain failure")
  IO.println "boundaries passed"
"""
    assert "boundaries passed" in run(write(tmp_path, "FileCheck.lean", src))


def test_json_fields_and_binary_codec(tmp_path):
    src = sample("UC19", "inductive Status") + sample("UC19", "def Header.encode")
    src += """
def errorText (j : Lean.Json) := match Lean.fromJson? (α := Status) j with
  | .error msg => msg
  | .ok _ => "accepted"
#guard errorText (.mkObj [("tag", "suspended")]) == "missing field 'reason'"
#guard errorText (.mkObj [("tag", "suspended"), ("reason", Lean.toJson 42)]) == "field 'reason' must be a string"
def keeps (n : UInt32) := match Header.decode (Header.encode ⟨1, n⟩) with
  | .ok h => h.version == 1 && h.length == n
  | .error _ => false
#guard ([0, 1, 255, 256, 65536, 16909060, 4294967295] : List UInt32).all keeps
#guard (Header.decode ⟨#[1, 1, 2, 3]⟩).toOption.isNone
#guard (Header.decode (Header.encode ⟨7, 0⟩)).toOption.isNone
"""
    result = check_file(write(tmp_path, "Codec.lean", src))
    assert result["ok"], result


def test_scoped_instance(tmp_path):
    src = "set_option autoImplicit false\n" + sample("UC10", "scoped instance")
    build(write(tmp_path, "Scoped.lean", src))
    reject(tmp_path, "import Scoped\nopen scoped MyLib\nstructure Fresh where\n  n : Nat\n#synth ToString Fresh",
           "ToString Fresh")


@pytest.mark.parametrize(("source", "reason"), [
    ("theorem falseClaim : False := by sorry", "sorry"),
    ("theorem admitted : False := sorryAx _ false\n#print axioms admitted", "sorryAx"),
    ("#eval (#[] : Array Nat)[0]!", "out of bounds"),
    ("#eval 1 + 1 -- 99", "expected '99'"),
])
def test_real_compiler_rejects_unreliable_examples(tmp_path, source, reason):
    result = check_file(write(tmp_path, "Check.lean", source))
    assert result["ran"] and not result["ok"] and any(reason in item for item in result["checks"])
