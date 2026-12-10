namespace ScopedWriter

-- Register cleanup only after acquisition succeeds.
def withResource (acquire : IO ρ) (release : ρ → IO Unit) (use : ρ → IO α) : IO α := do
  let resource ← acquire
  try use resource
  finally release resource

-- Give the callback a write operation for one file. The owner removes the
-- directory and its contents when the callback returns or throws.
def withScratchWriter (use : (String → IO Unit) → IO α) : IO α :=
  withResource IO.FS.createTempDir IO.FS.removeDirAll fun dir =>
    use (IO.FS.writeFile (dir / "message"))

end ScopedWriter
