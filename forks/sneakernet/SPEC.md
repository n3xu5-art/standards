# Sneakernet 0.2

A draft. [README.md](README.md) says what is settled and what isn't. This text holds only what a program needs beyond the originals: read it
beside RFC 9171 (Bundle Protocol 7) and RFC 9580 (OpenPGP). [check.py](check.py) judges a file by these rules, and
[tests/](tests/) holds an example of each. `||` joins bytes, `0x00` is one zero byte, and numbers inside hashes are big-endian.

**Must** is meant exactly. A reader that finds a broken *must* refuses the whole thing, and never shows any part of it. The names in `code` are the reasons a
refusal gives, and the test files use them. If several apply, any of them is right.

## 1. The bundle

### 1.1 Layout

One RFC 9171 bundle, in an indefinite-length CBOR array, with these blocks in this order. No others are allowed (`OtherBlock`).

| Block | Type, number | Content |
|---|---|---|
| Primary | | See 1.2 |
| Bundle Age | 7, 3 | Only when the creation time is 0. The CBOR integer 0 |
| Hop Count | 10, 2 | The CBOR array `[16, 0]` |
| Postage | 231, 4 | Optional. 8 raw bytes (1.5) |
| Delivery tag | 232, 5 | Optional. 16 raw bytes (1.6) |
| Payload | 1, 1 | Last. An envelope (section 3) |

Every block after the primary has flags 0 and no CRC. Types 231 and 232 are from the range RFC 9171 leaves for private use, where nothing stops another program from picking the same. Those two are clear of the ones
we know of: dtn7-go uses 192 to 195, and ION 192 to 197. A block of any other type in that range is somebody else's.

**An age or a hop count above 0 is refused** (`NotCanonical`; `HopsExceeded` over 16), because sticks, folders and paper don't touch a bundle. A Bundle Protocol network does, and
section 1.8 is how to read what comes out of one.

### 1.2 The primary block

| Field | Value | Otherwise |
|---|---|---|
| Version | 7 | `Malformed` |
| Flags | Exactly `0x04`, must not be fragmented | `IsFragment`, `MayFragment`, `StatusReportRequested`, `UnexpectedFlags` |
| CRC | CRC-32C, and right | `NoPrimaryCrc`, `PrimaryCrcWrong` |
| Destination | `dtn://sn/` and a mailbox, or `dtn://sn/~drop` | `BadDestination` |
| Source, report-to | `dtn:none` | `HasSource`, `HasReportTo` |
| Creation time | Midnight UTC in milliseconds since 2000-01-01, or 0 | `CreatedNotOnDay`; `NoAge` or `AgeWithDate` if the age block doesn't match |
| Sequence number | 32 random bits. A reader takes any number of up to 64 bits, which is what writers made until 0.2 | |
| Lifetime | Milliseconds, at most 31,536,000,000 (365 days). 30 days unless someone chooses | `LifetimeTooLong` |

A **mailbox** is 16 bytes in lowercase Base32 (RFC 4648) with no padding: 26 letters, the last one's two spare bits zero. `~drop` is for bundles that name no mailbox:
every reader tries them.

To prove later that a mailbox is theirs, a person can make it from a **mailbox key**: 32 random bytes, kept secret. The mailbox is the first 16 bytes of
`SHA-256("sneakernet mailbox key v1" || 0x00 || key)`. A key is written `snkey:` and 52 Base32 letters.

### 1.3 Size

A reader must compare the size with its limit before it reads anything (`TooBig`): 16 MiB for folders and networks, 64 KiB for radio, QR and paper.

### 1.4 One way to write it

A bundle has exactly one valid spelling: shortest CBOR lengths, blocks as above, nothing left over. The simplest check is to write the bundle again and compare
(`NotCanonical`). Bytes that aren't a bundle, or follow its end, are `NotABundle`. Anything else that RFC 9171 forbids is `Malformed`. A missing or repeated block has a name of
its own: `NoHopCount`, `ManyHopCounts`, `HopLimit`, `HopsExceeded`, `ManyAges`, `NoPayload`, `ManyPayloads`, `PayloadNotLast`, `ManyPostages`, `ManyTags`.

### 1.5 Postage (may change)

Proof of work, so that a full drop can keep the bundles someone paid for.

```
stamped = SHA-256("sneakernet postage v1" || 0x00
                  || length of the mailbox text (8 bytes) || mailbox text ("~drop" for the drop)
                  || creation time (8 bytes) || sequence number (8 bytes) || lifetime (8 bytes)
                  || 0x01 || delivery tag    (or 0x00 alone if there is none)
                  || SHA-256(payload))
worth   = the number of leading zero bits of SHA-256(stamped || the 8 bytes of the postage block)
```

A postage block that isn't 8 bytes, or is worth 0 bits, is refused (`BadPostage`).

### 1.6 Delivery tag (may change)

Lets everyone holding a delivered bundle drop it. The sender picks 32 random bytes, `r`, and puts them inside the envelope. The tag is the first 16 bytes of
`SHA-256("sneakernet delivery tag v1" || 0x00 || r)` (`BadTag` if it isn't 16 bytes). The recipient's program publishes `r` later, at another drop, and anyone who sees it can match it. Use a new `r`
each time, and only in a private envelope to one other person. Someone who watches the drop where `r` appears learns that the recipient came by, so people must be able to turn tags off.

### 1.7 What a carrier sees

The size, the day or nothing, the lifetime, the mailbox or `~drop`, and the two optional blocks.

### 1.8 Across a Bundle Protocol network

Any node may be handed a bundle as it is, and pass it on as RFC 9171 says. The nodes then count hops, raise the age and add blocks of their own (§4.4, §5.4). A program that takes a whole bundle from a node must
undo that before anything else sees it:

1. Compare the size with the limit (`TooBig`).
2. Check that the array and the primary block are byte for byte as 1.2 and 1.4 have them, since no node may change them (RFC 9171 §4.3.1): `NotCanonical`, `PrimaryCrcWrong`, or a reason from 1.2.
3. Check the checksum of every other block that has one, CRC-16 or CRC-32C (`Malformed`).
4. Drop, without reading it, every block that isn't in 1.1, and an age block if the bundle has a date. But refuse the bundle (`OtherBlock`) if a block to be dropped, other than a Previous Node or an
   age, says to delete the bundle when the block can't be processed (flag `0x04`), or is a Block Confidentiality Block (type 12, RFC 9172), which means that something is still encrypted for the network.
5. If the bundle has no date and its age is over its lifetime, refuse it (`Expired`).
6. Set the age to 0, and the hop count too if it is at most the limit. Give the blocks that are left the numbers, flags and order of 1.1, and no checksums.
7. The result must be a bundle by sections 1.1 to 1.6.

What comes out is what the sender wrote, to the byte, so it has the same name in a folder. A folder, a stick, paper or a QR code must hold only that, and a program must refuse a bundle with a network's
marks on it anywhere but from a node. Otherwise whoever finds the stick could see which node had the bundle last, how many had it before and how long it took, and a stranger could mark a bundle to follow it.

**The hop count and the age start over** on each network. So they can't stop a bundle that goes round between networks and sticks. Its name can: a program that puts bundles from a folder on a network
must remember the names it has put there, and never put one there twice.

**A node sees more than a carrier:** who handed it the bundle, when, and how far it had come. The first one learns where it entered the network. Someone who mustn't be tied to a bundle should
hand it over on a stick, or reach that node through Tor or the like. A program that puts bundles on a network should add no Previous Node block, which RFC 9171 leaves to choice.

**Why 32 bits of sequence number.** RFC 9171 sets no limit, but NASA's ION keeps 32 and cuts a longer number short. What it passes on is then another bundle: it opens the same, but its file has another name
and its postage is worth nothing. So a writer must not use more than 32 bits. The cost is that two bundles with the same date have the same number once in 4.3 billion pairs, and a node may then
drop one as a copy. For one bundle among 100,000 with its date on one network, the chance is about 1 in 43,000.

A checksum catches damage, not a forger. A hostile node can rewrite the mailbox or the day, as anyone holding a stick can. It can't change the message, which is signed (section 3).

## 2. The folder

```
README.txt             what this is, in plain words
bundles/
  <SHA-256 of the file, 64 lowercase hex digits>.bundle
```

A writer never overwrites a file. A reader treats the folder as hostile. It opens only regular files, never links or pipes, checks the size first, and skips a file whose name
isn't its hash. It limits how many it reads, and picks which at random when there are too many, so that nobody can hide real bundles behind junk. It deletes nothing unless its person asks.

## 3. The envelope

The payload is one binary OpenPGP message of at most 15 MiB.

### 3.1 Private, the usual kind

1. **Nine version 3 public-key session packets**, in random order, each with key ID 0 and each to a Curve25519 key: one for each recipient, one for the sender, the rest for throwaway keys whose secrets are never kept.
2. **One encrypted data packet**, version 1, AES-256. Inside are a one-pass signature, a literal packet with no name or date that holds the inner map, and a binary signature by the sender with SHA-256 or stronger.

Nothing is compressed when written. A reader accepts compressed messages, and any number of session packets up to 32, since that is what GnuPG makes. GnuPG opens these envelopes, but
its exit status reports a failure for the eight packets it has no key for. Look for `DECRYPTION_OKAY` in its status output.
Tell GnuPG which key to use, with `--try-secret-key`. Version 2.4.8 sometimes misses the right packet among hidden ones without it, even in messages it wrote itself; 2.4.4 doesn't.

### 3.2 The inner map

One CBOR map, deterministic (RFC 8949 §4.2.1) except that the keys come in this order, with nothing after it:

| Key | Type | Rule |
|---|---|---|
| `v` | integer | 1 |
| `app` | text | What it is for, such as `files`: 1 to 64 of `a-z 0-9 . -`, starting with a letter |
| `id` | 16 bytes | Random |
| `to` | array of bytes | The fingerprint of every real key it was sealed to, the sender's too: 1 to 9, none twice |
| `reply` | text, optional | Where to answer: 1 to 64 printable ASCII characters |
| `re` | 16 bytes, optional | The `id` this answers |
| `tag` | 32 bytes, optional | `r` from 1.6. Private to one other person only, never with `key` |
| `key` | bytes, optional | The signer's public key, at most 8 KiB and 4 subkeys. Needed in 3.5, never with `tag` |
| `body` | bytes | The content |
| `pad` | bytes, optional | Zeros |

For `files`, `body` is a CBOR array of maps `{name, data}`. A reader must treat each name as hostile: no folders, no leading dot, no control characters, never over another file.

### 3.3 Padding

`pad` brings the whole message to exactly 1, 2, 4 and so on doubling to 1024 KiB, or a whole number of MiB from 2 to 15.

### 3.4 Opening

A reader must check these in order, and stop at the first that fails:

| Check | Refused as |
|---|---|
| At most 15 MiB, and at most 16 MiB once opened | `TooBig` |
| One of the reader's keys opens it, and it wasn't altered | `NotForYou`, `Damaged` |
| One binary signature, SHA-256 or stronger, dated and not expired | `NotSigned` |
| Made by a contact's key | `UnknownSigner` |
| That key may sign, isn't revoked, and hadn't expired by the signature's date. A signing subkey must be bound both ways (RFC 9580 §5.2.1) | `SignerUnusable` |
| The inner map is as in 3.2 | `BadInner` |
| `to` names the key that opened it and the signer's | `NotAddressedToYou` |
| Its `id` is new to this reader | `Seen` |
| Its `app` is one the reader knows | `UnknownApp` |

The check on `to` is what stops someone from sealing a letter they received again and passing it on as if it had been written to a third person.

### 3.5 Public and circle envelopes (may change)

- **Public:** not encrypted. A one-pass signature, literal and signature, padded as in 3.3. `to` holds the signer's fingerprint alone.
- **Circle:** as 3.1, with one packet for a key that the whole circle holds. `to` holds the circle's fingerprint and the sender's, and the two must differ.

Both must carry `key`, so that people who haven't met the signer can check the signature. A program then shows the fingerprint and says "not met". It never shows only the name on the key.
If that fingerprint is a contact's, the contact's stored key must have made the signature.

A circle's key may come from 32 random bytes handed over in person. It is a version 4 Curve25519 ECDH key with creation time 0, KDF SHA-256 and AES-128, whose secret is
`SHA-256("sneakernet circle secret v1" || 0x00 || secret)`, clamped as in RFC 7748 §5.

## 4. The contact card

A `.sncard` file of at most 64 KiB holds one CBOR map, written as in 3.2, with exactly these keys in this order: `v` (1), `name` (1 to 64 characters, not all spaces, and none of U+0000 to U+001F, U+007F to U+009F, U+00AD, U+200B to U+200F, U+202A to U+202E, U+2060 to U+206F or U+FEFF, which hide or reorder text), `mailbox` (the whole
`dtn://sn/…` address, made for this contact, never `~drop`) and `key` (one binary public key). Refusals: `TooBig`, `NotACard`, `BadName`, `BadMailbox`, `BlindMailbox`, `NotCanonical`, `BadKey`, `ManyKeys`.

**The safety number** lets two people check that nobody swapped a card. For each person, take the fingerprint of their key and the text of the mailbox address on their card, each after its length in 4 bytes. Sort the
two results, join them and hash them with SHA-256. Each of the first six groups of 5 bytes, modulo 100,000, is five digits. Both people must see the same 30 digits before either program keeps the card.

## 5. QR, paper and typing

A `.bundle` or `.sncard` of at most 64 KiB travels as a multipart Uniform Resource (BCR-2020-005) of type `sn-bundle` or `sn-card`. Its message is the file's bytes as they are. Every part has a sequence number, even when there is
only one. Paper carries the parts that hold one piece each, as codes with standard Bytewords printed underneath.

These two types aren't registered with Blockchain Commons, and a UR's message is meant to be CBOR. A bundle and a card both are.

## 6. An example

The bundle to the mailbox of bytes 0 to 15, made on 2026-12-16, sequence number `0x0123456789abcdef`, 30 days, payload `hello`:

```
9f890704028201781f2f2f736e2f6161617165617965617564616f63616a626966717964696f6234820100820100821b000000c6115668001b0123456789abcdef1a9a7ec80044937c0b2f850a0200004382100085010100004568656c6c6fff
```
