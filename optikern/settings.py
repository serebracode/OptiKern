"""Defaults for the Glyphs test build; benchmark baselines stay unregularized."""
RASTER_SIZE = 80
DEFAULT_STRENGTH = 35
# Selected on frozen corpus, all 20 leave-one-design-family-out folds chose 2.0.
# This is fitted to author kerning, not a universal perceptual constant.
MOVEMENT_WEIGHT = 2.0
