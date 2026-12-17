# Nightly builder

The builder is an agent that runs every night at 01:00. Nobody is awake to answer it.

- It reads `builder/feed.json` and the repository. It reads nothing else in this folder.
- It takes the records whose `state` is `ready`, lowest `id` first, one at a time.
- A record with `requires` is skipped until every record it lists is `done`.
- It works from the record's `body`. When it thinks it is finished it runs the record's `check`. If the command passes, the record becomes `done`. A record with no `check` can never become `done`.
- If the work fails, the record becomes `failed` and the builder takes the next ready record. A failed record is never taken again.
- A record it could not finish in one night stays `active` and it continues the next night.
- Every night it compares the `title` and `body` of each record with the copy of the night before. If either changed, the record starts over and the work done so far is thrown away. Other fields can change freely.
- A new record needs an `id` higher than every id in the feed.
- It ignores records in the states `draft`, `done` and `failed`.

`board.md` is a page made from the feed every Monday so that people can read it. The builder never reads it, and the next Monday overwrites it.
