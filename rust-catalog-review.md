# Rust skill audit

Release 1.4.0 at `0dd962b`. The audit used the repository toolchain, Rust 1.90.0 with edition 2024, and the dependencies in `Cargo.lock`. It covers the installed skill entry, 45 technique pages, 21 use cases, both overview pages, and the checks that evaluate Rust examples.

## What the compiler checked

I ran the repository snippet verifier on all 68 catalog and use-case files and compared its reports with the Cargo exit codes. I also ran 17 selected examples with assertions, tested individual claims with small Rust programs, and checked the division evaluation against its own reference solution.

| Outcome | Count |
| --- | ---: |
| Rust examples that compiled | 270 |
| Rust examples that failed as intended | 12 |
| Rust examples that failed and were reported as successful | 2 |
| Rust examples marked `ignore` | 6 |
| Compiler diagnostics or runtime output shown in unlabelled blocks | 55 |

All 17 selected examples passed their runtime assertions. All 12 active compile-fail examples are in the technique catalog. The 21 use-case pages have 72 examples that compile and three marked `ignore`. Across the two directories, at least 52 commented statements in 23 files have a second comment that predicts a compiler error. The verifier leaves those statements commented. For example, enabling the `"42".parse()` line produces E0284 on the pinned compiler. The page predicts E0282. [Type inference example](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T04-generics-bounds.md#L165)

## Fix the checks first

1. **A failed Cargo build can pass verification.** Two equality examples use `assert_eq!` with types that lack `Debug`. Both produce E0277. Cargo exits with 101, but the verifier reports `ok`. It drops the diagnostic because the primary span points into the standard library's macro definition. It then checks only its filtered list of errors. Use the Cargo exit code to decide whether compilation succeeded. Follow macro expansion spans to the call site. If Cargo fails without a usable diagnostic, report a tool failure. Add a regression test with `assert_eq!` and a type that implements only `PartialEq`. Add `Debug` to the two examples or use `assert!(left == right)`. [Verifier](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/verify-markdown-snippets/scripts/verify_rust.py#L159) · [ID example](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T20-equality-safety.md#L32) · [Case-insensitive equality](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T20-equality-safety.md#L95)

2. **A compile-fail example can start compiling and still pass.** A `rust,compile_fail` block containing only `fn main() {}` produces `missing_expected_error` and exit status 0. I reproduced this with and without `--match-errors`. Include this status in the verifier's failure conditions. Give the borrow, move, visibility, and typestate use cases short compile-fail blocks with all their setup and the expected diagnostic. Then run `make verify-rust` for Rust content changes and in the release checks. The current release target runs the extractor tests and checks installation. [Exit status](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L624) · [State machine example](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/usecases/UC13-state-machines.md#L59) · [Release target](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/Makefile#L99)

3. **The division evaluation gives full credit for an incorrect result.** The reference solution for total division panics on `safe_div(i32::MIN, -1)` in both debug and optimized builds. It scores 1.0. An empty `pub fn safe_div(_: i32, _: i32) {}` also scores 1.0. The positive probe discards the result, and the negative probe only checks that adding an integer to it fails. Use `a.checked_div(b)` in the reference. Test the actual quotient for `10 / 2` and the absence or error result for both zero and signed overflow. Keep the check that rejects arithmetic on an unhandled result. [Reference solution](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/evals/behavioral/tasks/rust/fixtures/total-safe-div.good.rs#L4) · [Scoring probes](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/evals/behavioral/tasks/rust/total-safe-div.json#L7) · [Rust checked division](https://doc.rust-lang.org/std/primitive.i32.html#method.checked_div)

## Correct the guarantees that guide API design

| Topic | Evidence and correction | Source |
| --- | --- | --- |
| Effects and errors | T12 says callers must handle or propagate errors and async effects. With `#![deny(unused_must_use)]`, `let _ = Err::<(), _>("ignored")` and `drop(work())` for an async function both compile. An ordinary `fn work() -> ()` can write to stdout without an authority parameter. Explain what `Result` and `Future` expose in a signature. Label purity and capability injection as design rules. UC11 already explains that a caller can discard the wrapper. | [T12](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T12-effect-tracking.md#L19) · [Skill entry](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/SKILL.md#L62) · [UC11](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/usecases/UC11-effect-tracking.md#L5) · [Rust lint rules](https://doc.rust-lang.org/reference/attributes/diagnostics.html#the-must_use-attribute) |
| Resource and task lifetime | T10 promises exactly one cleanup. A safe `mem::forget` probe left a destructor counter at zero for the forgotten value. UC21 discards the `JoinHandle` from `thread::spawn`. A worker waiting on a channel finished after the helper returned. Describe normal scope-exit destruction and its limits. Show a caller who joins the worker or a scoped thread that finishes before the scope returns. | [T10](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T10-ownership-moves.md#L13) · [UC21](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/usecases/UC21-concurrency.md#L17) · [Destructor guarantees](https://doc.rust-lang.org/std/mem/fn.forget.html) · [Thread handle](https://doc.rust-lang.org/std/thread/struct.JoinHandle.html) |
| Validated values and proof tokens | T26 labels `PosU32(0)` a compile error in the scope that defines it. It compiles there. An external caller gets E0603. T58 attributes the proof to the marker constructor. A caller can construct `PhantomData<Verified>` even if the field of `Verified` is private. The example's private `Email<S>` fields and restricted constructors protect the API. Test the public API from another module. | [T26](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T26-refinement-types.md#L34) · [T58](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T58-witness-evidence.md#L9) · [Rust visibility](https://doc.rust-lang.org/reference/visibility-and-privacy.html) · [PhantomData](https://doc.rust-lang.org/std/marker/struct.PhantomData.html) |

## Other confirmed corrections

| Page | What to change |
| --- | --- |
| [T13, null safety](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T13-null-safety.md#L7) | Limit the non-null guarantee to references. Safe code can construct a null raw pointer with `std::ptr::null::<u8>()`. Explain the runtime check in `Option::unwrap`. [Rust raw pointers](https://doc.rust-lang.org/std/ptr/fn.null.html) |
| [T23, type aliases](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T23-type-aliases.md#L17) | Limit interchangeability to type positions. Given `struct Meters(u32);` and `type Distance = Meters;`, `Distance(1)` produces E0423. [Rust type aliases](https://doc.rust-lang.org/reference/items/type-aliases.html) |
| [T24, smart pointers](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T24-smart-pointers.md#L60) | Passing an owned `Box<String>` to a function that accepts `&str` produces E0308. Borrow the box at the call site. The next paragraph also says `Cell::take` works for any type. It requires `T: Default`, and the probe without that bound produces E0599. [Cell::take](https://doc.rust-lang.org/std/cell/struct.Cell.html#method.take) |
| [T25, orphan rules](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T25-coherence-orphan.md#L258) | For a local `MyWrapper`, the printed `impl<T> From<T> for MyWrapper` triggers E0119 because it overlaps the standard identity conversion. `impl<T> From<MyWrapper> for T` demonstrates the intended E0210. The summary also omits the valid case of a local trait argument, such as `impl From<Local> for Vec<u8>`. [Rust coherence rules](https://doc.rust-lang.org/reference/items/implementations.html#trait-implementation-coherence) |
| [T53, associated types](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T53-path-dependent-types.md#L15) | Identify the full trait implementation. One struct can implement `Pick<u8>` and `Pick<u16>`, with a different associated output for each. Both implementations compiled together. |
| [T55, Tower retry](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T55-monad-transformers.md#L15) | Tower 0.5.3 accepts a request type without `Clone`. I compiled a retry service with a policy whose `clone_request` returns `None`. The service and the policy must implement `Clone`. The policy decides whether it can produce another request. [Tower policy](https://docs.rs/tower/0.5.3/tower/retry/trait.Policy.html) |
| [T56, async trait objects](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T56-tagless-final.md#L55) | The documented `trait-variant` expansion adds `Send` to the returned `impl Future`. Using that trait through `dyn` produces E0038 on Rust 1.90. The same test compiled with `async-trait`. Show an erased future or the existing `async-trait` example for dynamic dispatch. [Generated trait](https://docs.rs/trait-variant/latest/trait_variant/) · [Async trait type erasure](https://docs.rs/async-trait/) |
| [T60, affine ownership](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T60-linear-affine.md#L49) | The page denies selective field moves and then teaches partial moves four paragraphs later. Moving a `String` field out of a struct without a `Drop` implementation still allowed a read of its separate `u32` field. Limit the ownership rule to the moved value. |
| [T61, recursive types](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T61-recursive-types.md#L7) | Rust supports dynamically sized types such as slices. A recursive struct can also borrow its next node. A stack-based list with `Option<&'a Link<'a>>` compiled and ran. Teach indirection as the requirement for a recursive field that would otherwise have infinite size. [Rust dynamically sized types](https://doc.rust-lang.org/reference/dynamically-sized-types.html) |

## Coverage and navigation

- **Make existing pages easy to find.** The skill entry references all 45 techniques and 11 of the 21 use cases. The use-case overview lists 14. The README already indexes all 21. Link to that index from the skill entry. I counted 30 links in 13 catalog pages where the displayed use-case ID differs from the target filename. For example, T01 labels the ownership page UC-02, but its ID is UC20. Another 65 links across the 21 use-case pages sit inside backticks and render as code. Check displayed IDs as well as paths. [Skill entry](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/SKILL.md#L137) · [Complete index](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/README.md#part-ii-use-case-index) · [Overview](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/usecases/00-overview.md#L25) · [Mismatched ID](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T01-algebraic-data-types.md#L311) · [Example of links inside backticks](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/usecases/UC01-invalid-states.md#L7)
- **Add pinning and async task lifetime.** The catalog mentions `Pin` in receiver lists, but gives no worked `Unpin` or `pin!` example. On Rust 1.90, `Pin::new(&mut future)` on an async block gave E0277. `std::pin::pin!(future)` compiled. Pair this with one task example that observes completion and cancellation. The skill entry already names Tokio's `JoinSet`. [Future::poll](https://doc.rust-lang.org/std/future/trait.Future.html#tymethod.poll) · [Rust pinning](https://doc.rust-lang.org/std/pin/) · [JoinSet shutdown](https://docs.rs/tokio/latest/tokio/task/struct.JoinSet.html#method.shutdown)
- **Cover Rust 2024 lifetime capture.** The guide covers lifetime elision and trait objects. It lacks an example of `use<>` on a returned `impl Trait`. An iterator factory accepting `&mut Vec<u8>` and returning an owned range kept the borrow active at its caller. Adding `+ use<>` allowed the caller to mutate the vector before consuming the iterator. This gives agents a concrete fix for E0499 when the result is independent of the input. [Lifetime entry](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T48-lifetimes.md#L44) · [Rust Edition Guide](https://doc.rust-lang.org/edition-guide/rust-2024/rpit-lifetime-capture.html)
- **Carry validation through Serde.** T26 mentions the constructor requirement, but the serialization use case gives no worked example. A derived `Deserialize` for a private-field positive-integer wrapper accepted JSON `0`. The same test with `#[serde(try_from = "u32")]` and a validating `TryFrom` rejected it. The timestamp example also accepts the JSON strings `"7"`, `"7ms"`, and `"7msms"`. Specify the intended wire format and test it. [T26](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/catalog/T26-refinement-types.md#L75) · [UC19](https://github.com/jpablo/vibe-types/blob/0dd962bd7595bb6ae9e5b5633885d85c9b984ccb/plugin/skills/rust/usecases/UC19-serialization.md#L73) · [Serde container attributes](https://serde.rs/container-attrs.html#try_from)

## Reproduce the first three findings

Run these commands from the repository root at commit `0dd962b`. The per-file commands write to a temporary directory. The full catalog check is `make verify-rust`.

```sh
audit_dir=$(mktemp -d)
verifier=plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py
python3 "$verifier" plugin/skills/rust/catalog/T20-equality-safety.md --out "$audit_dir"
python3 - "$audit_dir" <<'PY'
import json
import sys
from pathlib import Path

report = Path(sys.argv[1]) / "T20-equality-safety.report.json"
for snippet in json.loads(report.read_text())["snippets"]:
    result = snippet.get("rustc", {})
    if snippet["status"] == "ok" and result.get("exit_code") != 0:
        print(snippet["line"], snippet["status"], result["exit_code"])
PY
```

The audited version prints `21 ok 101` and `82 ok 101`. The line numbers point to the opening code fences.

```sh
printf '%s\n' '```rust,compile_fail' 'fn main() {}' '```' > "$audit_dir/should-fail.md"
python3 "$verifier" "$audit_dir/should-fail.md" --out "$audit_dir"
echo "$?"
```

The summary reports one missing expected error. The process exits with 0.

```sh
task=evals/behavioral/tasks/rust/total-safe-div.json
fixture=evals/behavioral/tasks/rust/fixtures/total-safe-div.good.rs
printf '%s\n' 'pub fn safe_div(_: i32, _: i32) {}' > "$audit_dir/empty.rs"
python3 evals/behavioral/score.py "$task" --solution "$audit_dir/empty.rs"
cat "$fixture" > "$audit_dir/division.rs"
printf '%s\n' 'fn main() { let _ = safe_div(i32::MIN, -1); }' >> "$audit_dir/division.rs"
rustc +1.90.0 --edition=2024 -O "$audit_dir/division.rs" -o "$audit_dir/division"
"$audit_dir/division"
```

The scorer gives the empty function 1.0. The executable built from the reference fixture panics with `attempt to divide with overflow`.

## Reproduce the navigation counts

```python
from pathlib import Path
import re

root = Path("plugin/skills/rust")
cases = sorted((root / "usecases").glob("UC*.md"))
for path in (root / "SKILL.md", root / "usecases/00-overview.md", root / "README.md"):
    contents = path.read_text()
    print(path.name, sum(page.name in contents for page in cases), "of", len(cases))

links = re.compile(r"\[(?:->|→)\s*UC-?(\d+)\]\((?:[^)]*/)?UC(\d+)-[^)]+\)")
mismatches = []
for page in sorted((root / "catalog").glob("*.md")):
    for line, text in enumerate(page.read_text().splitlines(), 1):
        for label, target in links.findall(text):
            if label != target:
                mismatches.append((page.name, line, label, target))
print(len(mismatches), "mismatched labels in", len({row[0] for row in mismatches}), "files")
quoted_link = re.compile(r"`\[[^\]]+\]\([^)]+\)`")
print(sum(len(quoted_link.findall(page.read_text())) for page in cases), "links in code spans")
```
