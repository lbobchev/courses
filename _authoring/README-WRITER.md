# Spec: turn NOTES.md into README.md (one module)
Input: <module>/NOTES.md. Output: <module>/README.md (same folder). Then delete NOTES.md.
The README is the product page AND the lesson of a module that is sold alone. Do not add facts that are not in NOTES.md. Do not drop facts, code or sources.
Write in ASD-STE100 Simplified Technical English style: one idea per sentence, max 20 words per instruction, max 25 per description,
active voice, imperative for steps, present/simple past/simple future tense, keep articles, no idioms, no Latin abbreviations (write "for example").
Code blocks, commands, identifiers, file names, versions and URLs: copy exactly, never change them.
Layout (exact):
# <title>
> **Level:** … · **Time:** … · **Tested with:** …
## What you will build
## What you will learn          (bullets from Learning outcomes)
## Before you start             (Prerequisites (skills) + Setup, setup as a numbered list)
## <one H2 per Theory outline section, in order, with its code snippets>
## Coming from another language (only if NOTES has it)
## Project tasks                (numbered; task n = TODO(n))
## Run the tests
## Common mistakes
## Going further
## Verification status          (copy the Verification section; keep every NOT RUN line)
## Sources                      (every URL; say which facts each one checks; add the line: "Content without a source is the author's own design.")
Never mention other modules, a course order, or C#.
