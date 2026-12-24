# GitHub push manifest — vigohan95/fearless-ledger

Push channel: GitHub connector `push-files` (UTF-8 text only), after
the repo is created via browser Google login. All files below are
text. Excluded by `.gitignore`: `__pycache__/`, Junie raw captures
(`evidence/*/raw-session.bin`, `screen-*.txt`, `status.txt`,
`auth-url.txt`, `code.txt`), `.idea/workspace.xml`, `.idea/tasks.xml`.
Also excluded manually: `evidence/inspect-01/.descriptions.xml`
(IntelliJ-generated generic inspection docs, ~MBs of boilerplate).

Secret scan (2026-12-20): no literal credentials in the tree.
`evidence/junie_task.py` builds JVM proxy options from the runtime
proxy URL; it contains no values.

## Files (repo-relative)

```
.editorconfig
.gitignore
.idea/.gitignore
.idea/codeStyles/Project.xml
.idea/codeStyles/codeStyleConfig.xml
.idea/misc.xml
.idea/modules.xml
README.md
data/aggregates.json
data/build_data.py
data/validate_aggregates.py
docs/MODEL.md
docs/PLAN.md
docs/PUSH-MANIFEST.md
docs/DEVPOST-CHECKLIST.md
docs/SUBMISSION.md
docs/VIDEO-SCRIPT.md
engine/bench.js
engine/engine.js
engine/engine.py
engine/test_engine.py
engine/test_parity.py
evidence/inspect-01/CssInvalidHtmlTagReference.xml
evidence/inspect-01/CssInvalidPseudoSelector.xml
evidence/inspect-01/CssUnusedSymbol.xml
evidence/inspect-01/GrazieInspection.xml
evidence/inspect-01/GrazieStyle.xml
evidence/inspect-01/HtmlFormInputWithoutLabel.xml
evidence/inspect-01/HtmlUnknownAttribute.xml
evidence/inspect-01/JSUnresolvedReference.xml
evidence/inspect-01/JSUnusedLocalSymbols.xml
evidence/inspect-01/SUMMARY.md
evidence/junie-run-01/TASK.md
evidence/junie-run-01/SESSION-SUMMARY.md
evidence/junie-run-02/TASK.md
evidence/junie-run-02/SESSION-SUMMARY.md
evidence/junie-run-03/TASK.md
evidence/junie-run-03/SESSION-SUMMARY.md
evidence/junie-run-04/TASK.md
evidence/junie-run-04/SESSION-SUMMARY.md
evidence/junie_task.py
evidence/run_all_junie.sh
fearless-ledger.iml
web/app.js
web/build_web.py
web/index.html
web/smoke_test.js
web/style.css
video/build_video.py
video/shots/README.md
```

Binary assets (screenshots, narration MP3s, final MP4) cannot go
through the UTF-8 push channel; the MP4 is uploaded to YouTube and
linked from Devpost, screenshots double as Devpost gallery images.

After each Junie run, add its retained session summary (sanitized:
no proxy material, no auth URLs) as
`evidence/junie-run-0N/SESSION-SUMMARY.md` before pushing.
