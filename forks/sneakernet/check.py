#!/usr/bin/env python3
"""Checks Sneakernet 0.2 (SPEC.md). Python 3.9 or newer, nothing to install.

    python3 check.py              run every test in tests/
    python3 check.py FILE ...     judge a .bundle, a .sncard or a Sneakernet folder
    python3 check.py --restore FILE OUT     undo what a network did to a bundle (section 1.8) and write it to OUT, a new file

It looks at the shape of a card's key and not at the signatures on it, which a real program must check too.
It was written from SPEC.md, apart from n3xu5's code. MIT OR Apache-2.0.
"""
import base64, hashlib, json, os, pathlib, re, shutil, stat, subprocess, sys, tempfile

DAY, YEAR, FOLDER_CAP, SMALL_CAP = 86_400_000, 31_536_000_000, 16 << 20, 64 << 10
POSTAGE, TAG = 231, 232
HIDDEN = re.compile("[\0-\x1f\x7f-\x9f\xad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
STEPS = [1 << n for n in range(10, 21)] + [n << 20 for n in range(2, 16)]


class Refused(Exception):
    """The reason, by its name in SPEC.md."""


def need(true, reason):
    if not true:
        raise Refused(reason)


# CBOR (RFC 8949): only what this format uses. Reading is lenient, so that "written another way" is told apart from "not this".

def cbor(value):
    def head(major, n):
        for size, code in ((0, n), (1, 24), (2, 25), (4, 26), (8, 27)):
            if n < (24 if size == 0 else 1 << 8 * size):
                return bytes([major << 5 | code]) + (n.to_bytes(size, "big") if size else b"")
    if isinstance(value, int):
        return head(0, value)
    if isinstance(value, bytes):
        return head(2, len(value)) + value
    if isinstance(value, str):
        return head(3, len(value.encode())) + value.encode()
    if isinstance(value, dict):
        return head(5, len(value)) + b"".join(cbor(k) + cbor(v) for k, v in value.items())
    return head(4, len(value)) + b"".join(map(cbor, value))


def uncbor(data, at=0, depth=0):
    """One value and where it ends. Raises ValueError for anything this format never holds."""
    if at >= len(data) or depth > 8:
        raise ValueError
    major, low = data[at] >> 5, data[at] & 31
    at += 1
    if low < 24:
        n = low
    elif low < 28:
        size = 1 << low - 24
        if at + size > len(data):
            raise ValueError
        n, at = int.from_bytes(data[at:at + size], "big"), at + size
    elif low == 31 and major in (2, 3, 4, 5):
        n = None
    else:
        raise ValueError
    if major == 0:
        return n, at
    if major in (2, 3) and n is not None:
        if at + n > len(data):
            raise ValueError
        raw = data[at:at + n]
        return (raw if major == 2 else raw.decode()), at + n
    if major not in (4, 5) or (n is not None and n > len(data)):
        raise ValueError
    items = []
    while len(items) < n * (major - 3) if n is not None else data[at:at + 1] != b"\xff":
        item, at = uncbor(data, at, depth + 1)
        items.append(item)
    at += n is None
    if major == 4:
        return items, at
    pairs = dict(zip(items[::2], items[1::2])) if all(isinstance(k, str) for k in items[::2]) else {}
    if len(pairs) * 2 != len(items):
        raise ValueError
    return pairs, at


def whole(data, reason):
    try:
        value, end = uncbor(data)
    except (ValueError, TypeError):
        raise Refused(reason) from None
    need(end == len(data), reason)
    return value


# Section 1: the bundle

def sha(*parts):
    return hashlib.sha256(b"".join(parts)).digest()


def crc32c(data):
    crc = 0xFFFFFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = crc >> 1 ^ (0x82F63B78 if crc & 1 else 0)
    return crc ^ 0xFFFFFFFF


def crc16(data):
    """X.25, the other checksum RFC 9171 allows on a block."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = crc >> 1 ^ (0x8408 if crc & 1 else 0)
    return crc ^ 0xFFFF


def sums_right(block):
    """Whether a block other than the primary has no checksum, or a right one."""
    if block[3] == 0:
        return len(block) == 5
    size, crc = {1: (2, crc16), 2: (4, crc32c)}.get(block[3], (0, None))
    return bool(size) and len(block) == 6 and block[5] == crc(cbor(block[:5] + [bytes(size)])).to_bytes(size, "big")


def base32(raw):
    return base64.b32encode(raw).decode().rstrip("=").lower()


def is_mailbox(text):
    if not re.fullmatch("[a-z2-7]{26}", text):
        return False
    return base32(base64.b32decode(text.upper() + "======")) == text


def mailbox_of_key(key):
    return base32(sha(b"sneakernet mailbox key v1\0", key)[:16])


def tag_of(released):
    return sha(b"sneakernet delivery tag v1\0", released)[:16]


def stamped(service, created, sequence, lifetime, tag, payload):
    n = lambda value: value.to_bytes(8, "big")
    return sha(b"sneakernet postage v1\0", n(len(service)), service.encode(), n(created), n(sequence), n(lifetime),
               b"\1" + tag if tag else b"\0", sha(payload))


def worth(stamp, nonce):
    return 256 - int.from_bytes(sha(stamp, nonce), "big").bit_length()


def is_int(*values):
    return all(isinstance(v, int) for v in values)


def blocks_of(data, cap):
    """The primary block and the others, each a list."""
    need(len(data) <= cap, "TooBig")
    blocks = whole(data, "NotABundle")
    need(isinstance(blocks, list) and len(blocks) >= 1 and all(isinstance(b, list) for b in blocks), "NotABundle")
    primary, rest = blocks[0], blocks[1:]
    need(len(primary) in (8, 9, 10, 11) and is_int(*primary[:3]), "NotABundle")
    need(primary[0] == 7, "Malformed")
    need(all(len(b) in (5, 6) and is_int(*b[:4]) and isinstance(b[4], bytes) for b in rest), "NotABundle")
    return primary, rest


def written(primary, rest):
    return b"\x9f" + b"".join(map(cbor, [primary] + rest)) + b"\xff"


def bundle(data, cap=FOLDER_CAP):
    """What a bundle says, or Refused."""
    primary, rest = blocks_of(data, cap)
    flags, crc_type = primary[1], primary[2]
    need(not flags & 0x01, "IsFragment")
    need(primary[4] == [1, 0], "HasSource")
    need(primary[5] == [1, 0], "HasReportTo")
    need(flags & 0x04, "MayFragment")
    need(not flags & 0x74060, "StatusReportRequested")
    need(flags == 0x04, "UnexpectedFlags")
    need(crc_type == 2 and len(primary) == 9 and isinstance(primary[8], bytes) and len(primary[8]) == 4, "NoPrimaryCrc")
    need(primary[8] == crc32c(cbor(primary[:8] + [bytes(4)])).to_bytes(4, "big"), "PrimaryCrcWrong")
    to = primary[3]
    need(isinstance(to, list) and len(to) == 2 and to[0] == 1 and isinstance(to[1], str) and to[1].startswith("//sn/"), "BadDestination")
    service = to[1][5:]
    need(service == "~drop" or is_mailbox(service), "BadDestination")
    need(isinstance(primary[6], list) and len(primary[6]) == 2 and is_int(*primary[6], primary[7]), "NotABundle")
    (created, sequence), lifetime = primary[6], primary[7]
    need(created % DAY == 0, "CreatedNotOnDay")
    need(lifetime <= YEAR, "LifetimeTooLong")

    found = {kind: [b[4] for b in rest if b[0] == kind] for kind in (1, 7, 10, POSTAGE, TAG)}
    need(all(b[0] in found for b in rest), "OtherBlock")
    need(len(found[7]) <= 1, "ManyAges")
    need(found[7] or created, "NoAge")
    need(not (found[7] and created), "AgeWithDate")
    need(found[10], "NoHopCount")
    need(len(found[10]) == 1, "ManyHopCounts")
    need(found[1], "NoPayload")
    need(len(found[1]) == 1, "ManyPayloads")
    hops = whole(found[10][0], "HopLimit")
    need(isinstance(hops, list) and len(hops) == 2 and is_int(*hops) and hops[0] == 16, "HopLimit")
    need(hops[1] <= 16, "HopsExceeded")
    need(len(found[TAG]) <= 1, "ManyTags")
    need(len(found[POSTAGE]) <= 1, "ManyPostages")
    tag, nonce, payload = (found[k][0] if found[k] else None for k in (TAG, POSTAGE, 1))
    need(tag is None or len(tag) == 16, "BadTag")
    need(nonce is None or len(nonce) == 8, "BadPostage")
    need(rest[-1][0] == 1, "PayloadNotLast")
    need(len({b[1] for b in rest}) == len(rest), "Malformed")
    stamp = stamped(service, created, sequence, lifetime, tag, payload)
    postage = worth(stamp, nonce) if nonce else 0
    need(nonce is None or postage, "BadPostage")

    again = [[k, n, 0, 0, d] for k, n, d in
             ((7, 3, b"\0" if not created else None), (10, 2, b"\x82\x10\0"), (POSTAGE, 4, nonce), (TAG, 5, tag), (1, 1, payload))
             if d is not None]
    need(written(primary, again) == data, "NotCanonical")
    return {"to": "dtn://sn/" + service, "day": created // DAY or None, "lifetime": lifetime, "postage": postage,
            "tag": tag.hex() if tag else None, "payload": payload}


def restore(data, cap=FOLDER_CAP):
    """Section 1.8: the bytes the sender wrote, from a bundle that crossed a Bundle Protocol network, or Refused."""
    primary, rest = blocks_of(data, cap)
    need(data.startswith(b"\x9f" + cbor(primary)), "NotCanonical")
    need(all(map(sums_right, rest)), "Malformed")
    need(len(primary) >= 8 and isinstance(primary[6], list) and primary[6] and is_int(primary[6][0], primary[7]), "NotABundle")
    dated, lifetime = primary[6][0] != 0, primary[7]
    ours = {10: 2, POSTAGE: 4, TAG: 5, 1: None} if dated else {7: 3, 10: 2, POSTAGE: 4, TAG: 5, 1: None}
    kept = []
    for kind, number, flags, _, content, *_ in rest:
        if kind not in ours:
            need(kind != 12 and (kind in (6, 7) or not flags & 0x04), "OtherBlock")
            continue
        if kind == 7:
            age = whole(content, "Malformed")
            need(is_int(age), "Malformed")
            need(age <= lifetime, "Expired")
            content = b"\0"
        if kind == 10:
            hops = whole(content, "HopLimit")
            if isinstance(hops, list) and len(hops) == 2 and is_int(*hops) and hops[1] <= hops[0]:
                content = cbor([hops[0], 0])
        kept.append([kind, ours[kind] or number, 0, 0, content])
    kept.sort(key=lambda b: list(ours).index(b[0]))
    restored = written(primary, kept)
    bundle(restored, cap)
    return restored


# Section 2: the folder

def folder(path):
    """Each entry of bundles/ and what it is: a bundle's facts, or why it was skipped."""
    for entry in sorted(os.scandir(pathlib.Path(path) / "bundles"), key=lambda e: e.name):
        facts = entry.stat(follow_symlinks=False)
        try:
            need(re.fullmatch(r"[0-9a-f]{64}\.bundle", entry.name) and stat.S_ISREG(facts.st_mode), "NotABundleFile")
            need(facts.st_size <= FOLDER_CAP, "TooBig")
            data = pathlib.Path(entry.path).read_bytes()
            need(hashlib.sha256(data).hexdigest() == entry.name[:64], "NameIsNotItsHash")
            yield entry.name, bundle(data)
        except Refused as reason:
            yield entry.name, reason


# Section 3: the envelope's inner map

FIELDS = ("v", "app", "id", "to", "reply", "re", "tag", "key", "body", "pad")


def inner(data, opened_by, signer, tier="private"):
    """The map, or Refused. `opened_by` and `signer` are fingerprints in hex; `opened_by` is None for a public envelope."""
    m = whole(data, "BadInner")
    size = lambda k, lengths: k not in m or isinstance(m[k], bytes) and len(m[k]) in lengths
    ok = (isinstance(m, dict) and list(m) == [k for k in FIELDS if k in m] and {"v", "app", "id", "to", "body"} <= set(m)
          and m["v"] == 1 and is_int(m["v"]) and isinstance(m["app"], str) and re.fullmatch(r"[a-z][a-z0-9.-]{0,63}", m["app"])
          and size("id", [16]) and size("re", [16]) and size("tag", [32]) and size("key", range(1, 8193))
          and isinstance(m["to"], list) and 1 <= len(m["to"]) <= 9 and all(isinstance(f, bytes) and len(f) in (20, 32) for f in m["to"])
          and len(set(m["to"])) == len(m["to"]) and isinstance(m.get("reply", "x"), str) and re.fullmatch("[!-~]{1,64}", m.get("reply", "x"))
          and isinstance(m["body"], bytes) and isinstance(m.get("pad", b""), bytes) and not any(m.get("pad", b""))
          and cbor(m) == data)
    need(ok, "BadInner")
    need(not ("tag" in m and ("key" in m or tier != "private")) and (tier == "private" or "key" in m), "BadInner")
    to = {f.hex() for f in m["to"]}
    if tier == "public":
        need(to == {signer}, "NotAddressedToYou")
    else:
        need({opened_by, signer} <= to, "NotAddressedToYou")
        need(tier == "private" or (to == {opened_by, signer} and opened_by != signer), "NotAddressedToYou")
    return m


def packets(data):
    """The OpenPGP packets of a message: kind and body (RFC 9580 section 4.2)."""
    at = 0
    while at < len(data):
        first, at = data[at], at + 1
        need(first & 0x80, "NotForYou")
        body = b""
        if first & 0x40:
            kind, more = first & 63, True
            while more:
                n, at = data[at], at + 1
                more = 224 <= n < 255
                if more:
                    n = 1 << (n & 31)
                elif n == 255:
                    n, at = int.from_bytes(data[at:at + 4], "big"), at + 4
                elif n >= 192:
                    n, at = (n - 192 << 8) + data[at] + 192, at + 1
                body, at = body + data[at:at + n], at + n
        else:
            kind, size = first >> 2 & 15, 1 << (first & 3)
            need(size < 8, "NotForYou")
            n, at = int.from_bytes(data[at:at + size], "big"), at + size
            body, at = data[at:at + n], at + n
        yield kind, body


def sealed_shape(data):
    """What a carrier can check of a private or circle envelope, with no key: the nine packets and the size."""
    need(len(data) <= STEPS[-1], "TooBig")
    parts = list(packets(data))
    need([k for k, _ in parts] == [1] * 9 + [18], "the packets aren't nine session keys and one of data")
    need(all(b[0] == 3 and b[1:9] == bytes(8) and b[9] == 18 for _, b in parts[:9]), "a session key packet isn't version 3, hidden and ECDH")
    need(len({len(b) for _, b in parts[:9]}) == 1, "the session key packets aren't all the same length")
    need(parts[9][1][0] == 1, "the data isn't version 1")
    need(len(data) in STEPS, "the size isn't one of the steps")


# Section 4: the contact card

def fingerprint(key):
    """The version 4 fingerprint of a binary public key."""
    try:
        kinds = list(packets(key))
    except (Refused, IndexError):
        raise Refused("BadKey") from None
    need(kinds and kinds[0][0] == 6 and not {5, 7} & {k for k, _ in kinds} and kinds[0][1][:1] == b"\4", "BadKey")
    need(sum(k == 6 for k, _ in kinds) == 1, "ManyKeys")
    body = kinds[0][1]
    return hashlib.sha1(b"\x99" + len(body).to_bytes(2, "big") + body).hexdigest()


def card(data):
    need(len(data) <= SMALL_CAP, "TooBig")
    m = whole(data, "NotACard")
    need(isinstance(m, dict) and list(m) == ["v", "name", "mailbox", "key"] and is_int(m["v"]) and m["v"] == 1, "NotACard")
    name, mailbox, key = m["name"], m["mailbox"], m["key"]
    need(isinstance(name, str) and isinstance(mailbox, str) and isinstance(key, bytes), "NotACard")
    need(1 <= len(name) <= 64 and name.strip() and not HIDDEN.search(name), "BadName")
    need(mailbox != "dtn://sn/~drop", "BlindMailbox")
    need(mailbox.startswith("dtn://sn/") and is_mailbox(mailbox[9:]), "BadMailbox")
    need(cbor(m) == data, "NotCanonical")
    return {"name": name, "mailbox": mailbox, "fingerprint": fingerprint(key)}


def safety_number(*people):
    """Two (fingerprint in hex, mailbox address) pairs, in either order."""
    part = lambda raw: len(raw).to_bytes(4, "big") + raw
    digest = sha(*sorted(part(bytes.fromhex(f)) + part(m.encode()) for f, m in people))
    return " ".join("%05d" % (int.from_bytes(digest[i:i + 5], "big") % 100_000) for i in range(0, 30, 5))


# The tests

def outcome(judge, *args):
    try:
        judge(*args)
        return "ok"
    except Refused as reason:
        return str(reason)


def open_with_gpg(tests, reader):
    """Opens tests/envelope.pgp with GnuPG and the test reader's key, and returns the inner map's bytes and the signer."""
    with tempfile.TemporaryDirectory() as home:
        gpg = ["gpg", "--homedir", home, "--batch", "--quiet", "--pinentry-mode", "loopback", "--passphrase", "sneakernet test key"]
        for key in ("reader-secret.asc", "signer-public.asc"):
            subprocess.run(gpg + ["--import", tests / key], check=True, capture_output=True)
        done = subprocess.run(gpg + ["--status-fd", "2", "--try-secret-key", reader, "--decrypt", tests / "envelope.pgp"], capture_output=True)
        subprocess.run(["gpgconf", "--homedir", home, "--kill", "all"], capture_output=True)
    signer = re.search(rb"VALIDSIG ([0-9A-F]{40})", done.stderr)
    # Naming the reader's key gets round GnuPG 2.4.8, which sometimes misses its own packet among hidden ones (SPEC.md 3.1).
    # GnuPG reports failure for the eight hidden packets it has no key for, so its exit status says nothing here.
    need(b"DECRYPTION_OKAY" in done.stderr and signer, "GnuPG couldn't open it: " + done.stderr.decode(errors="replace"))
    return done.stdout, signer[1].decode().lower()


def run(tests):
    wrong = count = 0

    def expect(name, got, want):
        nonlocal wrong, count
        count += 1
        if got != want:
            wrong += 1
            print(f"FAIL {name}: expected {want}, got {got}")

    for t in json.loads((tests / "bundles.json").read_text()):
        expect("bundle, " + t["name"], outcome(bundle, bytes.fromhex(t["hex"]), t.get("cap", FOLDER_CAP)), t["expect"])
        for field, want in t.get("says", {}).items():
            got = bundle(bytes.fromhex(t["hex"]))[field]
            expect(f"bundle, {t['name']}, {field}", got.hex() if isinstance(got, bytes) else got, want)
    for t in json.loads((tests / "crossed.json").read_text()):
        arrived = bytes.fromhex(t["hex"])
        expect("crossed, " + t["name"], outcome(restore, arrived), t["expect"])
        if t["expect"] == "ok":
            expect(f"crossed, {t['name']}, as sent", restore(arrived).hex(), t["sent"])
            expect(f"crossed, {t['name']}, whether a stick's reader takes it", outcome(bundle, arrived) == "ok", t["hex"] == t["sent"])
    for t in json.loads((tests / "inner.json").read_text()):
        expect("inner map, " + t["name"], outcome(inner, bytes.fromhex(t["hex"]), t["opened_by"], t["signer"], t["tier"]), t["expect"])
    for t in json.loads((tests / "cards.json").read_text()):
        expect("card, " + t["name"], outcome(card, bytes.fromhex(t["hex"])), t["expect"])
    expect("card, too big", outcome(card, bytes(SMALL_CAP + 1)), "TooBig")
    v = json.loads((tests / "values.json").read_text())
    expect("mailbox from its key", mailbox_of_key(bytes.fromhex(v["mailbox_key"])), v["mailbox"])
    expect("mailbox key as text", "snkey:" + base32(bytes.fromhex(v["mailbox_key"])), v["mailbox_key_text"])
    expect("delivery tag", tag_of(bytes.fromhex(v["released"])).hex(), v["tag"])
    expect("safety number", safety_number(*v["people"]), v["safety_number"])
    expect("safety number, the other way round", safety_number(*v["people"][::-1]), v["safety_number"])

    envelope = (tests / "envelope.pgp").read_bytes()
    expect("envelope, its shape", outcome(sealed_shape, envelope), "ok")
    if shutil.which("gpg"):
        data, signer = open_with_gpg(tests, v["reader"])
        expect("envelope, opened by GnuPG", outcome(inner, data, v["reader"], signer), "ok")
        expect("envelope, its body", inner(data, v["reader"], signer)["body"].decode(), v["envelope_body"])
    else:
        print("SKIPPED: opening the envelope. It needs GnuPG (gpg).")
    print(f"{count - wrong} of {count} right.")
    return wrong


def main(paths):
    if not paths:
        return 1 if run(pathlib.Path(__file__).resolve().parent / "tests") else 0
    if paths[0] == "--restore" and len(paths) == 3:
        try:
            data = restore(pathlib.Path(paths[1]).read_bytes())
        except Refused as reason:
            print(f"refused, {reason}")
            return 1
        with open(paths[2], "xb") as out:
            out.write(data)
        print(f"restored. In a folder it is called {hashlib.sha256(data).hexdigest()}.bundle")
        return 0
    bad = 0
    for path in map(pathlib.Path, paths):
        if path.is_dir():
            results = folder(path)
        else:
            judge = card if path.suffix == ".sncard" else bundle
            try:
                results = [(path.name, judge(path.read_bytes()))]
            except Refused as reason:
                results = [(path.name, reason)]
        for name, result in results:
            bad += isinstance(result, Refused)
            shown = {k: f"{len(x)} bytes" if isinstance(x, bytes) else x for k, x in result.items()} if isinstance(result, dict) else result
            print(f"{name}: {'refused, ' if isinstance(result, Refused) else ''}{shown}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
