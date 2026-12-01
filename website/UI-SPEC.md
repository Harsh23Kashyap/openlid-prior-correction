# UI spec: prior correction for OpenLID

## Audience and job

Readers are researchers in multilingual NLP, starting with the paper's authors, plus an admissions reader who skims. In one visit the page has to answer three things: what the paper showed, how close our replay came, and what dividing by the training prior changed. A reader should also be able to open one real FLORES-200 devtest line and see why its label did or did not change.

## Visual direction

The object is a sorting case. OpenLID takes each line and drops it into one of 201 language compartments, and the training prior tilts which compartment a line falls into. The page borrows from a wooden letter-sorting case: warm grey-brown neutrals, and small brass label holders for language codes. Brass is the accent. It is used only on the selected case, on the one number that carries the result and on the edge of a code holder. Everything else stays in the neutral ramp.

- Character: exact, unhurried, a little warm.
- World: a sorting case with brass card holders and printed code labels.
- Moment: the line inspector, where one sentence's candidate languages sit in two columns, the model's order and the prior-corrected order.
- Signature: the brass label holder. Every language code (yue_Hant, zho_Hant, arb_Arab) is set in Menlo inside a small holder with a brass left edge, the same way on the first screen, in the chart notes and in the inspector.

## Type pairing

- Headings and labels: Optima, with Avenir Next and the system sans as fallbacks. Weights 400 and 500 only.
- Body text: Iowan Old Style, with Charter and Georgia as fallbacks, 1.6 line height, measure capped near 68ch.
- Language codes and figures in the evidence lists: Menlo, tabular figures.
- Sizes from one scale in rem (0.875, 1, 1.25, 1.563, 2.0), so the 200% and 250% text checks scale everything together.

## Palette with contrast

Light: page #f6f4ee, raised surface #ece8dc, text #1f1d17 (15.32 to 1 on the page), secondary text #4f4b40 (7.91 to 1), muted text #6b665a (5.2 to 1), accent brass #c4a81c used as a fill with #1f1d17 text on it (7.19 to 1), and right and wrong marks in #2f5e3a (6.86 to 1) and #8b2f2f (7.5 to 1).

Dark: page #191813, raised surface #24221b, text #ece8dc (14.51 to 1), secondary #b7b1a2 (8.32 to 1), muted #9a9485 (5.88 to 1), brass #d2b83a as a fill with #191813 text (9.02 to 1), marks #8fc79b and #e39a8f.

Hairlines are the text colour at 12% opacity. The brass accent is never used as text on the light page (2.13 to 1); it appears only as a fill or an edge. Every pair is listed in palette.json and checked by `python3 -m prt contrast`.

## Spacing

A 4px base with steps of 0.5, 1, 1.5, 2, 3 and 4 rem. Gaps inside a group are smaller than gaps between groups. Section headings get 3rem above and 0.5rem below. Cards in the inspector share one padding of 1.5rem.

## Layout archetype

A sorting-case sheet. The first screen holds the question, the paper's result and our replay, the extension's result with its denominator, one saved line as a code-holder card, and one action (open the line inspector). Below it come the paper half and our half as two labelled sections, one interval strip, the line inspector, and closed disclosures for the reproduction, extension, application, methods and limits, evidence, and sources and licenses. On phones every row stacks into one column; `.stack-grid` and `.pair-list` from base.css keep label and value pairs readable at 250% text.

## Signature visualisation

The line inspector shows one real devtest line: the sentence in its own script and direction, its gold label, then two ordered columns of candidate languages, the raw model order and the order after dividing by the training prior. Bars show each candidate's score relative to the top candidate in that column; the gold language carries the brass holder. A strength control steps from no correction through half strength to full strength.

The one measured chart is an interval strip: the primary Delta macro F1 and its 95% interval, the half-strength Delta and the placebo range, drawn against the plus or minus 0.005 tie band. Every value comes from claims.json.

## Control states

- Case picker: a radio group of 6 saved lines with visible focus, a checked state in brass and a 44px minimum height.
- Strength steps: three buttons with `aria-pressed`. Play steps through them once and stops; Pause stops it, and a hidden tab pauses it.
- Export: one button that downloads the selected line's record with provenance; its status line says what was saved.
- Loading: `aria-busy` status text. Error: a plain sentence and a Retry button. Storage denied: the page works and forgets the last case.

## Motion

Playback is user-started, has 3 steps and ends on its own. Under reduced motion the Play button is hidden and the three strength buttons remain as the static path. Bar widths change through transform only, with one ease-out curve of 200ms.

## Copy tone

Plain and specific, with a denominator on every number. Headings name their own setting, for example "Our replay: the released model on FLORES-200 devtest". The tie and the missed target are stated as such. Labels and buttons carry no trailing periods and no exclamation marks.

## References used

1. The paper's Table 1 and Appendix B (Burchell, Birch, Bogoychev and Heafield, ACL 2023), through data/paper_appendix_b.tsv: decided that macro F1 and macro FPR, with FPR in percent, are the headline figures and that language codes keep the paper's code_Script form.
2. Unslop signs and passes (Damir Sokolovsky, CC BY 4.0, commit 620163e): decided one accent used rarely, no gradients or glows, sentence-case labels, weights 400 and 500, and `dir` and `lang` on Arabic text.
3. The /ui skill's design-lead method and type scale: decided the token system with one signature, and avoiding the cream, high-contrast serif and terracotta default look.
4. The site starter README and base.css: decided the stacking grids and 44px controls that keep the page readable at 200% and 250% text.
