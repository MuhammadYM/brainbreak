---
name: complete
description: Mark a Brainbreak recommendation finished when the user says “I’m done”, “finished”, or asks to complete it. Use only when the conversation clearly refers to a Brainbreak article or video, or the user explicitly mentions Brainbreak completion; ordinary coding-task completion is outside this skill.
---

Record completion directly through the Python CLI; hooks are not required.

Resolve `../../brainbreak.py` from this SKILL.md's actual directory to an absolute path. Preserve the host environment so recommendations and completions use the same local data when provided.

When the user says they finished the Brainbreak recommendation most recently shown in this conversation, run `python3 <absolute-path-to-brainbreak.py> done --url <that-recommendation-url>`. Use its exact displayed URL as a safely quoted argument. The user never needs an ID. If they explicitly identify a different displayed recommendation, use that recommendation's URL instead.

If the conversation does not identify a single recommendation, run `python3 <absolute-path-to-brainbreak.py> current`. This is read-only and returns JSON for the latest recommendation, including its title, URL, and completion timestamp, or null. Ask “Did you finish [title]?” before recording it; another chat may have shown that recommendation. If no recommendation is available, ask which Brainbreak article or video they finished. Do not interpret an unrelated “I’m done” about coding as Brainbreak completion.

After successful completion, show the finished title and this week's total from the command output. For an already completed recommendation, report that it was already counted. Do not mark an older unfinished item, show a new recommendation automatically, or expose IDs. Offer more content only if the user asks.

On failure, explain the actual error without claiming the recommendation was recorded.
