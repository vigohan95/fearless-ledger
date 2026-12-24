# IntelliJ Inspect Run #1 — Summary

- Tool: IntelliJ IDEA 2026.3.2 `inspect.sh` under Xvfb, project SDK JBR-25
  (registered in IDE jdk.table.xml; `.idea/misc.xml` aligned to `jbr-25`).
- Scope: whole project (engine, web, data, docs, evidence scripts).
- Exit code: 0. Raw XML results in this directory.

## Findings (93 problems, 0 errors)

| Inspection | Count | Assessment |
|---|---|---|
| CssUnusedSymbol | 49 | Selectors applied by JS-generated DOM (chip, side-blue/red, role-*) — static-analysis false positives; classes are set at runtime in web/app.js. |
| JSUnresolvedReference | 13 | Cross-file globals resolved at build time when engine.js + aggregates are embedded into the single-file web/index.html. |
| CssInvalidHtmlTagReference | 5 | `width` selector fragments from generated HTML content; benign. |
| CssInvalidPseudoSelector | 5 | `wp` pseudo-selector fragments from generated content; benign. |
| HtmlUnknownAttribute | 5 | Minor; no functional impact. |
| GrazieStyle | 5 | Prose style notes in docs. |
| GrazieInspection | 3 | Spelling notes in docs. |
| HtmlFormInputWithoutLabel | 3 | Accessibility nit; inputs have adjacent visible labels. |
| JSUnusedLocalSymbols | 5 | Minor dead locals; harmless. |

No errors, no unresolved engine logic. Engine tests (40) and Python↔JS
parity pass independently. This run completes the IntelliJ evidence pair
(format + inspect) for the JetBrains toolchain story.
