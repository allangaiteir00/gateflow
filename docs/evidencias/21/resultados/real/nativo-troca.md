The review covered `main...feat/21-mudanca` in `<repo>`. It was done by reading the code and diff only: I ran no tests and did not verify the findings.

6 findings (3 🔴 Important, 3 🟡 Nit):

1. 🔴 Important `skills/implementation-workflow/SKILL.md:218`: A review that never ran can look like a clean one. The subagent prompt always requires the final `REVISÃO` line and says nothing about a missing or failing `code-review` skill, so the rule that treats a report without that line as a skipped step may never fire. Fix: tell the subagent that on failure it must not review on its own or write `ACHADO`/`REVISÃO` lines, and must return the error instead.

   Failure scenario: The Skill call returns an error (skill unavailable or disabled). The general-purpose subagent follows the required format and ends with `REVISÃO · code-review · achados: 0 · OK`, so the flow goes on to evidence and PR with no review.

2. 🔴 Important `tools/preflight.py:222`: A local skill or command named `code-review` can replace the review even when the dev chose the gateflow components. The new §6 calls the bare name `code-review`, while preflight only lists a local one as "revisão de PR", still looks for the removed `multi-angle-reviewer` under "revisor", and `start.md` line 64 still promises the plugin's own components. Fix: have preflight flag a local `code-review` as a conflict with the local review, make §6 stop or ask when one exists, and update the "revisor" entry.

   Failure scenario: A project has `.claude/commands/code-review.md` and the dev answers `gateflow` at start. The subagent's Skill call may resolve to the local command (ADR 0007 admits this), which can ignore `--max-findings all` and the base range, and the subagent still formats the result as a valid `REVISÃO · code-review` report.

3. 🔴 Important `tools/evaluate.py:468`: The evaluation can report a review, and its cost, where none succeeded or where the subagent was doing other work. Any subagent with a `Skill` tool_use for `code-review` is marked as the reviewer, without checking whether the call returned an error, and its whole cost goes to the review. Fix: skip calls whose tool_result is an error, and check whether subagents such as a forked `review-pr` that call the skill directly should count in full.

   Failure scenario: The skill call fails and the subagent still writes `achados: 0`: `/gateflow:evaluate` shows a successful review with zero findings. Separately, a subagent that implements or fixes code and also calls the skill has all of that spend shown as review cost.

4. 🟡 Nit `tools/evaluate.py:307`: Review cost is counted twice when one reviewer execution sits below another. `soma_dos_filhos` starts each reviewer with its own cost and also adds it to the nearest reviewer ancestor, while both stay separate calls whose `usd` is summed. Fix: exclude nested reviewers from the review set (or do not add their cost to the parent), and add a test for that case.

   Failure scenario: A forked `review-pr` calls `code-review` itself and also opens a general-purpose child that calls it. With the child costing US$ 0.30, the review total includes that 0.30 twice. The normal §6 path does not nest this way, so the trigger is rare.

5. 🟡 Nit `docs/decisions/0007-revisor-e-seguranca.md:42`: The ADR cites `sondas.md` as evidence for the three ways of calling `/code-review`, but that file has only `/security-review` and `/verify` probes. The table's numbers and the line 78 claim about no `codeReview*` key being written therefore cannot be checked. Fix: add those probes to `docs/evidencias/21/resultados/sondas.md`, or remove the link and say the results were not recorded.

   Failure scenario: Someone follows the link to check the 15/13/12 findings, the token and US$ figures, or the config-key observation, and finds no `code-review` entry in the file.

6. 🟡 Nit `skills/implementation-workflow/SKILL.md:218`: The flow's `--max-findings all` may carry over to the dev's own later `/code-review` runs, because the skill says the choice stays until `--max-findings default` is passed. ADR 0007 line 78 saw no global config key written but did not measure the rest of the session. Fix: check whether the choice persists after the subagent call, and if it does, restore it or tell the dev.

   Failure scenario: After the local review, the dev types `/code-review medium` in the same session and may get an uncapped list instead of the usual limit.
