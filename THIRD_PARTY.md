# Third-party code

## lexifina/lean-us-law logic kernel

- Upstream: https://github.com/lexifina/lean-us-law, commit `07d1dc154aefdea4e156a0fdb794ed8ac71d43cc`, directory `Logic/Kernel/`.
- License: CC0-1.0 (public domain dedication).
- Vendored under `SlLaw/Logic/Kernel/`, namespace `Logic` unchanged.

Edits to the upstream text: (1) a one-line provenance comment prepended; (2) `import Logic.Kernel.X` rewritten to `import SlLaw.Logic.Kernel.X`. No 4.35 to 4.36 fixes were needed; the build only emits upstream linter warnings (unused variables, deprecated `if_pos`). `Sound` compiles cleanly and is kept.

| File | Upstream git blob sha |
|---|---|
| SlLaw/Logic/Kernel/Law.lean | 22a9c79f381c4bec879db00cd78444429e1cca63 |
| SlLaw/Logic/Kernel/Norm.lean | 90400b46499f337893e0903946bd4c37eed826f5 |
| SlLaw/Logic/Kernel/Comply.lean | 7f5d1d6525b2dd453c632a8d04519e9bbe4fd145 |
| SlLaw/Logic/Kernel/Search.lean | 41d839a797f62119037e05733b74e438fde34b49 |
| SlLaw/Logic/Kernel/Measure.lean | 91a032a67977cd47ed3f09cb7112532788b63584 |
| SlLaw/Logic/Kernel/Grid.lean | fc7829596c15e59d6d50eb5ddc06b7abca9e68e2 |
| SlLaw/Logic/Kernel/Resolution.lean | 44444cc9df2359f2fc7f353d95bd4ad2d531fcb2 |
| SlLaw/Logic/Kernel/Sound.lean | 034ee6534b7e03f1c7bcc172db475d9c96456d25 |
