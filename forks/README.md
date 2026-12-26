# Forks, and what we use unchanged

## Forks

| Name | Of | Stage |
|---|---|---|
| [Sneakernet](sneakernet/README.md) | Bundle Protocol 7 and OpenPGP, with Uniform Resources for paper and screens | Nigredo |

## Used as they are

n3xu5 and [Webcraft](https://github.com/n3xu5-art/webcraft) already run on these. No fork is needed, and that is how we'd like it to stay.
This is what the code implements today, not everything it could.

| Standard | Kept by | Where we use it |
|---|---|---|
| OpenID Connect and OAuth 2.0 (RFC 6749, RFC 7636, RFC 8252, RFC 9728) | OpenID Foundation, IETF | Signing in across n3xu5's sites and apps |
| Web Authentication (passkeys) | W3C | A second step at sign-in |
| TOTP (RFC 6238) | IETF | Codes from an authenticator app |
| OpenPGP (RFC 9580) | IETF | Members' mail and keys |
| JMAP (RFC 8620, RFC 8621) | IETF | Reading n3xu5 mail in MailCraft |
| Atom (RFC 4287), CSV (RFC 4180), robots.txt (RFC 9309), dates (RFC 3339) | IETF | Webcraft's feeds, tables, link checks and times |
| JSON Schema 2020-12 | JSON Schema project | n3xu5's rule files, and the data a Webcraft site stores |
| OpenAPI 3.1 | OpenAPI Initiative | The description of a Webcraft site's own interface |
| WCAG 2 | W3C | Contrast in n3xu5's themes |

## Where the next records may go

Places where n3xu5 does something the original leaves open. None is written yet, and each may turn out not to need a fork.

- **Themes:** n3xu5's theme format beside the W3C community group's Design Tokens format, which Webcraft plans to read and write.
- **Member keys:** how one passphrase protects a member's OpenPGP key and their other data.
