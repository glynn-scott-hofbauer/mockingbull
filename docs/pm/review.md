Review Mockingbull PR [PR URL] for task [ID] against https://github.com/glynn-scott-hofbauer/mockingbull main. Read the task brief pasted below, README.md and CLAUDE.md. Use a separate clean checkout. Fetch origin and inspect the current PR head, its merge base, the full diff and the state of checks. Report whether the head contains the latest origin/main. Review only. Return findings to the owner in this session.

Trace one successful input and one failure through the changed code. Look for regressions, missing tests, broken assumptions across domains, unexpected model spending and any path from experiments into paper trading. For experiments, check whether the variants saw the intended evidence and whether scoring leaks answers into agent inputs. Check compatibility with previous run records where relevant.

Run applicable offline tests. For API or frontend changes, rebuild in the review checkout and flag generated files that differ from the committed output. Keep private data out of the report. Identify actionable findings by severity with file, line, impact and reproduction. Distinguish verified results from checks you could not run.

End with PR URL, reviewed head SHA, merge recommendation, remaining risks and one question the owner should be able to answer about the design. The owner performs the merge on GitHub.

Task brief follows.
