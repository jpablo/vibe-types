import JobQueue

open JobQueue

def describe (incoming : Incoming) : String :=
  match incoming with
  | .queued job => toString job.start
  | .completed job => toString job

private def checkValue (text : String) (expected : Incoming) (formatted : String) : IO Unit := do
  let decoded ← IO.ofExcept (decode text)
  if decoded ≠ expected then throw (IO.userError "Decoded fields differ")
  if describe decoded ≠ formatted then throw (IO.userError "Formatted output differs")
  let wire := encode decoded
  let back ← IO.ofExcept (decode wire)
  if back ≠ expected then throw (IO.userError "Round trip changed a field")
  IO.println formatted
  IO.println s!"Round trip passed for {wire}"

private def checkError (text expected : String) : IO Unit := do
  match decode text with
  | .error msg =>
    if msg = expected then IO.println msg else throw (IO.userError s!"Unexpected error. {msg}")
  | .ok _ => throw (IO.userError s!"Accepted invalid input {text}")

def main : IO Unit := do
  checkValue
    "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":[\"fetch\",\"compile\"]}"
    (.queued ⟨"J7", ⟨["fetch", "compile"], by decide⟩⟩)
    "J7 started fetch (1 remaining)"
  checkValue
    "{\"state\":\"completed\",\"id\":\"J8\",\"result\":\"saved\"}"
    (.completed ⟨"J8", "saved"⟩)
    "J8 completed with result saved"
  checkValue
    "{\"state\":\"queued\",\"id\":\"J9\",\"steps\":[\"say \\\"hello\\\"\\nthen stop\"]}"
    (.queued ⟨"J9", ⟨["say \"hello\"\nthen stop"], by decide⟩⟩)
    "J9 started say \"hello\"\nthen stop (0 remaining)"
  checkError "[]" "The job must be an object"
  checkError "{}" "Missing field 'state'"
  checkError "{\"state\":1}" "Field 'state' must be a string"
  checkError "{\"state\":\"late\"}" "Unknown state 'late'. Expected 'queued' or 'completed'"
  checkError "{\"state\":\"queued\",\"steps\":[]}" "Missing field 'id'"
  checkError "{\"state\":\"queued\",\"id\":\"J7\"}" "Missing field 'steps'"
  checkError "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":false}" "Field 'steps' must be an array"
  checkError "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":[]}" "Field 'steps' must contain at least one step"
  checkError "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":[\"fetch\",3]}" "Field 'steps[1]' must be a string"
  checkError "{\"state\":\"completed\",\"id\":\"J8\"}" "Missing field 'result'"
  checkError "{\"state\":\"completed\",\"id\":\"J8\",\"result\":42}" "Field 'result' must be a string"
  match decode "{" with
  | .error msg =>
    if msg.startsWith "Invalid JSON." then IO.println msg
    else throw (IO.userError s!"Missing syntax error detail. {msg}")
  | .ok _ => throw (IO.userError "Accepted malformed JSON")
