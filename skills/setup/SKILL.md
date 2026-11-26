---
name: setup
description: Set up Brainbreak or change Brainbreak interests. Use for “brainbreak setup”, “brainbreak interests”, or requests to choose or change Brainbreak topics.
---

Set up Brainbreak directly through its Python CLI. This skill works without prompt hooks; do not ask the user to enable hooks or edit files to choose interests.

The CLI is at `../../brainbreak.py` relative to this skill directory. Resolve that path from this SKILL.md's actual location and invoke it with `python3` using its absolute path. Preserve the host's environment so CLI and hooks use the same local data when provided.

If the user already chose interests, save them immediately. Otherwise ask one question: “What are you interested in? Coding, Design, Science, Math, or Everything. Pick one or more.” Accept plain-language replies and multiple selections; map Everything to all four presets. If the request is ambiguous or names unsupported topics, explain the four choices and ask which they want. Do not silently substitute a topic.

Save using `python3 <absolute-path-to-brainbreak.py> interests design science`, replacing the final arguments with the selected lowercase preset names. Never interpolate arbitrary user text into a shell command.

The command saves preferences and returns confirmation plus a first recommendation. Show the saved interests, the recommendation as a clickable title with its format and approximate length, and “Finished? Just say ‘I’m done’.” Include the returned change-interests hint once. Do not repeat these instructions or expose internal IDs. Report success only after the command succeeds. If the queue is finished, show that result instead of inventing a recommendation.

Keep nickname and weekly updates optional and out of initial setup. If explicitly requested, use `setup --nickname <name>`, `setup --feeds`, or `setup --no-feeds`. Existing preferences remain in effect unless the user requests a change. Weekly updates are off by default.

If Python is missing or the command fails, explain the actual error in plain language and offer a concrete next step. Do not silently fall back to hooks or claim preferences were saved.
