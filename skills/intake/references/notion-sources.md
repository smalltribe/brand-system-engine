# Fetching the call material from Notion

The URL handed to the skill is usually the project page, not the transcript. The transcript is a child page or a row in a meeting-notes database. Follow links **one level** from the given page; do not crawl further.

## Procedure

1. Fetch the given URL with the Notion tool (`notion-fetch` in Claude Code; the platform's Notion integration otherwise). Fetch every URL given in the prompt, not only the first.
2. Read the whole page. Transcripts run to thousands of lines; if the tool returns the page in parts, fetch the parts until the end rather than working from the opening.
3. If the page contains no call material — only a project overview, links and properties — look one level down, in this order:
   - a child page whose title names the call: "Discovery", "Kickoff", "Erstgespräch", "Call", "Notes", "Transcript", "Meeting notes", or a date;
   - a linked row in a "Meeting notes" database (query it with the platform's Notion query tool when the link points at a database rather than a page);
   - an inline link in the body that points at another Notion page.
   Fetch the best match, and a second one when two pages clearly cover the same call (agenda plus transcript).
4. Note the page title, URL and the call date from the page properties. These go into the `Sources:` line of the briefing, and the URL into `project.json` → `links.notion` (the page that was given, not the child).

## What to take

- Transcript or notes: everything, including the client's own phrasing — the verbatim quotes come from here.
- Page properties: attendees, date, related client page. Attendees supply `client.contacts`, `client.signoff` and the protocol entry's `people` when roles are stated.
- Comments on the page: treat as studio additions, at the same precedence as `01-discovery/call/comments.md`.
- Attachments and images: note that they exist in the `Sources:` line; do not try to transcribe them.

## What to skip

Scheduling back-and-forth, recording notices, automatic AI summaries that contradict the transcript (the transcript wins), and anything from a different client's page reached by a stray link.

## When Notion is unavailable

If the Notion tool is not connected, the page is not shared with the integration, or the fetch fails, do not retry in a loop and do not ask a question. Fall back to the files in `01-discovery/call/` and to whatever the prompt contains, note the failed URL in the briefing's `Sources:` line as `_[not fetched: <url>]_`, and add one line to `TODO.md` under Open questions. The run still produces a briefing from whatever else exists.

## Traceability

Write the raw fetched call material to `01-discovery/call/discovery-call.md` verbatim, before normalising. Where that file already exists with different content, write to `01-discovery/call/discovery-call-notion.md` instead. Head the file with the source URL and the fetch date as a single italic line, so a later reader knows where it came from.
