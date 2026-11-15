# USER ORDER & MULTI-PAGE RESEARCH DOCUMENTS

## 1. ORDER.md INSTRUCTIONS:
# MY STUDIO ORDER FILE (V5.0)
GAME_ID: block_juggle_cleanroom_01
MODE: new_game
CATEGORY: level_by_level
GENRE: block_puzzle
USE_REA: false
PLAYSTORE_REFERENCE_LINK: https://play.google.com/store/apps/details?id=com.block.juggle
REFERENCE_APK_PATH:
AUTHORIZED_REPO_PATH:
REFERENCE_VIDEOS:

## CLEAN-ROOM IP REQUIREMENTS
Study the reference only to understand its broad, observable game loop, control response, pacing, challenge curve, scoring/progression rhythm, feedback quality, and overall polish target. Then create a distinct original game implementation.

Do not copy the reference game's source code, assets, artwork, sounds, music, branding, names, text, level layouts, exact UI compositions, or other distinctive expressive content. Do not extract or reuse proprietary files. Create original game rules and level data, original visual identity and interface, original audio, and original code. Keep the result clearly separate from the reference's identity.

## PROMPT
Build a complete, production-quality, mobile-first 3D-look block puzzle game in Godot 4.7.2. Use a level-by-level progression model. Match the reference's broad functional gameplay loop, intuitive input feel, satisfying feedback cadence, progression pace, challenge ramp, and polish standard as closely as possible while keeping all implementation, puzzle content, visuals, audio, names, and presentation original and clean-room.

The studio must independently determine and document the reference's high-level mechanics before implementation. Build a fully playable original game with a clear tutorial, meaningful level progression, varied original puzzle layouts, fair difficulty increases, responsive touch controls, clear scoring and completion feedback, save/resume support, polished transitions and animations, accessible UI, and robust handling of failure, retry, pause, and level completion. Do not use an endless-map structure; this is a finite, level-by-level game.

Preserve the V5 production pipeline and its required QA gates. Use Godot 4.7.2 Stable, the existing xvfb-run virtual display and Movie Maker QA capture using --write-movie, and the existing Step 0 cleanup that frees 25+ GB while keeping the Android SDK and NDK intact. Do not weaken or bypass automated tests, security checks, clean-room checks, build verification, or release-signing checks.

