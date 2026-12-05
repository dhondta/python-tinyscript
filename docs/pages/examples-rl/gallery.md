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
`clippercms-shell-uploader` | adapts ExploitDB exploit 38730 to upload a Web shell to ClipperCMS
`craftcms-seomatic-ssti` | implements ExploitDB exploit 45108 (CVE-2018-14716), a server-side template injection in the Craft CMS SEOmatic plugin 3.1.4
`evil-pickle-maker` | creates a pickle that opens a reverse shell (or runs any Python code) when unpickled
`firefox_decrypt_modified` | decrypts the passwords stored in Firefox profiles (modified version of `firefox_decrypt`)
`git-perm-recovery` | restores the file permissions under a Git repository
`git-web-recovery` | downloads a `.git` folder disclosed on a Web server
`loose-comparison-input-generator` | generates a string whose hash looks like `0e12345...`, for PHP type juggling with loose comparisons
`paddinganograph` | unhides data hidden in the padding of base32/base64 strings, optionally read from an EXIF field of an image
`pdf-password-bruteforcer` | bruteforces the password of a PDF file, given a regular expression of the password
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
`doc-text-masker` | masks metadata in the tool outputs and sessions shown in Markdown files
`get-email-origin` | parses the receivers of an email and tells where the found IP addresses come from
`oui` | returns the organization associated with an OUI or a MAC address
`pdf-preview-generator` | generates a preview image with a grid of pages of a PDF, or extracts pages as images
`pta-downloader` | downloads (and optionally compresses) course videos from PentesterAcademy
`qr-generator` | generates a QR code from a text, displayed in the terminal or saved as PNG
`stix-reports-to-pdf` | converts a (zipped) STIX XML report to PDF
`video-compressor` | compresses the videos of a folder with `ffmpeg`
`wp-log-parser` | aggregates the errors of a WordPress debug log, with their time frames and number of occurrences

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
