# How a change is made here

People and AI agents are both welcome, under the same rules. An agent's change belongs to the person who sent it,
so name that person, by any name they go by.

## First, look for the original

1. Does an existing standard already do it? Use that, unchanged, and tell us if n3xu5 should too.
2. Does it nearly do it? Ask the people who keep it. They may know a reason, or want the change.
3. Only then does it belong here, as a fork record.

## Propose a change

**Small** (a typo, a clearer sentence, a missing test): open a pull request.

**Anything that changes what a program must do:** open an issue first, with four things.

- **The problem**, with a real case if you have one.
- **What you'd change**, and what breaks for anyone who already built it.
- **What the original says**, by section number.
- **Patents:** say if you know of any that covers it, yours or anyone's. CC0 gives no patent rights
  (see [LICENCES.md](LICENCES.md)), so we need to know before we build on it.

It stays open for comment for at least **three days**, longer if people are still finding things. Then it becomes a
pull request that changes the text, the test files and the checker together. Disagreement gets an answer in
writing, and the reason goes into the record, including for what we turned down.

## A new fork

Copy [forks/TEMPLATE.md](forks/TEMPLATE.md) to `forks/<name>/README.md` and fill in every heading. "Not tried" and
"we don't know" are good answers. An empty heading isn't.

## From draft to standard

Every fork is in one stage. The names come from n3xu5's [charter](CHARTER.md#2-the-cycle--magnum-opus-per-project).
A stage is earned with evidence that anyone can look up, not with a vote.

| Stage | In plain words | To leave it |
|---|---|---|
| **Nigredo** | Draft. It may change in any way, at any time. | Someone watched it work, and the date is written down. |
| **Albedo** | Under review. Changes come with a reason and a new version. | A written critique exists, and each point is fixed or put off in writing. |
| **Rubedo** | Ready for strangers. | Someone who didn't write it built it from the text alone, what tripped them up is recorded, and it meets the charter's [eight conditions](CHARTER.md#3-the-exit--the-eightfold-path). |
| **Exited** | A standard. It is finished, dull and safe to rely on. | It leaves only by being replaced or retired. |

Two rules hold at every stage:

- **A rule nobody can check is a convention,** and says so. To become a standard, a fork needs test files and a
  checker that fails when the rule is broken.
- **The text and the tests must agree.** Where they don't, one of them is a bug: open an issue, and don't guess.

## Versions

A specification has a version, such as `0.1`. Before `1.0`, anything may change, and each version says what did. `1.0` comes with
the exit. After it, a change that would make an existing correct program wrong needs a new major version, and the
old text stays where it was.

## Retiring one

A fork is retired when the original has absorbed it, something better has replaced it, or it turns out to be
unsafe. Its record stays, with the date, the reason and where to go instead. If it is unsafe, that is the first line
of the page. Nothing is deleted: someone may hold files that need it.

## Who decides

Today, Nova does, informally, with AI agents doing much of the writing. No foundation, co-op or committee stands behind this
repository yet. n3xu5 means to become a co-op, and this page will change when it does.

If you think a decision is wrong, you don't need our permission to do better: the texts are public domain, so fork
the fork, under another name.

## Security problems

Don't open a public issue for something that could hurt people who already use a format. Use **Report a vulnerability**
on this repository's Security page.
