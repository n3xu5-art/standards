# Sneakernet: a fork of Bundle Protocol 7 and OpenPGP

**Stage:** Nigredo. **Version:** 0.2 (2026-12-26). **Specification:** [SPEC.md](SPEC.md).
**Tests:** `python3 check.py` runs them, and `python3 check.py <file>` judges a bundle, a card or a folder of yours. It needs Python 3.9 and nothing else, and GnuPG for one test.

Sneakernet carries sealed messages and files when there is no network, or none you would trust with them: on a stick handed across a
table, on printed paper, in a shared folder. Whoever carries one learns almost nothing: not who wrote it, not who it is for, not what it is.

It isn't a new invention, and most of it isn't ours. It is a strict way of using two IETF standards together, plus two small optional blocks.

## Where it starts

| Original | Version | Made by | What we use it for |
|---|---|---|---|
| [Bundle Protocol Version 7](https://www.rfc-editor.org/info/rfc9171) | RFC 9171, January 2022 | Scott Burleigh, Kevin Fall and Edward Birrane, III, in the IETF's work on delay-tolerant networking | The bundle: what travels |
| [OpenPGP](https://www.rfc-editor.org/info/rfc9580) | RFC 9580, July 2024 | Paul Wouters (editor), Daniel Huigens, Justus Winter and Niibe Yutaka, at the IETF, on decades of work by others | The envelope: who can read it, and who signed it |
| [Uniform Resources](https://github.com/BlockchainCommons/Research/blob/master/papers/bcr-2020-005-ur.md) and Bytewords | BCR-2020-005 revision of August 2023, BCR-2020-012 | Wolf McNally and Christopher Allen, at Blockchain Commons | Moving a bundle by QR code, paper or typing |

Also owed: CBOR (RFC 8949), Base32 (RFC 4648) and X25519 (RFC 7748). Briar and Signal showed that people will compare a short number
when they meet. LXMF showed messages on paper. NNCP showed that a plain folder is enough. Hashcash is the idea behind postage. The code stands on
`bp7` by the dtn7 project and on rPGP.

## Why not the originals as they are

Bundle Protocol says who sent a bundle and where it goes, in the open, because a network needs that. Someone carrying a stranger's stick
shouldn't. OpenPGP hides what a message says, but its size and the number of its recipients still show. Neither says what to leave out
when the carrier is a person who may be made to hand the stick over. That is all this fork adds.

## What stays the same

Every Sneakernet bundle is meant to be a valid RFC 9171 bundle, and every envelope a valid OpenPGP message. We defined no cipher, no signature
and no container of our own.

## What we changed

| # | The original | Here | Why | Kind |
|---|---|---|---|---|
| 1 | A bundle may name its source and ask for reports (RFC 9171 §4.3.1) | Source and report-to are always the null endpoint, and no reports | A carrier mustn't learn who sent it | Narrower |
| 2 | The destination is any endpoint | A random mailbox, different for each contact, or one shared address for everyone | Two bundles for one person can't be linked | Narrower |
| 3 | The creation time is exact | Midnight UTC of that day, or no date | The exact time says too much | Narrower |
| 4 | Bundles may be split up | Never | A part of a message is a second format to attack | Narrower |
| 5 | Many encodings of the same bundle are valid | Exactly one is | Nothing can hide in the choices, and a file can be named by its hash | Narrower |
| 6 | Readers handle blocks they don't know as the block's flags say | From a network, nearly as the flags say (row 11). From a stick, folder or paper, a reader refuses the whole bundle | Bytes from a stranger's stick are the danger | **Different** |
| 7 | Block types 192 to 255 are for private use (§4.3.2) | 231 is postage, 232 is a delivery tag, both optional | A shared drop needs a way to survive junk and to let go of what was delivered | Added |
| 8 | An OpenPGP message shows a packet for each recipient | Always nine, the spare ones for throwaway keys, and no key IDs | The number of recipients doesn't show | Narrower |
| 9 | Many kinds of key | Curve25519 only | So that all nine packets look alike | Narrower |
| 10 | Message size follows the content | Padded to one of 25 sizes | The size says less | Added, inside the message |
| 11 | What nodes write on a bundle (hop count, age, blocks of their own) stays with it | A program that takes a bundle from a node undoes all of it first ([SPEC.md](SPEC.md#18-across-a-bundle-protocol-network)) | Whoever finds the stick it goes on to mustn't learn where it has been | Added, after the trip |

## Does it still work with the originals?

| Direction | Answer | Tested? |
|---|---|---|
| GnuPG opens our envelopes | Yes, given the recipient's key. It shows our inner map as it stands, padding too. | Yes, with GnuPG 2.4.4 and 2.4.8. The newer one sometimes needs to be told which key to use ([SPEC.md](SPEC.md#31-private-the-usual-kind)) |
| We open what GnuPG writes | Yes, if it holds our inner map | Yes, the same |
| A Bundle Protocol node reads our bundles | Yes | With `bp7`, the library we use, and with [dtn7-go](https://github.com/dtn7/dtn7-go), which shares no code with it |
| A Bundle Protocol node passes ours on, and our reader still takes it | Yes, since 0.2, through the step in change 11. What comes out is the sender's file, to the byte | In part. Through two dtn7-go nodes in a row: yes. They add a block naming themselves and reorder the others, but they count no hops and raise no age, so **those two are tested only with changes made by hand** and with `bp7` |
| We read bundles other programs make | No, on purpose, unless they follow this specification | Yes |

Crossing a network costs two things. The hop count and the age start over each time, because keeping them would tell whoever finds a stick how far a bundle has come, so a program that feeds a network has to
remember what it has already sent there. And a network sees more than a person with a stick does: who handed the bundle over, and when.

## Offered back

| What | Where | What came of it |
|---|---|---|
| `bp7` moved off an unmaintained CBOR library | [dtn7/bp7-rs #22](https://github.com/dtn7/bp7-rs/pull/22) | Waiting for release when last recorded |
| Sealing and opening for OpenPGP, from this code | [storytold/craft-libs #9882](https://github.com/storytold/craft-libs/pull/9882) and [#10933](https://github.com/storytold/craft-libs/pull/10933) | Waiting for review when last recorded |
| The format itself | Nowhere yet. The IETF's delay-tolerant networking group is the place to ask, starting with changes 6, 7 and 11 | Not asked |

## What is settled, what may change, what nobody has tried

- **Settled, as far as a draft can be:** the bundle without the optional blocks, the folder, the private envelope, the contact card and the safety number.
  n3xu5's drop has taken bundles in this form since 2026-12-23.
- **May change:** crossing a network (new in 0.2), postage, the delivery tag, and public and circle envelopes. The last three were written on 2026-12-23, and n3xu5's own server doesn't accept them yet.
- **Will change:** the keys aren't safe against a future quantum computer. An optional kind that is will need its own version.
- **Nobody has tried:** building a reader from this text alone, radio, or a node that counts hops or ages other than one of our own making.
- **We think this fails:** NASA's [ION](https://github.com/nasa-jpl/ION-DTN) keeps a bundle's sequence number in 32 bits, going by its source, and ours has 64. A bundle through ION may come out as a different one, with another
  name and with its postage worth nothing, though the message inside would still open. Not tried yet.

## How this text was tested

On 2026-12-26, `check.py` was written from the specification and compared with n3xu5's code at `424e995`:

- 57 bundles and 16 cards, most of them broken in one way each. Both gave the same answer to every one.
- 17 private envelopes sealed with GnuPG, 15 of them wrong inside. n3xu5's code answered each as the text says.
- 6,000 bundles and 2,500 cards damaged at random. Both accepted and refused the same bundles, though not always for the same reason. `check.py` let through 108 cards
  that n3xu5's code refused, because it doesn't check the signatures on a card's key.
- One envelope sealed by n3xu5's code. GnuPG and `check.py` read it.

That found two places where the first draft of this text was wrong, and the hole above. It isn't an independent test, because the same author wrote the text and the checker and had seen the code.
The public and circle rules, the folder and the QR part have no comparison yet.

For 0.2, on the same day, `check.py` and n3xu5's code were compared on crossing a network:

- 37 bundles as nodes might hand them over: 35 made by hand from RFC 9171, and 2 that dtn7-go really did. Both gave the same answer to every one, and the sender's bytes back for the good ones.
- 60,000 of those damaged at random. For 40, n3xu5's code took a bundle that `check.py` refused, because its library reads past some badly written hop counts and stray CBOR tags. They came out as clean
  bundles, with nothing of the damage in them. In every other case both took it or both refused it.
- 1,024 trips of up to 16 hops with random blocks added, by n3xu5's code alone. Each gave back the sender's bytes.

And a real trip. 10 bundles went into one dtn7-go node, on to a second, and out again, over TCP on one computer with no network. It was done with dtn7-go's release v0.10.2 and with its main branch at `49d9221`.
Three were written by the code n3xu5's drop has run since 2026-12-23, two by `sn`, one held the largest message there can be (15 MiB), and four had postage and a tag. All 20 came out of the second node, a stick's reader refused every one as
it was, and undoing the network's changes gave back the sender's bytes each time. `sn` then opened the two that were for it.

On the first try the main branch refused the first bundle with postage and a tag, and closed the connection, because it reads block type 192 as one of its own. Ours had that number in 0.1.

Files made by 0.1 are read as before: the reader for sticks, folders and paper didn't change.

## Who uses it

[`sn`](https://github.com/n3xu5-art/sneakernet), a command-line program, and n3xu5's online drop, which checks bundles with the same code and can't open them.
That is one implementation used twice, not two.

## History

- **0.2, 2026-12-26:** a bundle can cross an ordinary Bundle Protocol network (change 11, SPEC.md section 1.8, `tests/crossed.json`). 0.1 refused every bundle a node had counted a hop on.
  No file on a stick changes. Postage and the delivery tag, which no program had written yet, move from block types 192 and 193 to 231 and 232, because dtn7-go and ION use the old numbers.
- **0.1, 2026-12-26:** first written as a fork record and a specification apart from the code, from the
  [Sneakernet repository's own text](https://github.com/n3xu5-art/sneakernet/blob/424e995/SPEC.md) at `424e995`.
