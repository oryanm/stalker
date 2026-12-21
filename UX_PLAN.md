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

## Refinement pass

- [x] Keep header actions on one line when tags fill the available space. Keep dates and controls aligned beside long follow names on wider layouts.
- [x] Offer a list below the dial when station lines overlap. Keep direct navigation for isolated stations and for keyboard selection.
- [x] Give row actions follow-specific accessible names, expose the open drawer and return focus to Edit after Cancel.
- [x] Exercise both themes in Chromium with 360 synthetic follows, including 320 in one tier and 12 with identical timestamps. Check 320, 390, 641, 768, 780, 995 and 1366 px widths. At 390 × 864 with touch emulation, the first follow started at 281 px in Receiver and 198 px in Classic.
- [x] Size the dial and tiers independently of the sort row. The rightmost tier count sits 8 px from the toolbar edge from 769 to 1680 px in the tested layouts.
- [x] Check the station picker and edit fields with Orca and Firefox. Verify touch interactions with Chromium and WebKit emulation.
- [x] Walk through the first-use tasks with a fresh database and revise the scorecard.
- [ ] Repeat the touch checks on a physical phone. Check the keyboard, scrolling and focus after closing the station list and cancelling an edit.
- [ ] Observe a new reader doing the first-use tasks without coaching. Record where they hesitate or need help.

## Revised scorecard

**8.7/10 overall, up from 7.5/10** on December 20, 2026. This is a design assessment. The remaining uncertainty is whether new readers understand tags and check intervals unaided, and how reliably the controls work on a phone.

| Area | Original / 10 | Revised / 10 | What informed the rating |
| --- | ---: | ---: | --- |
| Visual identity | 9 | 9 | Receiver keeps its distinctive dial, lights and tactile controls. |
| Design consistency | 8.5 | 9 | The search and sort controls match in height. Long titles leave dates and actions aligned. |
| Desktop usability | 8 | 9 | Crowded stations offer a choice. A jump keeps the selected follow in focus. |
| Information hierarchy | 7 | 9 | Filtering keeps tier counts visible. Empty tiers recede and the dial uses the available width. |
| Keyboard navigation | 9 | 9 | Enter on Edit goes straight to Title. Cancel returns to the original Edit link. |
| Mobile usability | 5.5 | 8.5 | The list starts higher and row controls have 44 px targets. Hardware testing remains open. |
| Accessibility | 6 | 8.5 | Orca announced dial values, station choices, edit fields and the check interval. Mobile screen readers remain untested. |
| Onboarding | 7 | 8 | The welcome screen leads directly to Add or import. The abbreviated intervals still require interpretation. |
| Error handling | 5 | 8 | Invalid addresses and intervals produce visible, focused alerts. Recovery from feed outages needs further testing. |

### What the walkthrough showed

With a fresh database, I added a feed with two tags and checked the Frequent interval of 1 hour to 1 hour 30 minutes. I switched to the second tag, filtered by title and activated the newest headline with Enter. The new tab targeted the expected article URL. This scripted walkthrough verifies the path. No independent reader participated.

In Firefox with Orca 43.1, I checked speech logs and focus events using synthetic follows. The dial announced the selected follow and age. With 12 coincident stations, the picker announced individual choices and Escape returned focus to the slider. Activating Edit originally left Fetch and three headlines ahead of Title in the tab order. After the fix, Orca announced Title immediately, followed by Site URL, Feed URL, Tags, Importance, Save and Cancel. Cancel returned to the named Edit link and Orca announced its collapsed state.

WebKit touch emulation at 320, 390 and 768 px covered opening and dismissing the picker, filtering to one follow, editing and cancelling. Chromium also covered tapping a station choice and jumping to the matching row. No physical phone or tablet was connected.

### Mobile follow rows after preview feedback

Keep the follow name, age, Edit and Refresh on one line. At widths up to 576 px the activity graph disappears, leaving the two actions directly accessible. Long names truncate. At 432 px and below, older posts use short ages such as 14w or 2y in the header. The post list retains the calendar dates.

On touch layouts the row actions and follow links have 44 px tap heights. At the default text size the name is 19 px, the avatar is 32 px, the age badge is 26 px tall and Receiver’s freshness lamp is 12 px. At 368 px and below the lamp sits on the avatar corner.

Chromium and WebKit touch emulation kept 320 follow headers on one line in both themes at 16 widths from 320 to 1366 px. Checks covered opening recent posts, editing, cancelling and submitting a refresh with a simulated response. Physical phone testing remains open.
