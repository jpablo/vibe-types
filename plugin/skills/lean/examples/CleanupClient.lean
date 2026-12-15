import ScopedWriter
open ScopedWriter

def checkCleanup (failDuringUse : Bool) : IO Unit := do
  let count ← IO.mkRef 0
  let acquired ← IO.mkRef (none : Option System.FilePath)
  let acquire := do
    let path ← IO.FS.createTempDir
    acquired.set (some path)
    pure path
  let release := fun path => do
    count.modify (· + 1)
    IO.FS.removeDirAll path
  let result ← (withResource acquire release fun path => do
    let file := path / "message"
    IO.FS.writeFile file "ready"
    unless (← IO.FS.readFile file) == "ready" do throw (IO.userError "file unavailable")
    if failDuringUse then throw (IO.userError "after acquisition")
    pure 17).toBaseIO
  let some path ← acquired.get | throw (IO.userError "missing directory")
  unless (← count.get) == 1 && !(← path.pathExists) do throw (IO.userError "cleanup failed")
  match result, failDuringUse with
  | .ok 17, false => pure ()
  | .error (.userError "after acquisition"), true => pure ()
  | _, _ => throw (IO.userError "unexpected callback result")

-- A failed release is an outcome too. Check it with and without a failed use.
def checkReleaseFailure (failDuringUse : Bool) : IO Unit := do
  let result ← (withResource (pure ()) (fun _ => throw (IO.userError "release stopped")) fun _ => do
    if failDuringUse then throw (IO.userError "use stopped")
    pure 17).toBaseIO
  match result, failDuringUse with
  | .error (.userError "release stopped"), false => pure ()
  | .error (.userError "use stopped; release also failed: release stopped"), true => pure ()
  | _, _ => throw (IO.userError "lost release error")

def main : IO Unit := do
  checkCleanup false
  checkCleanup true
  checkReleaseFailure false
  checkReleaseFailure true
  let released ← IO.mkRef false
  let result ← (withResource (throw (IO.userError "acquire") : IO Unit)
    (fun _ => released.set true) (fun _ => pure ())).toBaseIO
  unless result.isOk == false && !(← released.get) do throw (IO.userError "released without acquisition")
  withScratchWriter fun write => write "done"
  let failed ← (withScratchWriter fun write => do
    write "first"
    throw (IO.userError "write stopped") : IO Unit).toBaseIO
  match failed with
  | .error (.userError "write stopped") => IO.println "cleanup checks passed"
  | _ => throw (IO.userError "lost callback error")
