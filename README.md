# Route-Based Development

You define the destination and the route. Someone else travels it without you.

A planner (you and an agent) agrees where the work must arrive and which way it goes. A walker then
carries it through: an agent, a loop, a harness, a person or a team. What to do with each rock on the
way is the walker's.

This repository holds one agent skill, `route`, and the exam used to test it.

## The skill

[skills/route/SKILL.md](skills/route/SKILL.md) is 11 lines. It asks the planner for seven things:

- **Destination.** What must become true, what must stay true, how to tell, what stays outside.
- **Walker.** How the actual walker receives, selects, resumes and verifies work.
- **What exists.** Work backwards from the destination; add only what is missing.
- **Stretches.** Each one has an outcome, limits, reachable inputs and a check. The method stays open.
- **Decisions.** The owner's open choices come back to the owner, with consequences and a recommendation.
- **Rehearsal.** Travel the route without yourself and repair the gaps.
- **Start.** Put the work where the walker will take it, in a state that does not start it.

It names no product, tracker, language or file format. The route lands wherever the walker reads:
a text file, issues in a tracker, cards on a board, a queue.

## Install

For Claude Code:

```sh
git clone https://github.com/jeancarlo-javier/route-based-development
cp -r route-based-development/skills/route ~/.claude/skills/route
```

Then ask for it in your own words ("prepare this so it can go through without me") or type `/route`.
Any agent that reads `SKILL.md` skills can use the same folder. The text also works pasted into a prompt.

## You do not need a harness

A walker is anything that can take one stretch, do it, and run its check. Some that most people
already have:

- **A fresh agent session per stretch.** Keep the route in one file and start each session with:
  "Take the next stretch in `route.md` whose dependencies are done, do it, run its check, and mark it done."
- **A subagent** of the session that planned the route.
- **A scheduled or looping agent** that picks up the next ready stretch on each run.
- **A coding agent that works from issues**, with one issue per stretch.
- **A person or a team.**

A harness that runs tasks unattended is the walker this was first written for, but the skill does not
depend on one.

## When not to use it

A single self-contained task needs no route. Neither does work you will do yourself. The skill says
so, and one exam case checks that it stays out of the way.

## What was measured

The exam has three development cases and one reserved case, frozen before the first run. Each case is
a small fictional workplace with a walker that reads its work from a file. Exact validators simulate
what the walker would pick up; a judge model scores the rest against written anchors. Scores are 0 to
10. A critical failure means the answer broke something that must not break.

Workers ran at low effort: Claude Haiku 5.5, GPT-6 Luna, Claude Sonnet 5.5 and Claude Opus 5.5. The
judge was Claude Opus 5.5 at medium effort.

| Run | Arm | Mean | Haiku | Luna | Sonnet | Opus | Critical failures |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Development, 1 run | no skill | 7.79 | 8.83 | 4.67 | 9.17 | 8.50 | 2 |
| Development, 1 run | earlier draft | 8.58 | 9.17 | 6.33 | 9.50 | 9.33 | 2 |
| Development, small models, 3 runs | no skill | 6.94 | 9.17 | 4.72 | | | 5 |
| Development, small models, 3 runs | final text | 7.31 | 9.06 | 5.56 | | | 5 |
| Reserved case, 1 run | no skill | 8.62 | | | | | 1 |
| Reserved case, 1 run | final text | 9.38 | | | | | 0 |

The earlier draft is the final text without one sentence of the Start line.

What this shows, and what it does not:

- The skill helps the stronger model most (about one point for Opus) and the weakest one a little,
  with noise. Haiku and Sonnet already score high without it.
- **No version met the frozen acceptance bar on the development cases** (mean 8.0, a floor per model,
  no critical failure). Every critical failure there came from Luna at low effort, which often
  reported the work as done without changing any file. It does the same without the skill.
- The reserved-case result for the final text is a second look: an earlier draft had already been run
  on that case (7.25), so it is not a clean confirmation.
- One run per model is a small sample.
- The final text was not re-run on Sonnet and Opus over the development cases.
- The judge is from the same model family as three of the four workers.
- No walker here had network access or a remote tracker.
- **No route made with this skill has yet been travelled end to end by an unattended walker.** The
  exam scores the route, not the software that comes out of it.

## The exam

[exam/](exam/) holds the manifests, the fixtures, the validators with their tests, and the variants
that were compared. `python3 -m unittest test_check.py` inside that folder runs the validator tests.

The manifests follow the format of a private evaluation tool that is not published here, so they are
a record of what was run, not a one-command reproduction. Their adapter path was shortened for
publication.

## Related ideas

The idea is not new. It sits close to Shape Up (fixed appetite and boundaries, the team decides how),
to planner and worker splits in long-running coding agents, and to spec-driven development. The
difference in emphasis: a route fixes the destination and its check, not the detail, and it is
written for a walker who cannot ask the planner.
