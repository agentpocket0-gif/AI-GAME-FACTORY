# 📖 COMPLETE ORIGINAL GAME DESIGN BIBLE (`block_juggle_cleanroom_01`)

- **Game ID**: `block_juggle_cleanroom_01` | **Genre**: `block_puzzle` | **Category**: `level_by_level` `[VERIFIED]`
- **Engine & Dynamic SDK Policy**: `Godot 4.7.2 Stable (gl_compatibility, Dynamic Target SDK 36)` (`config/android_compatibility_policy.json`) `[VERIFIED]`
- **Companion Bibles Generated**:
  1. `docs/REFERENCE_INTELLIGENCE_DOSSIER.md` (`.json`)
  2. `docs/UI_UX_BIBLE.md` (`.json`)
  3. `docs/MECHANICS_CONTRACT.md` (`docs/mechanics_contract.json`)
  4. `docs/TECHNICAL_ARCHITECTURE.md` (`.json`)
  5. `docs/ART_DIRECTION_BIBLE.md` (`.json`)
  6. `docs/ASSET_LICENSE_MANIFEST.md` (`.json`)

## 1. Core Gameplay Loop
- **Second-to-Second**: Choose one of three pieces, place it legally on an 8x8 board, and clear completed rows or columns.
- **Minute-to-Minute**: Complete varied original finite levels with fair difficulty increases, combo scoring and clear feedback.
- **Session-to-Session**: Resume saved progress, unlock rewards, and complete a finite 30-level campaign; there is no endless-map structure.

## 2. Retention Architecture (0–60s, 5–15m, 15–30m, 30m+)
- **First 60 Seconds**: Interactive placement tutorial, visible legal-placement guidance, and a complete first puzzle.
- **5–15 Minutes**: Introduce new original piece combinations and board patterns while teaching row and column clears.
- **15–30 Minutes**: Increase challenge with distinct board layouts and score goals.
- **30+ Minutes**: Finish the finite level campaign and replay levels for improved scores.
