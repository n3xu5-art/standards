# Test files

- `bundles.json`, `cards.json`, `inner.json`: each entry has a name, the bytes in hex, and the answer a reader must give: `ok`, or the reason by its name in [SPEC.md](../SPEC.md).
- `values.json`: a mailbox made from its key, a delivery tag and a safety number.
- `envelope.pgp`: a private envelope to the reader whose key is in `reader-secret.asc`, signed by `signer-public.asc`.

**The keys here are for tests only.** Their passphrase is public: `sneakernet test key`. Never seal anything real to them.
