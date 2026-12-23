# Security policy

Kovar has no released toolchain yet, so there is no supported version. Reports about the design are welcome now: a soundness hole in the ownership rules, a weakness in the registry design, or a problem in our repositories and CI.

## Report a problem

Report privately, before telling anyone else:

1. Open the affected repository's **Security** tab and choose **Report a vulnerability**. If you are not sure which repository, use [`kovar-run/kovar`](https://github.com/kovar-run/kovar/security).
2. If that is not available to you, open an issue that says only that you have a security report, without details, and ask for a private channel.

Say what is affected, how to reproduce it, and what an attacker gains.

## What happens next

- We acknowledge a report within 2 working days (TOOLING-RELEASE §4a).
- We confirm or decline it with a reason, agree a disclosure date with you, and credit you unless you prefer otherwise.
- A fix lands with a test that fails without it. From the first release, an advisory names the affected versions and functions.

Please do not test against other people's accounts or systems, and do not publish before the agreed date.

## More

The [threat model](https://github.com/kovar-run/.github/blob/dev/security/threat-model.md) lists what we protect and how. The registry and supply-chain design is in [`spec/REGISTRY.md`](https://github.com/kovar-run/spec/blob/dev/spec/REGISTRY.md) (KD-105, KD-152).
