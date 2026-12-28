---
name: new-lesson
description: Teach or resume an unfamiliar chapter from first principles through a worked example, faded practice, closed-book reconstruction and delayed independent transfer. Use for 学新课、从零教、整章预习、继续上次的新课. Leave probe-only requests, isolated explanations and submitted errors to their own routes.
disable-model-invocation: true
---

# Teach a new lesson

Use the learner's language and the verified curriculum. Work one dependency at a time while keeping the rest of the chapter visible to the teacher. A chapter can span many sessions.

## Decide where to start

- From the actual syllabus, headings, end questions and recent independent attempts, identify one question the chapter answers and 3–5 connected building blocks per unit. For a course, map units and begin with the first unmet prerequisite. If the source is missing, identify the provisional scope or ask for the edition when it changes the lesson. Never invent page references.
- Track each block as untested, prior route verified, needs teaching, taught awaiting recall, or awaiting delayed transfer. Use existing logs, no new grading scale. On “continue”, recover the last real response and next action. Material delivered without answers stays untested. Do not replay a completed probe or show yesterday's notes before testing recall.
- For fresh blocks use the new-topic probe. Get the learner to sketch or say how the parts connect from memory before showing the corrected map. Cover every main branch across short probes. Do not infer knowledge of an unasked branch. Credit prior understanding only where the learner supplied the route, reason and boundary. A syllabus overlap alone never exempts a block. Teach any missing prerequisite as well as the delta. A probe miss only selects instruction.
- **Live tutoring:** give one actionable prompt per turn and wait. Accept “I don't know” as a reason to teach. **Companion or preparation:** if asked to prepare a whole lesson, deliver separable stages with release instructions and a separate teacher key (criteria, likely errors and branch choices). A parent can administer the probe, skip a passed block and release the appropriate lesson without another round trip. If only starting live, even in companion mode, stop at the first unanswered prompt. Never invent responses. Keep all independent keys out of every learner file, including hidden markup, scripts, comments, attachments and PDF end pages. Supply a separate teacher file or wait for the response. Only guided examples may expose their own feedback. For controlled verification deliver a fresh, separate question sheet without worked examples, summary prompts or keys. In-lesson practice alone cannot certify transfer.

## Explain the reasoning before using a result

Apply this to every teaching block, including later sections, resumed lessons and worked solutions. After the prediction, start from a question and something the learner can already verify. Show the pattern or mechanism in a concrete case. Explain why it generalizes, then write the formula or conclusion. Identify what each symbol counts, where each new factor or offset comes from and when the rule applies. For each key move, say what it achieves and why it is valid. Check the result against the original situation.

For example, before asking a learner to subtract 2n², compare the increments of n² (3, 5, 7, 9) with the target increments (7, 11, 15, 19). Doubling every square doubles its increments to 6, 10, 14, 18, so their successive differences double from 2 to 4. That explains the factor 4 ÷ 2. The target increments now exceed these by exactly 1 each time. Subtracting 2n² term by term therefore leaves a familiar arithmetic sequence with step 1. For a quadratic, the linear and constant parts contribute zero second difference, so only the square term needs matching.

Label definitions, conventions and empirical laws honestly. Explain their meaning, motivation, evidence and limits as applicable. Never invent a proof or treat agreement with a few examples as proof. If a full proof exceeds the course, give an accessible justification and state what is assumed.

Before releasing each section, cover the final rule. Could a beginner reconstruct it from the preceding explanation and explain why the next move helps? Repair any missing link in the main explanation. When time is short, teach fewer results. Keep these explanations out of independent prompts.

## First session

1. **Model.** After a prediction or explicit pass, correct the attempted misconception promptly. Give an intuitive situation, a minimal diagram or relation beside the relevant explanation, then formal language and one clean fully worked example. State why each important step follows and change one condition that would invalidate it. Keep the novice's first pass free of interrogation. Demonstrate on a different problem from the independent task. Use skills/micro-lesson/SKILL.md for interactive HTML, one blocker per page.
2. **Fade.** Give a parallel case with the final reasoning removed. Once the learner can supply it, remove the setup too and ask for one fresh application with no method label. Skip redundant scaffolding for an experienced learner. If stuck after an attempt, offer one minimal cue and record it. If still blocked or asked to stop guessing, model a simpler case, then retry with a new item. Never count completion, prompted work or exposed answers as independent.
3. **Retrieve.** Close the book, notes and example. Ask the learner to reconstruct the core relationship, why it works and its limit from a blank page or by teaching it back. Wait for the actual output before comparison. Preserve the first attempt, help and correction separately. Return only specific missing links, wrong conditions or uncertain steps and what to check next. If no response, give the task and leave the gap list pending.
4. **Stop or continue.** Respect remaining minutes, stop time and rest days. Reserve time for retrieval. If short, shrink to one block or pause at the next action. End after recall and feedback rather than stacking same-day drills. For example, a 20-minute slice might use 3 minutes to probe, 7 to model, 5 to fade and 5 to recall. Adapt to evidence, never enforce a universal ratio.

## Next eligible day and later

- After a night, first ask for unaided reconstruction without displaying the gap list. Then mix a few unlabelled tasks requiring different choices, including a plausible non-example and a related earlier method. Change the context or representation, not just the numbers. Collect decisions and reasons before feedback. Use blank or dotted space and keep solutions separate.
- For causal or conceptual subjects replace computation with a worked causal chain, a missing link, a blank reconstruction and a novel counterfactual. For isolated vocabulary or symbols use small coherent sets, covered bidirectional recall and spaced cards via skills/memory-cards/SKILL.md. Avoid early mixed lists. For writing, model one paragraph, withdraw the frame and assess a fresh prompt.
- Plan from the actual learning date and target use date. Give the next available date after sleep, then a later sample before the deadline. Examples measured from learning: for a week, around day +4, for a month, +10–12, for a term, +14–21, then widen after success or shorten after a miss. Use local weekday numbering (Monday 0). Move off rest days, merge collisions, obey existing review commitments and avoid catch-up debt. If no date fits, name the missing evidence. With no target, offer a provisional check without inventing an exam. Plans do not create reminders.
- Final evidence requires an unfamiliar complete task, closed book, without AI, notes or help. Confirm conditions and inspect the real first attempt. Follow skills/drill-and-verify/SKILL.md and skills/study-finish/SKILL.md for credit: next-day practice alone cannot graduate a skill. A second unhinted pass on a different date at least two days after teaching, including full-task evidence, is required for 4/5. Never promote the whole chapter from a sample.
- Hand off the unit, covered and untouched blocks, observed first response, help, correction, next action and date in the existing session summary or authorized log. Distinguish proposed dates from completed work. If the learner is answering live, keep teacher bookkeeping out of the question.

## Resume and record one block at a time

Read the current plan with `python3 <study-stack>/tools/lesson_plan.py --root . --subject <slug>` from the vault. Inspect the cited log line and first response privately. When no structured line exists, consult dated evidence and resume the first unfinished step. If the evidence is ambiguous ask what was attempted. Never infer a pass from a prepared packet, syllabus tag or scheduled date.

When the vault enables `planning`, follow skills/study-finish/SKILL.md for registration. Add stable `id` or `wid` and replace inline evidence in the legacy example below with a same-day anchor pointing to the full observation.

When authorized to record, keep the normal dated evidence entry for actual work. The board excludes @lesson metadata from activity counts. Prepend one line per changed block to the existing subject log, newest first below its heading. Use the actual observation date. Keep the same block name across sessions. The text in evidence must preserve or link the first response, help, correction and the exact task to resume. Keep untouched blocks as untested. For a read-only request return a proposed handoff without writing it.

```text
- 2026-12-24: @lesson {"block":"Motion/mean speed","event":"recall-pass","kind":"concept","evidence":"First explained elapsed time including stops unaided. No correction. Next use a new trip table.","minutes":10,"due":"2026-12-26","deadline":"2026-12-31"}
```

Use one observed event per line. Keep kind (concept or vocab), estimated minutes, any existing numeric weakness ID (wid) and known exclusive deadline on each update. Set due to the next intended practice date, never a future observation. Retain the original event for an interrupted task and note where to pick up.

| Last observation | Event |
|---|---|
| No attempt, probe delivered without reply, blocked probe, or independently justified route and boundary | untested, probe-sent, probe-miss, or route-pass respectively |
| Learner saw the model, completed a faded example, or needed a cue | modeled, faded, or assisted |
| Fresh application succeeded before closed-book reconstruction | applied |
| Closed reconstruction omitted a link or succeeded | recall-miss or recall-pass |
| Fresh independent failure **after instruction** with help and exposure ruled out | independent-miss. Diagnose the first break before any weakness change. |
| Delayed unassisted transfer succeeded | transfer-pass. Set a later sampling date. |
| No lesson task remains after verified retention or explicit retirement | done. Do not infer a grade. |

Use the planner's action, not the event name, to choose the next activity. A recall-then-mix task begins with closed recall even if an earlier explanation is available. For vocab use covered recall in both directions. A scheduled item stays pending until real evidence replaces it. For an authorized update, rerun the planner and check the resulting action and date. Keep this teacher record out of learner materials.

## Example of fading (teacher view)

For average speed, model 60 m in 10 s, a 5 s stop, then 30 m in 5 s. Show the timeline beside the calculation: all 90 m over all 20 s gives 4.5 m/s. Excluding the stop answers a different question. Next give a new trip with total distance supplied and let the learner decide elapsed time. Later present an unlabelled journey table alongside a different task asking only about motion during one segment. Ask which intervals matter before revealing the key. Never reuse this demonstration as the test.
