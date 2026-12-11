# Security Policy

## Supported Versions

Only the latest release of Tinyscript (`tinyscript` on [PyPI](https://pypi.org/project/tinyscript/)) receives security fixes.

## Reporting a Vulnerability

Please do **not** report security vulnerabilities through public GitHub issues, discussions or pull requests.

Instead, report them privately through [GitHub's private vulnerability reporting](https://github.com/dhondta/python-tinyscript/security/advisories/new) (the repository's *Security* tab, then *Report a vulnerability*). Please include:

- the Tinyscript and Python versions, and your OS;
- the steps to reproduce the issue, and a proof of concept if relevant;
- the impact you expect.

You will get an answer as soon as possible. Once the issue is confirmed, a fix is released and the advisory is published.

## Scope

Vulnerabilities are, for instance, a crafted input that makes a helper execute code or access files it should not (e.g. when parsing arguments, a configuration file or an archive), a dependency with a known vulnerability, or a way for the Tiny Scripts Manager (`tsm`) to install a script that does not match its signed source (signature or SHA256 hash bypass).

The scripts installed with `tsm` are published by the owners of their sources: a vulnerability in one of them must be reported to its author. Some of the scripts of the default source, and the proofs of concept of [cve-poc-scripts](https://github.com/dhondta/cve-poc-scripts), are offensive security tools by design: what they are meant to do is not a vulnerability.
