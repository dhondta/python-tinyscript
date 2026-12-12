# Script gallery

These Tinyscript tools are published as GitHub Gists and listed in [`docs/scripts.list`](https://github.com/dhondta/python-tinyscript/blob/main/docs/scripts.list), the default source of the [Tiny Scripts Manager](../cli/tsm.md). Each one can be installed by its name:

```sh
tsm update
tsm install stegolsb
```

They are also good examples of how Tinyscript features are used in practice.

-----

## Security

**Name** | **Description**
--- | ---
`cert-checker` | checks the TLS certificates of servers and certificate files (expiration, trust chain, host name, key size, signature algorithm, old protocol versions), with monitoring exit codes
`clippercms-shell-uploader` | adapts ExploitDB exploit 38730 to upload a Web shell to ClipperCMS
`creds-vault` | stores API tokens and other secrets per service in a file encrypted with a master password, and retrieves them for scripts
`evil-pickle-maker` | creates a pickle that opens a reverse shell (or runs any Python code) when unpickled
`file-carver` | recovers files from raw data (disk images, memory dumps, firmware, network captures, ...) by searching for file signatures and walking their structure
`firefox_decrypt_modified` | decrypts the passwords stored in Firefox profiles (modified version of `firefox_decrypt`)
`git-perm-recovery` | restores the file permissions under a Git repository
`git-web-recovery` | downloads a `.git` folder disclosed on a Web server
`hash-auditor` | hashes a folder tree into a baseline, then reports the files added, removed, changed or moved since
`ioc-extractor` | extracts indicators of compromise (IP addresses, domains, URLs, e-mail addresses, hashes, CVE identifiers) from text, PDF, e-mail or binary files
`jwt-inspector` | decodes JSON Web Tokens, points out their weaknesses, bruteforces HMAC secrets, verifies signatures and forges modified tokens for testing
`log-sentinel` | follows log files and raises an alert when a pattern matches at least N times within a time window, per key (e.g. per source IP address)
`loose-comparison-input-generator` | generates a string whose hash looks like `0e12345...`, for PHP type juggling with loose comparisons
`mask-cracker` | recovers passwords from their hashes with a mask (like hashcat), a regular expression or a wordlist with rules
`metadata-scrubber` | shows and removes the metadata of images, PDFs and Office or OpenDocument files before sharing them
`paddinganograph` | unhides data hidden in the padding of base32/base64 strings, optionally read from an EXIF field of an image
`pdf-password-bruteforcer` | bruteforces the password of a PDF file, given a regular expression of the password
`port-sweeper` | scans TCP ports by connecting to them (IP addresses, CIDR networks, host names or target files), optionally grabbing their banners
`solitaire-cipher` | implements Bruce Schneier's Solitaire encryption algorithm
`stegoemd` | retrieves data hidden in an image with EMD (Exploiting Modification Direction)
`stegolsb` | retrieves data hidden in an image with LSB (Least Significant Bit)
`stegopit` | retrieves data hidden in an image with PIT (Pixel Indicator Technique)
`stegopvd` | retrieves data hidden in an image with PVD (Pixel Value Differencing)
`wlf` | filters a wordlist (e.g. for dictionary attacks), from STDIN or a file

## Utilities

**Name** | **Description**
--- | ---
`audio-assembler` | appends audio files, filters the result for voice frequencies and alters the playback speed (with PyDub)
`bulk-renamer` | renames files from a template (e.g. `{date:%Y-%m-%d}_{n:03}{ext}`), previewing the changes, checking for conflicts and keeping an undo log
`config-converter` | converts configuration files between INI, JSON, TOML and YAML, merges, flattens and compares them, and validates them against a JSON Schema
`cron-explainer` | translates cron expressions and crontabs into plain English and computes their next run times
`disk-usage-report` | finds the largest folders and files of a tree, the space used per file type and the duplicate files, and writes a report
`doc-text-masker` | masks metadata in the tool outputs and sessions shown in Markdown files
`dotfiles-linker` | mirrors a dotfiles repository into the home folder with symbolic links
`get-email-origin` | parses the receivers of an email and tells where the found IP addresses come from
`oui` | returns the organization associated with an OUI or a MAC address
`pdf-preview-generator` | generates a preview image with a grid of pages of a PDF, or extracts pages as images
`pomodoro` | terminal timer for the Pomodoro technique, with desktop notifications at the end of each phase and a summary
`project-todo` | lists the TODO and FIXME comments of a project per file, and can fail (e.g. in CI) when there are too many of them
`pta-downloader` | downloads (and optionally compresses) course videos from PentesterAcademy
`qr-generator` | generates a QR code from a text, displayed in the terminal or saved as PNG
`release-checker` | compares the versions of Python packages in their repository, on PyPI and installed, and lists the mismatches
`stix-reports-to-pdf` | converts a (zipped) STIX XML report to PDF
`video-compressor` | compresses the videos of a folder with `ffmpeg`
`wp-log-parser` | aggregates the errors of a WordPress debug log, with their time frames and number of occurrences

## Proofs of concept for CVEs

`docs/scripts.list` also nests the list of [cve-poc-scripts](https://github.com/dhondta/cve-poc-scripts), so that its proofs of concept are installed the same way, by the CVE identifier (e.g. `tsm install cve-2018-14716` for the server-side template injection in the Craft CMS SEOmatic plugin). Most of them offer a `check` command that tells whether a target is vulnerable with a harmless marker. See the [repository](https://github.com/dhondta/cve-poc-scripts#readme) for the list of CVEs and their affected versions.

-----

## Screenshots

### Git Web Recovery

![git-web-recovery](git-web-recovery.png)

### PDF Password Bruteforcer

![pdf-password-bruteforcer](pdf-password-bruteforce.png)

### Solitaire Cipher

![solitaire-cipher](solitaire-cipher.png)

See also the [Solitaire Cipher](solitaire-cipher.md) page.

### StegoEMD

![stegoemd](stegoemd.png)

### StegoLSB

![stegolsb](stegolsb.png)

### StegoPIT

![stegopit](stegopit.png)

### StegoPVD

![stegopvd](stegopvd.png)
