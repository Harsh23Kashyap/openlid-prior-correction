# Unslop review

Checklist: the Unslop signs list and passes by Damir Sokolovsky (CC BY 4.0, commit 620163e), applied to the built site in website/dist. Three screenshot views were opened in total:

1. qa/screenshots/desktop-home.png from QA run 1 (1440 px wide, full page).
2. qa/screenshots/phone-text-250.png from QA run 2. At 390 by 33,309 px it was too tall to judge at display scale, so the page was shortened before the next run (see below).
3. One composite of two crops from QA run 3: phone-text-250.png rows 9400 to 12400 and tablet-text-200.png rows 3500 to 6500, covering the chart, the line inspector and the start of the details.

## Signs found and fixed

- One accent spread over too many things (sign: every element highlighted). On the desktop view brass marked the first-screen action, the selected case, the pressed strength button, the gold-label bars, the export button and the primary chart dot. The pressed strength button now uses the dark text colour as its fill and the export button is neutral. Brass stays on the first-screen action, the gold label (holder edge and bar) and the full-correction dot.
- Label-colon copy in captions and notes ("A rare fix:", "Shaded: ... Dashed: ...", "Bars: ..."). Rewritten as plain sentences.
- A clipped control value at 250% text: the case picker showed "yue_Hant line 5" cut by its arrow. The picker now uses the sans face; a measured check gives 308 px of text in 317 px of room on a 390 px phone.
- A tag split over two lines at 250% text ("gold" above "label"). Tags no longer wrap inside themselves.

## Fixed because QA failed (not Unslop signs)

- The `hidden` attribute lost to the button and grid display rules, so the Play button stayed visible under reduced motion. A `[hidden]` rule now wins.
- Text squeezed into narrow columns at 250% (phone) and 200% (tablet): rem-based paddings grew with the text and the first-screen result list kept a wide label column. Paddings are now in px or clamp(), headings use clamp(), the result list uses a 2 to 3 column split, and the six case labels became one select.
- Page height at 250% on a phone went from 33,309 px to 16,294 px after the longer statements moved into closed disclosures, so one full-page capture covers it.

## Checked and not present

Gradients, glows, gradient text, colored shadows, emoji, uppercase tracked labels, weights above 500, pill-shaped controls, pulsing or looping motion, hype words, exclamation marks, trailing periods on buttons and labels, multi-colour charts.

## Left as is

- At 250% text some long words in the inspector break with a hyphen ("Tradi-tional"); this comes from `hyphens: auto` in base.css and keeps the rows inside the screen.
- Lighthouse best-practices scored 96 and SEO 60 on the local lab run. SEO is low because the page carries `noindex` on purpose; the best-practices item was not investigated.
