# OptiKern workspace rules

- Use this repository's persistent checkout at
  `/Users/denis/Documents/ChatGPT/SerebroCode/OptiKern` as the working copy.
  `/private/tmp` is scratch space and can be partially cleared overnight.
- Private research inputs live outside Git in the sibling
  `OptiKern-research-data` directory. Do not commit glyph outlines, raster
  captures, authored source fonts or generated font binaries.
- Commit reproducible experiment code and derived aggregate reports to
  `research/mathematical-model`; push completed research. Keep `main` and the
  installed Glyphs instrument unchanged until a candidate passes the
  documented independent and visual validation gates.
- Before relying on the private inputs, run
  `python3 scripts/verify_research_data.py --data-dir ../OptiKern-research-data`.
  Add new durable inputs to its SHA-256 manifest. Do not leave the sole copy
  of any required result in `/private/tmp`.
- Use `.venv` for local computations; it is ignored by Git and can be rebuilt
  from `requirements-research.txt` if needed.
