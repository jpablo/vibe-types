namespace ScopedWriter

-- Register cleanup only after acquisition succeeds. Run `release` after `use`
-- returns or throws. When both throw, the error keeps both messages.
def withResource (acquire : IO ρ) (release : ρ → IO Unit) (use : ρ → IO α) : IO α := do
  let resource ← acquire
  let used ← (use resource).toBaseIO
  let released ← (release resource).toBaseIO
  match used, released with
  | .ok value, .ok ()  => pure value
  | .ok _, .error r    => throw r
  | .error u, .ok ()   => throw u
  | .error u, .error r => throw (IO.userError s!"{u}; release also failed: {r}")

-- Give the callback a write operation for one file. The owner removes the
-- directory and its contents when the callback returns or throws.
def withScratchWriter (use : (String → IO Unit) → IO α) : IO α :=
  withResource IO.FS.createTempDir IO.FS.removeDirAll fun dir =>
    use (IO.FS.writeFile (dir / "message"))

end ScopedWriter
