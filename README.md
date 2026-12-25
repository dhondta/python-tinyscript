<p align="center" id="top"><img src="https://github.com/dhondta/python-tinyscript/raw/main/docs/pages/img/logo.png"></p>
<h1 align="center">TinyScript <a href="https://twitter.com/intent/tweet?text=TinyScript%20-%20Devkit%20for%20quickly%20building%20CLI%20tools%20with%20Python.%0D%0APython%20library%20with%20many%20features%20for%20writing%20short,%20simple%20and%20nice-looking%20CLI%20tools.%0D%0Ahttps%3a%2f%2fgithub%2ecom%2fdhondta%2fpython-tinyscript%0D%0A&hashtags=python,programming,devkit,console,cli,tools,ctftools"><img src="https://img.shields.io/badge/Tweet--lightgrey?logo=twitter&style=social" alt="Tweet" height="20"/></a></h1>
<h3 align="center">Make a CLI tool with very few lines of code.</h3>

[![PyPi](https://img.shields.io/pypi/v/tinyscript.svg)](https://pypi.python.org/pypi/tinyscript/)
[![Python Versions](https://img.shields.io/pypi/pyversions/tinyscript.svg)](https://pypi.python.org/pypi/tinyscript/)
[![Read The Docs](https://readthedocs.org/projects/python-tinyscript/badge/?version=latest)](https://python-tinyscript.readthedocs.io/en/latest/?badge=latest)
[![Build Status](https://github.com/dhondta/python-tinyscript/actions/workflows/python-package.yml/badge.svg)](https://github.com/dhondta/python-tinyscript/actions/workflows/python-package.yml)
[![Security](https://github.com/dhondta/python-tinyscript/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/python-tinyscript/actions/workflows/security.yml)
[![Coverage Status](https://raw.githubusercontent.com/dhondta/python-tinyscript/coverage-badge/docs/coverage.svg)](#)
[![License](https://img.shields.io/pypi/l/tinyscript.svg)](https://pypi.python.org/pypi/tinyscript/)

This library is aimed to provide useful features and helpers in order to shorten the number of required lines of code for writing simple and nice-looking command-line interface tools. It is based on `argparse` and is considered a **development kit**, on the contrary of popular **frameworks** like [`cement`](https://builtoncement.com/), [`click`](https://click.palletsprojects.com) or [`docopt`](http://docopt.org), as it is not aimed to reinvent the wheel in yet another paradigm.

```sh
pip install tinyscript
```

## :bulb: Philosophy

This library is built with the DRY (*Don't Repeat Yourself*) and KISS (*Keep It Stupid Simple*) philosophies in mind ; the whole machinery of Tinyscript holds in its **star import** (`from tinyscript import *`) and its **initialization** (with the `initialize` function).

It is aimed to shorten required code by setting a few things while loaded:
- a [*proxy* parser](https://python-tinyscript.readthedocs.io/en/latest/internals.html#proxy-parser) (coming from the star import) collects arguments definitions and formats help at initialization, preventing from rewriting the whole bunch of code needed to declare an [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#example) (and define its epilog, and so forth)
- a [main (colored) logger](https://python-tinyscript.readthedocs.io/en/latest/internals.html#pre-configured-colored-logger) is preconfigured and can be tuned through two constants so that we don't care for writing a bunch of code needed to configure logging
- [preimports](https://python-tinyscript.readthedocs.io/en/latest/internals.html#pre-imports) (while a bit anti-Pythonic, we confess) of common libraries also reduces the quantity of code required
- among these, some [modules are enhanced](https://python-tinyscript.readthedocs.io/en/latest/enhancements.html) with new functions and classes that are not natively foreseen

Leveraging this allows to create very short scripts with **only the real code that matters**, reducing the code to be rewritten to create efficient, nice-looking and sophisticated CLI tools.

Note that, while star imports should be avoided according to Python's style guide (see [PEP8](https://pep8.org/#imports)), it is deliberately extensively used and covering a huge scope in order to shorten code length. This "anti-pattern" pays off after creating a few tools, when we can realize it shortens parts of the code that are often repeated from a tool to another (e.g. for shaping tool's help message).

## :sunglasses: Usage

It is designed to be as simple and straightforward to use as possible. In order to learn and use it, you only need your browser (for consulting the documentation), a text editor and a good Python Interpreter (e.g. [IDLE](https://docs.python.org/3/library/idle.html)) for using auto-completion or an IDE like [PyCharm](https://www.jetbrains.com/pycharm/) to get helpers suggested.

The point is that you will use:
- [features](https://python-tinyscript.readthedocs.io/en/latest/utility.html), enabled by setting flags in the "master" function called `initialize`
- [helpers](https://python-tinyscript.readthedocs.io/en/latest/helpers.html), grouped under the "master" submodule called `ts`
- [reporting](https://python-tinyscript.readthedocs.io/en/latest/reporting.html) objects from the global scope

Please see the [example tools](#mag-example-tools) herebelow for examples of usage of features, helpers and reporting.

## :fast_forward: Quick Start

### Create from template

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/pages/demos/create.svg"></p>

### Edit source

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/pages/demos/edit.svg"></p>

### Run your tool

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/pages/demos/run.svg"></p>

## :mag: Example tools

### Security

- [AppMemDumper](https://github.com/dhondta/AppmemDumper) (Windows forensics)
- [Bots Scheduler](https://github.com/dhondta/bots-scheduler) (Web security services job scheduler)
- [CertChecker](https://gist.github.com/dhondta/e6d1c8da04bb5993dba1d781028a8523) (TLS certificate checks)
- [ClipperCMS Shell Uploader](https://gist.github.com/dhondta/358393ce9ffed7b86254afd730174780) (Web shell upload exploit for ClipperCMS 1.3.0)
- [CredsVault](https://gist.github.com/dhondta/cdc176543d95f870d8c58d894924a7e7) (encrypted storage of API tokens and secrets)
- [CVE PoC Scripts](https://github.com/dhondta/cve-poc-scripts) (proofs of concept for CVEs)
- [DroneSploit](https://github.com/dhondta/dronesploit) (startup script)
- [Evil Pickle Creation Tool](https://gist.github.com/dhondta/0224d42a6f9dde00247ff8646f4e89aa) (Python evil pickle generation tool)
- [FileCarver](https://gist.github.com/dhondta/4fbd6657a68e182a524c2e98138f3aa1) (file recovery from raw data)
- [Firefox Decrypt (modified)](https://gist.github.com/dhondta/2e4946f791e5860bdb588d452b5b1570) (Firefox-Decrypt with dictionary attack support)
- [Git Web Recovery](https://gist.github.com/dhondta/7511710facb5eecc575e133ec60ed87c) (download of a .git folder disclosed on a Web server)
- [HashAuditor](https://gist.github.com/dhondta/69d2a9f2dfc98c03c28479d1adac38ad) (file integrity check against a baseline)
- [IOCExtractor](https://gist.github.com/dhondta/afd6ebedab062b4de90c9620dce6b3e6) (extraction of indicators of compromise)
- [JWTInspector](https://gist.github.com/dhondta/d97db2da6f5ab6a994b1b06034d32567) (JSON Web Token analysis, bruteforce and forgery)
- [LogSentinel](https://gist.github.com/dhondta/c42e70385024678292bb2329dad9b030) (log monitoring and alerting)
- [Malicious Macro Tester](https://github.com/dhondta/malicious-macro-tester) (malicious VB macro detection)
- [MaskCracker](https://gist.github.com/dhondta/c5c3b5f6fb366f57025cddca6eb6614d) (password hash cracking with masks, regular expressions or wordlists)
- [MetadataScrubber](https://gist.github.com/dhondta/b4bf80a2b9b1fd08c6523acf487f4b06) (metadata removal from images, PDFs and Office files)
- [Paddinganograph](https://gist.github.com/dhondta/90a07d9d106775b0cd29bb51ffe15954) (base32/64 padding-based steganography)
- [PDF Passwords Bruteforcer](https://gist.github.com/dhondta/efe84a92e4dfae3b6c14932c73ab2577) (bruteforce tool)
- [PortSweeper](https://gist.github.com/dhondta/e8617eb82199b004e73e1184cce45fea) (TCP connect scanner)
- [Solitaire Cipher](https://gist.github.com/dhondta/1858f406fc55e5e5d440ff26432ad0a4) (encryption)
- [StegoBPCS](https://gist.github.com/dhondta/a48aa7aa40b431991266aa6922f0f536) (Bit-Plane Complexity Segmentation)
- [StegoEMD](https://gist.github.com/dhondta/7a7339eb5f5de61c6bd1365ace6e1581) (Exploiting Modification Direction)
- [StegoHS](https://gist.github.com/dhondta/93f678e4981bcad359250c15c249bd1c) (Histogram Shifting)
- [StegoLSB](https://gist.github.com/dhondta/d2151c82dcd9a610a7380df1c6a0272c) (Least Significant Bit)
- [StegoLSBMR](https://gist.github.com/dhondta/f734e4ee915ff426f0021c986384aac0) (LSB Matching Revisited)
- [StegoPalette](https://gist.github.com/dhondta/0ed2342f673c60047481b8c97536627d) (palette-based image steganography)
- [StegoPIT](https://gist.github.com/dhondta/30abb35bb8ee86109d17437b11a1477a) (Pixel Indicator Technique)
- [StegoPPM](https://gist.github.com/dhondta/3ec05a389d464fd726a7dbead2e018e0) (Pixel Pair Matching)
- [StegoPVD](https://gist.github.com/dhondta/feaf4f5fb3ed8d1eb7515abe8cde4880) (Pixel Value Differencing)
- [StegoSudoku](https://gist.github.com/dhondta/5b2518bb25750d97dc8aa89367d6e820) (Sudoku reference matrix)
- [STIX Report Generator](https://gist.github.com/dhondta/ca5fb748957b1ec6f13418ac41c94d5b)
- [WLF (Word List Filter)](https://gist.github.com/dhondta/82a7919f8aafc1393c37c2d0f06b77e8)

### Utils

- [Audio Assembler](https://gist.github.com/dhondta/8b3c7d95b056cae3505df853a098fc4f)
- [BulkRenamer](https://gist.github.com/dhondta/b0a9750fc1900d6fa942548c61b132bb) (template-based file renaming)
- [ConfigConverter](https://gist.github.com/dhondta/cb0365ea91c332a97415703f049cc39b) (INI, JSON, TOML and YAML conversion)
- [CronExplainer](https://gist.github.com/dhondta/4f6b5d6fc20c84b360b25c3aa7d65700) (cron expressions in plain English)
- [DiskUsageReport](https://gist.github.com/dhondta/3dc27454d0ee78b21dd008d60e8132df) (largest files and folders, duplicates)
- [Documentation Text Masker](https://gist.github.com/dhondta/5cae9533240471eac155bd51593af2e0)
- [DotfilesLinker](https://gist.github.com/dhondta/c3bc7731e77f80078b685e3fe6d23b25) (symbolic links to a dotfiles repository)
- [Email Origin](https://gist.github.com/dhondta/9a8027062ff770b2aa5d8422ddd78b57)
- [Git Permissions Recovery](https://gist.github.com/dhondta/33992b6b2c68563b698baded4736ecf1) (file permissions restoration in a Git repository)
- [Loose Comparison Input Generator](https://gist.github.com/dhondta/8937374f087f708c608bcacac431969f) (PHP Type Juggling)
- [OUI/MAC Organization Finder](https://gist.github.com/dhondta/54238677f1979c137a90a6da351f9337) (organization lookup from an OUI or MAC address)
- [PDF Preview Generator](https://gist.github.com/dhondta/f57dfde304905644ca5c43e48c249125)
- [PentesterAcademy Downloader](https://gist.github.com/dhondta/f47b63d36decf151e5cf23abba613b63) (course videos download)
- [Pomodoro](https://gist.github.com/dhondta/601a73b71cf18d2f627af384b7eb512c) (terminal timer)
- [ProjectTODO](https://gist.github.com/dhondta/e9b5ddf3825d6d1f6b932553b2365f49) (TODO and FIXME comments listing)
- [QR Generator](https://gist.github.com/dhondta/62192a8d1ba8a5ca0335cd4b35ff2cfe) (QR codes in the terminal or as images)
- [Recursive Compression](https://github.com/dhondta/recursive-compression)
- [ReleaseChecker](https://gist.github.com/dhondta/039a2d07989438577536e008ed20605f) (Python package versions in the repository, on PyPI and installed)
- [Video Compressor](https://gist.github.com/dhondta/f47b63d36decf151e5cf23abba613b63) (ffmpeg wrapper for compressing the videos of a folder)
- [WebGrep](https://github.com/dhondta/webgrep) (Web text search)
- [WordPress Debug Log File Parser](https://gist.github.com/dhondta/6c133993e870fae79845a0e84e5cf15d) (errors aggregation)
- [Zotero CLI](https://github.com/dhondta/zotero-cli)

<p align="center"><a href="#top"><img src="https://img.shields.io/badge/Back%20to%20top--lightgrey?style=social" alt="Back to top" height="20"/></a></p>
