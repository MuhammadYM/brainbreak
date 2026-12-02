<p align="center">
  <img src="assets/brainbreak-banner.png" alt="Brainbreak banner: dotted ASCII-style brain on a dark navy background" width="100%">
</p>

# Brainbreak

Get a short article or video while Claude Code or Codex works. Pick your interests once, then use your reading queue during coding breaks.

## Install

You need Python 3.9 or later and access to this private GitHub repo. Run the command for your agent in a terminal.

**Claude Code**

```sh
claude plugin install brainbreak --marketplace MuhammadYM/brainbreak
```

**Codex**

```sh
codex plugin marketplace add MuhammadYM/brainbreak && codex plugin add brainbreak@brainbreak
```

## Start using Brainbreak

Open a new session and say **“set up Brainbreak”** (or invoke the `setup` skill). Choose **Coding, Design, Science, Math**, or **Everything**. Pick more than one if you like.

Brainbreak saves your choices and shows your first recommendation immediately. No file editing or hook setup required. Nickname and weekly public-feed updates are optional; updates start off.

## Change your interests

Say **“change my Brainbreak interests”**, or **“brainbreak interests”**. You can also give your choices directly: **“Brainbreak interests: design and science”**.

The setup skill runs Brainbreak directly, even when prompt hooks are disabled. With hooks enabled, setup requests pass through to the skill. Hooks are only needed for automatic recommendations during coding; in the Codex CLI, review and trust those hooks with `/hooks` if you want automatic cards.

If setup reports an error, follow the displayed next step; a failed save should never look like a successful setup. If a newly installed skill isn't available, start a new session.

For optional settings, ask to change your Brainbreak nickname or enable weekly updates. Advanced users can still edit `~/.config/brainbreak/interests.txt`, one preset per line; chat changes update that same file automatically.

## Finish a recommendation

After a Brainbreak article or video, just say **“I’m done”** or **“finished”** in the same chat. Brainbreak records that recommendation and shows this week's total. You don't need to copy an ID or remember a command. Saying it again never counts twice or finishes another recommendation.

The completion skill works without hooks. If the chat doesn't identify which recommendation you finished, Brainbreak asks before recording it. It leaves unrelated coding-task completion alone. To get another recommendation afterward, ask for one.

| Type in chat | What it does |
| --- | --- |
| `brainbreak --help` | Show all commands. |
| `brainbreak interests` | Choose or change your interests through the setup skill. |
| `brainbreak setup` | Choose your interests and get a first recommendation. |
| “I’m done” after a recommendation | Mark it finished and show your weekly total. |
| `brainbreak done` | Mark the latest recommendation finished. |
| `brainbreak leaderboard` | See your weekly progress and estimated scroll time replaced. |

Brainbreak stores your settings and progress on your device. If you enable weekly updates, Brainbreak checks public feeds in the background. It uses the cached queue during coding prompts.

<details>
<summary>Install from a local checkout or ZIP</summary>

Open a terminal in the Brainbreak folder. Run `python3 install.py claude` or `python3 install.py codex` to install and choose your interests in the terminal. Add `--defaults` to skip the questions. Then open a new agent session.

If Codex already has Brainbreak from GitHub, use `python3 install.py codex --replace-marketplace` to switch Brainbreak to this local checkout. This replaces the Brainbreak marketplace source, not your saved interests or progress. Other marketplaces stay unchanged. Local installs use this checkout instead of GitHub updates.

To try a card without installing the plugin, run `python3 brainbreak.py next` in the same folder.

</details>

## Development checks

Run `python3 -m unittest discover -s tests -v`. Tests isolate preferences and queues in temporary directories and make no network requests.

### Try the chat flow

To test a local checkout in Claude Code without changing its marketplace, run this from the Brainbreak directory:

```sh
claude --plugin-dir .
```

For Codex, install the local checkout with `python3 install.py codex` and open a new session. If an existing GitHub marketplace conflicts, use the `--replace-marketplace` option described above.

In a fresh chat:

1. Say “Set up Brainbreak”, then choose “Design and science”. Expect saved interests and a recommendation.
2. Say “I’m done”. Expect that recommendation's title and this week's total.
3. Say “I’m done” again. The total must stay unchanged.
4. Say “Change my Brainbreak interests to math”. Expect a math recommendation.

This manual test uses your normal Brainbreak settings and progress. Automated tests and an isolated Codex installation have passed; Claude's conversational flow still needs manual verification.
