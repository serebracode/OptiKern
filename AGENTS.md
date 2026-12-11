# OptiKern workspace rules

- Use this repository's persistent checkout at
  `/Users/denis/Documents/ChatGPT/SerebroCode/OptiKern` as the working copy.
  `/private/tmp` is scratch space and can be partially cleared overnight.
- Exact font inputs are versioned in the **private** sibling Git repository
  `OptiKern-research-fonts`; see `docs/research/font-sources.md`. Keep source
  outlines and binaries out of this public repository. Private research
  captures and other non-font data remain in `OptiKern-research-data`.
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
