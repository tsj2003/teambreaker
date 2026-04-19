# FlagRot Demo Script

## 3-Minute Script

Opening:
"Engineering teams ship fast, but stale feature flags quietly pile up behind them. The result is execution drag: more dead branches, slower onboarding, and more maintenance work every quarter. FlagRot fixes that, and CrustData tells us where it matters most first."

Step 1:
"We start with CrustData, not code search. This ranked target list shows the companies where engineering complexity is likely compounding fastest. We combine company growth, engineering headcount, hiring intensity, and predicted stale-flag pressure into one cleanup priority view."

Step 2:
"I’ll drill into one target. Now we have a company brief powered by CrustData. This gives us the business context behind the cleanup: how large the engineering team is, how fast it’s growing, and what the likely annual execution drag looks like if this debt stays in the codebase."

Step 3:
"From there, FlagRot runs the flag audit. We identify stale feature flags that have been fully rolled out long enough to be considered dead operationally, but still alive in the code."

Step 4:
"Now we fetch the matching source files from GitHub. This is the exact code path where the flag still exists. Instead of asking an engineer to manually unwind the branch logic, FlagRot prepares the cleanup automatically."

Step 5:
"When I execute cleanup, the agent removes the dead conditional path, preserves the always-on path, commits the change on a new branch, and opens a pull request. We also return confidence, deletion stats, and a professional PR summary."

Closing:
"The key point is that this is not just automated GitHub plumbing. CrustData tells us where execution drag is most expensive, and FlagRot converts that insight into a clean engineering action with measurable ROI. This is how fast-growing teams recover velocity before tech debt compounds."

## 60-Second Backup Version

"FlagRot is a CrustData-powered engineering velocity tool. CrustData ranks which fast-growing companies are most likely carrying expensive execution drag, then FlagRot finds stale feature flags, extracts the live GitHub code, removes the dead branches with an LLM, and opens the cleanup PR automatically. The result is a measurable reduction in dead code, maintenance hours, and engineering waste."

## Demo Operator Notes

- Open with the ranked target list. Do not start with code.
- Drill into a company with a strong engineering-growth profile.
- Call out CrustData before every downstream action.
- Keep the audience focused on recovered engineering capacity and annual waste reduction.
- If live integrations are slow, lean on the mock-safe path and keep the story moving.
