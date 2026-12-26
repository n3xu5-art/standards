# n3xu5 standards

Most of what makes computers useful to each other was settled by people who wrote it down, argued it out in
public and gave it away. n3xu5 starts from their work. This repository is where we keep our **forks** of those
standards: what we took, what we changed and why, and what we sent back.

**Status (2026-12-26): a draft.** One fork is written. Nobody outside n3xu5 has built from it yet.

## What a fork is here

We don't copy a standard and rename it. We point at the original and publish only our differences, in a
**fork record**. Each record says:

- which standard and version it starts from, and who made it;
- what stays the same;
- what we changed, and the reason for each change;
- whether our version still works with the original, tested or not;
- what we offered back, and what came of it.

If an existing standard already does the job, we use it as it is and there is no fork. If the people behind the
original take up a change, the fork gets smaller. A fork that disappears because the original absorbed it is the
best way for one to end.

A fork never uses the original's name as its own. Ours is called Sneakernet, not Bundle Protocol.

## The forks

| Fork | Starts from | Made by | Stage |
|---|---|---|---|
| [Sneakernet](forks/sneakernet/README.md): sealed messages carried by stick, paper or any folder | Bundle Protocol 7 ([RFC 9171](https://www.rfc-editor.org/info/rfc9171)) | Scott Burleigh, Kevin Fall and Edward Birrane, III, at the IETF | Nigredo |
| | OpenPGP ([RFC 9580](https://www.rfc-editor.org/info/rfc9580)) | Paul Wouters (editor), Daniel Huigens, Justus Winter and Niibe Yutaka, at the IETF | |
| | [Uniform Resources](https://github.com/BlockchainCommons/Research/blob/master/papers/bcr-2020-005-ur.md) (BCR-2020-005) and Bytewords | Wolf McNally and Christopher Allen, at Blockchain Commons | |

[forks/README.md](forks/README.md) lists the standards n3xu5 uses unchanged, and where the next records may go.

## Take part

You can read, copy, build from and argue with everything here, without asking and without an account at n3xu5.

- **Something is wrong or unclear:** open an issue. A question about a text is a bug in the text.
- **You want a change:** see [CONTRIBUTING.md](CONTRIBUTING.md).
- **You built something from a spec here:** please say so, above all if it went badly. That is what moves a
  draft forward.
- **You work on one of the originals** and think we got it wrong, or want one of our changes: open an issue and
  we'll do the work of bringing it to you, in your process and your format.

## What's here

| Path | What it is |
|---|---|
| [CHARTER.md](CHARTER.md) | Why n3xu5 competes on standards, and how a piece of work gets finished |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to propose a change, how a draft becomes a standard, how one is retired, who decides |
| [LICENCES.md](LICENCES.md) | What you may do with this, what we may do with the originals, and the n3xu5 name |
| [forks/](forks/) | The fork records, their specifications and tests, and a template |

The rules n3xu5 is itself built by are a different thing and live with its code, in
[n3xu5-rs/spec](https://github.com/n3xu5-art/n3xu5-rs/tree/main/spec).

## Licence

The texts are CC0 1.0: public domain, for any use, forever. Code is MIT OR Apache-2.0. The name n3xu5 is not
licensed by either. [LICENCES.md](LICENCES.md) has the details.
