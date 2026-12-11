# Persistent research workspace

The canonical checkout is in the user's Documents workspace, not `/private/tmp`.
The temporary checkout was partially cleared overnight on 11 December 2026;
its working-tree files and some Git objects disappeared. The branch was
recovered from GitHub and cloned to the persistent location. Run `git fsck`
there after a recovery or transfer.

Private native Glyphs captures and intermediate experiment inputs are stored
in the sibling `OptiKern-research-data` directory. This remains outside Git.
Its `SHA256-MANIFEST.json` records every file's relative path, byte count and
hash. The initial transfer copied and checked **217 files, 252,914,815 bytes,
zero mismatches**.

Exact test fonts are now also committed to the **private** sibling Git
repository `OptiKern-research-fonts`: the frozen 46, independent eight,
four current authored `.glyphs` sources and 39 authored test exports.
The [source registry](font-sources.md) links every file and its original
upstream source where known. This is a new backup of current authored source
files; it is not proof that Charot matches every historical capture.

Check integrity from the repository root:

```sh
python3 scripts/verify_research_data.py --data-dir ../OptiKern-research-data
python3 ../OptiKern-research-fonts/verify.py
git fsck --full --no-reflogs
```

When a new experiment needs durable inputs, copy them into the external data
directory and update the manifest after checking source and destination
hashes. Add new exact font inputs to the private font repository and its
manifest. Put code and publishable aggregate results in public Git, then commit
and push the research branch. A local `.venv` is ignored and can be reconstructed
with `python3 -m venv .venv` and `pip install -r requirements-research.txt`.
Do not use the archived private captures as a source of licensed public font
files for redistribution.
