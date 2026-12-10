import Lean.Data.Json

namespace JobQueue

open Lean

abbrev Steps := { xs : List String // xs ≠ [] }

structure Queued where
  id : String
  steps : Steps
  deriving DecidableEq

structure Completed where
  id : String
  result : String
  deriving DecidableEq

inductive Incoming where
  | queued (job : Queued)
  | completed (job : Completed)
  deriving DecidableEq

structure Running where
  private mk ::
  id : String
  currentStep : String
  remainingSteps : List String

def Queued.start (job : Queued) : Running :=
  match job.steps.val, job.steps.property with
  | head :: tail, _ => ⟨job.id, head, tail⟩

instance : ToString Running where
  toString job := s!"{job.id} started {job.currentStep} ({job.remainingSteps.length} remaining)"

instance : ToString Completed where
  toString job := s!"{job.id} completed with result {job.result}"

private def required (obj : Json) (field : String) : Except String Json :=
  (obj.getObjVal? field).mapError fun _ => s!"Missing field '{field}'"

private def readString (value : Json) (field : String) : Except String String :=
  value.getStr?.mapError fun _ => s!"Field '{field}' must be a string"

private def stringField (obj : Json) (field : String) : Except String String := do
  readString (← required obj field) field

private def readSteps (obj : Json) : Except String Steps := do
  let raw ← required obj "steps"
  let items ← raw.getArr?.mapError fun _ => "Field 'steps' must be an array"
  let steps ← items.toList.zipIdx.mapM fun (item, i) => readString item s!"steps[{i}]"
  match steps with
  | [] => throw "Field 'steps' must contain at least one step"
  | head :: tail => return ⟨head :: tail, by simp⟩

instance : FromJson Incoming where
  fromJson? obj := do
    let _ ← obj.getObj?.mapError fun _ => "The job must be an object"
    let state ← stringField obj "state"
    match state with
    | "queued" => return .queued ⟨← stringField obj "id", ← readSteps obj⟩
    | "completed" => return .completed ⟨← stringField obj "id", ← stringField obj "result"⟩
    | other => throw s!"Unknown state '{other}'. Expected 'queued' or 'completed'"

instance : ToJson Incoming where
  toJson
    | .queued job => Json.mkObj [("state", "queued"), ("id", toJson job.id), ("steps", toJson job.steps.val)]
    | .completed job => Json.mkObj [("state", "completed"), ("id", toJson job.id), ("result", toJson job.result)]

def decode (source : String) : Except String Incoming := do
  let value ← (Json.parse source).mapError fun e => s!"Invalid JSON. {e}"
  fromJson? value

def encode (job : Incoming) : String := (toJson job).compress

end JobQueue
