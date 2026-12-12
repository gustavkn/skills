---
name: delegate-implementation
description: Guide for splitting work between models - the session's own model (Fable) keeps architecture, planning, design, hard debugging and review, and hands implementation that a design already specifies to an Opus subagent to save tokens. This skill should be used whenever a session is about to write code for a task whose choices are already settled - an issue with a design doc or acceptance criteria, a step of a plan just agreed, a design that just came out of a brainstorm - and whenever the user says "let Opus implement it", "delegate the implementation", "hand this off" or similar.
license: MIT
---

# Delegate implementation

The expensive model is for the parts where a wrong choice is costly: architecture, design,
planning, debugging with an unknown cause, and judging the result. Typing out code that a design
already determines is not one of those parts. Hand that to an Opus subagent, then review what
comes back.

This applies when the session runs on Fable. A session already running on Opus or smaller just
implements directly.

## 1. Decide what to hand off

Hand a task to Opus when all of these hold:

- **Specified.** A design doc, acceptance criteria or an agreed plan settles the choices that
  matter: behaviour, data shapes, where the code lives, edge cases. What is left is naming and
  local structure.
- **Bounded.** It is clear which part of the codebase it touches and when it is finished.
- **Checkable.** A build and tests (existing, or ones the task includes) show whether it worked.

Keep the task on the session's own model when:

- the design is missing or has holes that the implementation would have to fill by choosing
- it turns on a domain rule the design does not settle (accounting, legal, security, billing)
- it is a bug whose cause is unknown; find the cause first, then the fix may be delegable
- it changes a stored format, a public contract, or something many parts depend on, and the
  consequences are not mapped yet
- it is small enough that writing the brief costs more than doing it (roughly: under ~30 lines
  in one or two files)

If a task is mostly specified but has one or two open choices, make those choices first, write
them down in the brief, and then hand it off. Closing the gaps is the session's job; that is what
it is being paid for.

Split a large specified task into pieces that can each be built and tested alone. Pieces that do
not touch the same files can run at the same time.

## 2. Write the brief

The subagent starts with nothing but the brief. It has not read the conversation, the issue or
the design. Point at files instead of retyping them. A brief contains:

1. **Goal** in one or two sentences, in product terms, and the issue number.
2. **Read first:** the design doc (path and the sections that apply), the repo's `CLAUDE.md`,
   and the existing code to follow as a pattern (`path:line`).
3. **What to build:** the files to change or add, the behaviour, the acceptance criteria copied
   from the issue.
4. **Decisions already made**, including the ones that look arbitrary, so they are not reopened.
5. **Out of scope:** what not to touch. Unrelated problems are reported, not fixed.
6. **How to check:** the exact build and test commands, and that both must pass before
   reporting.
7. **When the spec runs out:** stop and report the question with the options seen. Do not pick
   an answer to a design question, do not weaken or skip a test to get green, do not push or
   open a pull request. Do not commit either, except in a worktree (section 3), where the work
   ends as one local commit on the worktree's branch.
8. **Report format:** what changed per file, the test command output (pass and fail counts),
   every deviation from the brief, and open questions.

If the brief cannot be written clearly, the task is not specified yet. Go back to step 1.

## 3. Spawn

Use the Agent tool with `model: "opus"` and the default general-purpose agent type. Do not use a
fork: a fork always runs on the parent's model, which defeats the purpose.

- One task in the current working tree: spawn it and wait.
- Several independent tasks: spawn them in one message so they run concurrently, each with
  `isolation: "worktree"` so they do not edit the same checkout. A worktree only holds committed
  state, so commit the session's own work first, name the branch and commit to start from in
  the brief, and have the subagent check it is on that commit before it begins. Each subagent
  finishes with one local commit on its worktree branch and reports the branch name.
- While a subagent implements, do not implement the same thing in parallel. Use the time for
  work that needs the bigger model: the next design question, the review plan, the PR text.

In a cloud session, a whole issue that is ready (design doc or acceptance criteria present) can
instead go to its own session created with `model: "opus"`. Check open PRs and branches for the
issue first. Tell that session to stop at a draft pull request without a review verdict and to
report back; then do section 4 on that pull request from here. The review does not move to the
cheaper model.

## 4. Take the work back

The subagent's report is a claim, not a result.

1. Read the diff itself, not the summary. Check it against the design and the acceptance
   criteria. For worktree tasks, read each branch's commit.
2. Bring worktree work into the session's branch (cherry-pick or merge each worktree commit),
   so there is one tree holding everything.
3. Run the build and the tests on that combined tree.
4. Answer open questions. A design question gets decided here, then sent back to the same
   subagent with SendMessage so it keeps its context. Small corrections are quicker to make
   directly.
5. Commit, push and open the draft pull request from the main session, following the `git`
   skill and the repo's rules.
6. Run the `code-review` skill on that pull request as for any other change.

Take the task back and finish it on the session's own model when the subagent has failed the
same check twice, or when the work shows the task needed design choices after all. In the second
case, also fix the design doc so the hole is closed.

## 5. Report

In the report to the user, say under Details which parts were delegated, and if a task was taken
back, why. A design that keeps producing take-backs is a signal the designs are too thin, and
the user wants to know.
