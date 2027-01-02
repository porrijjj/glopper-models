# Generated pictures

Covers prompting, editing, checking against real pictures and reviewing AI-generated or AI-edited reference views and surfaces. User-given pictures always outrank generated ones.

## Generating or editing

Use your own image tools when your plan includes them; otherwise gather photos, drawings or models, or draw views in code, unless the user picks a generator. Label generator inputs with the **Generation** role.

- Request all needed angles in the first prompt so views stay consistent.
- When editing an image, attach it and describe only the single change in one or two sentences; on retries, return to the original so errors do not compound.
- Use the subject's own left and right, never the picture's: from the front their left is on our right, from behind on our left, facing our left shows their left side, and facing our right shows their right side. Use this for prompting and for tracing one-sided features.

## Compare with real pictures

A generated picture can look convincing and still be unbuildable. Do this for every generated or AI-edited picture the model is shaped from, and for generated surfaces in Materials:

1. **Place beside real pictures:** put each beside real pictures of the same sort of thing, same side and size, part by part (for invented subjects, pick the closest real thing per part, like hide, horn or hinge). Save clean pairs with no comments on them.
2. **Name what looks off in plain words:**
   - **Painted detail:** fine strands or lines with no form a surface could follow.
   - **Loose ends:** locks, folds or straps starting or ending nowhere, merging or swapping sides.
   - **Repeating pattern:** the same curl, fold or plate repeated again and again.
   - **Views that disagree:** different counts, sizes or flow across views.
3. **Measure sizes:** compare the outline against `notes.md` lengths and record which wins where they differ. For front and side views made from a user's angled face picture, follow the projection steps under "References" in [Faces: clay](faces-clay.md).
4. **Fix, replace or narrow:** a picture with such faults, or looking worse or harder to build than real ones, is no **Construction** view for that part. Fix it, replace it, or narrow it to mass only and write the rest as chosen guesses (user-given pictures stay regardless of faults).

Record what looked off, what you did and what each picture may be used for, part by part, in `notes.md` (or `material-notes.md` in Materials). Attach comparison pairs and record tools and sources with `--file-info` ("unknown" is fine when unknown). In Reference, record `generated-pictures-hold-up` with the pairs as evidence (without generated pictures, state that in one line); Materials has no such validation. On generated turnarounds, trust a clay fault only when nearby angles agree.

**Check:** Compare every crop, generated or edited view against user originals, tracing one-sided features by the subject's own left and right (check hair and neck on angled originals too). Run the real-picture comparison and measurements before reading maker findings, following several locks, folds or straps across views. If the maker left out the comparison, make it yourself. Fail only a fault nobody dealt with, however good the whole looks.

## Materials

Generated surface pictures bring their own light: strip cast shadows, highlights and one-sided brightness out of the color map, and look for sides that do not match.

**Check:** Inspect generated surfaces for light painted into the color and for sides that disagree.
