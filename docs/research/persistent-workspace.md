# Persistent research workspace

The canonical checkout is in the user's Documents workspace, not `/private/tmp`.
The temporary checkout was partially cleared overnight on 11 December 2026;
its working-tree files and some Git objects disappeared. The branch was
recovered from GitHub and cloned to the persistent location. Run `git fsck`
there after a recovery or transfer.

Private native Glyphs captures, frozen OFL binaries, independent-font
instances and intermediate experiment inputs are stored in the sibling
`OptiKern-research-data` directory. This is intentionally outside Git.
Its `SHA256-MANIFEST.json` records every file's relative path, byte count and
hash. The initial transfer copied and checked **217 files, 252,914,815 bytes,
zero mismatches**. Original authored `.glyphs` source files remain at their
user-owned source locations; the archive stores derived private captures and
test binaries, not a backup of all authored source files.

Check integrity from the repository root:

```sh
python3 scripts/verify_research_data.py --data-dir ../OptiKern-research-data
git fsck --full --no-reflogs
```

When a new experiment needs durable inputs, copy them into the external data
directory and update the manifest after checking source and destination
hashes. Put code and publishable aggregate results in Git, then commit and
push the research branch. A local `.venv` is ignored and can be reconstructed
with `python3 -m venv .venv` and `pip install -r requirements-research.txt`.
Do not use the archived private captures as a source of licensed public font
files for redistribution.
