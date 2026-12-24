---
name: principle-no-spoiler-before-attempt
description: Require prediction before revealing explanations, and keep independent practice completely free of hints, placeholders, or pre-drawn constructions.
disable-model-invocation: true
---

# Principle: No Spoiler Before Attempt

A diagram already covered in dashed auxiliary lines—or a practice box pre-filled with a hint—tests reading comprehension instead of independent problem solving.

## Rules

- **In teaching**: start Step 0 on a clean figure and require an explicit prediction (`.predict-gate`) before unlocking Step 1.
- **In practice**: keep answer boxes blank or dot-grid (`.dot-pad`), with zero `placeholder` text, zero suggested replies, zero model names in headers, and zero pre-drawn auxiliary lines.
- Put independent keys in a separate teacher artifact. Check source and print output for disclosures. `tools/build_lecture.py` checks structural markers, not the meaning of arbitrary text.
