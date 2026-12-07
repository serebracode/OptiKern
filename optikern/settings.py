"""Defaults for the Glyphs test build; benchmark baselines stay unregularized."""
RASTER_SIZE = 80
DEFAULT_STRENGTH = 35
# Selected on frozen corpus, all 20 leave-one-design-family-out folds chose 2.0.
# This is fitted to author kerning, not a universal perceptual constant.
MOVEMENT_WEIGHT = 2.0

# Bounded correction for sustained facing-envelope corridors; see white-space-rhythm.md.
WHITE_SPACE_WEIGHT = 0.0
MODEL_REVISION = "directional-field-baseline-v3"
