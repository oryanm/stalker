# Stalker UX plan

Aim for a 9/10 daily reading experience while keeping Receiver as the default and Classic as a compact alternative. The score is a design goal. Verify the work against observable outcomes.

## 1. Make forms easy to recover from

- Scope the warning light to follow rows. Let form alerts wrap and bring them into view after submission.
- Explain the benefit of grouping follows on the welcome screen. Keep Add and OPML import immediately available.
- Show check times in Add, Choose and Edit, including the configured update limit. Keep the importance names consistent across screens.

## 2. Make the list easy to reach and scan

- At 390 × 844 with the sample tags, start the first follow within the top 340 CSS pixels. Keep the dial available on demand, show the lamp legend with the dial and compact the tier and sort controls.
- Give touch users 44 px row controls, readable dates and room for two headline lines. Check both themes at 320, 390, 768 and desktop widths, including long titles and multiple tags.
- Improve secondary text and focus contrast, including Classic in light and dark mode. Keep keyboard navigation and reduced motion intact.

## 3. Make controls and navigation discoverable

- Offer a live filter on demand within the selected tag and tier. Keep tier counts visible and dim empty tiers until hovered, focused or selected. Filter the dial and keyboard navigation with the list.
- Make the Receiver knob respond to clicks and dragging. Preview the nearest follow on hover. Keep the clicked follow highlighted during the jump and provide keyboard equivalents. Preserve direct links to each tier and follow.

## 4. Verify before handoff

- Run Go tests, including tier navigation, sorting, escaping and interval coverage. Exercise the UI against an isolated database with sample follows and synthetic posts.
- Check invalid Add and Settings submissions, keyboard focus, navigation, touch targets, responsive layouts and both themes in Chromium. Record remaining limits and avoid assigning a final user rating without feedback.

## Verification results

The first pass passed the Go race suite, vet, formatting and module checks. Chromium checks used the 14 sample follows with synthetic posts at widths of 320, 390, 768, 850 and 1366 px.

- At 390 × 844, Receiver's first row moved from 607 px to 332 px. Classic's first row started at 252 px. Expand, edit and refresh measured 44 × 44 px with touch enabled.
- Invalid addresses and intervals showed readable alerts. The interval error received focus and scrolled into view. Knob drag, station selection, shortcut navigation and long tags worked in the tested layouts.
- Automated axe checks reported no violations on seven combinations of page, theme and viewport. These checks cover a subset of accessibility issues.

## Changes after preview feedback

The revised toolbar keeps the dial legend below the scale and removes the separate search results view. In a tier of 30 follows, a dial click previously focused one row and highlighted another. Retesting in Chromium confirmed that the preview, focus and highlight now agree after scrolling. The filter hides unmatched stations and rows, skips hidden rows during keyboard navigation and restores the list on Escape.

For a follow-up usability check, ask a first-time reader to add a follow, explain its check interval, find it from a different tag and open its latest post without coaching. Check touch and screen-reader behavior on physical devices before treating the rating as validated.
