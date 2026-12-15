# {{PROJECT}}: how to prompt with this kit

For everyone who briefs an AI agent (Claude, Codex, Cursor, ChatGPT) on {{PROJECT}} work.

## Set up once

- **Claude Code / Cursor / Codex:** put the `{{SLUG}}-brand-kit` folder into your project, or copy `skill/{{SLUG}}-brand/` into `~/.claude/skills/`.
- **Chat tools:** attach `README.md` plus the files it names for your task. You do not need every file every time.

## Brief like this

1. Start with: "Read `README.md` in the {{PROJECT}} brand kit and follow its routing."
2. Say what you need, for whom, and where it will appear: fill in `brief-template.md`. A good agent asks when a line is missing; answer rather than letting it guess.
3. Ask for the sources: "List which kit files and rules you used, and what the kit did not answer."

Examples:

- "Read the brand kit README. Write a launch email for [feature] to existing customers, 120 words."
- "Read the brand kit README. Build a pricing section as HTML using `tokens/tokens.css`. No raw colours or sizes."
- "Read the brand kit README. Review this page against `brand/visual/checklist.md` and list every rule it breaks."

## When the result is off

- It broke a rule that is in the kit: point the agent at the file and rule, and ask again.
- The kit had no rule for it: that is a gap in the kit, not your prompt. Send the question to smalltribe; the answer goes into the kit so nobody has to ask twice.
- Never fix a file inside the kit yourself. The kit is generated; the next version would overwrite the fix.
