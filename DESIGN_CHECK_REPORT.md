# Design check report

GATE: OPEN 35 (rounds used up)

The browser startup failure was resolved by selecting installed Microsoft Edge through CHROME_PATH and running the skill from an unrestricted terminal. No skill scripts were edited and no findings were hidden or waived.

The checker ran at 1440 and 390 pixels. Text contrast and link touch targets were improved. The dashboard retains its compact header, searchable sidebar, scrollable player list and multiple data panels. The remaining findings include marketing-page composition rules and apparent overlaps involving rows clipped by the scrollable player list. They remain open and are listed below.

Independent browser tests passed all 8 cases on desktop and mobile, including containment at 320, 390, 768, 1024 and 1440 pixels, reduced motion and recovery after a data request fails. All 7 model/data tests passed. Screenshots were inspected at desktop and mobile sizes. Safari and Firefox were not checked.

The design remains user-directed neoclassical ivory, forest and bronze with Georgia and Manrope. Copy is factual and unchanged apart from functional labels. No invented facts, photograph stand-ins or contact placeholders were added. No copy-lint warnings were retained. The full design consistency/performance suite has not passed.

## Open findings

The Chromium regression suite also passed all 8 tests on the clean GitHub Actions runner after correcting a narrow-header overflow. [Successful browser run](https://github.com/AdiArun57/TouchlineValue/actions/runs/48826852544).

- **hero-fill** — main#main > div.workspace > aside.directory.panel "Player directory"
  the next section shows on the first screen: it starts at 420px on a 900px screen (the hero ends at 388px)
- **flush** — section#details > section.stats-panel.panel "III / Player profile Performance inputs "
  its last line sits 0px above the lower edge of section#details, where the ground changes to the footer
- **overlap-text** — button#reset-filters "Clear filters"
  lies over the text "VinÃ­cius JÃºnior Real Madrid" (button.player-button > span) (and 1 more like it: "2026")
- **button-styles** — ul#players > li:nth-of-type(1) > button.player-button "Erling Haaland Manchester City â‚¬200m"
  a button pair at two heights: "Erling Haaland Manchester City â‚¬200m" 76px beside "Copy player link" 48px
- **cta** — main#main > div.page-heading.hero
  the hero has no button (the nav's does not count)
- **heading-scale** — div#identity > div > h2 "Erling Haaland"
  h2 headings in 2 sizes, 28px ("Player directory") to 40.3px (x1.44)
- **moment-none** — (the page)
  a software page (--type) deals no moment: every kind carries one, two on a long page (moments.md)
- **hero-screen** — main#main > div.page-heading.hero "The European football indexFootball mark"
  the hero ends at 388px on a 900px screen, 512px above the fold: it ends at the fold, 1px either way (SR-1)
- **hero-screen** — main#main > div.workspace "IPlayer directory Find a player or club "
  480px of the next section shows on the first screen (from 420px on a 900px screen): nothing below the hero shows at load (SR-1)
- **section-height** — footer.site-footer "Â© 2026 Touchline ValueSource codeReport "
  the section is 75px tall (0.1 screens), 825px short of one screen (900px): every section after the hero is one screen or two, 2px either way (SR-2)
- **section-height** — main#main > div.workspace "IPlayer directory Find a player or club "
  the section is 1226px tall (1.4 screens), 326px over one screen (900px): every section after the hero is one screen or two, 2px either way (SR-2)
- **one-section** — main#main > div.page-heading.hero > div > h1 "Football marketvalue forecasts"
  the screen at scroll 0px (stride 0) shows 291px of section 1 and the heading of section 1 whole and the content of 2 sections, over 24px each beside section 2: a screen shows one section (another may peek 8px, 24px WARN) (SR-4)
- **one-section** — footer.site-footer "Â© 2026 Touchline ValueSource codeReport "
  the screen at scroll 885px (the top of section 3) shows 75px of section 3 and the content of 2 sections, over 24px each beside section 2: a screen shows one section (another may peek 8px, 24px WARN) (SR-4)
- **one-heading** — div#identity > div > h2 "Erling Haaland"
  the section holds 4 h2 headings: one per section, first in its .wrap (SR-5)
- **container-edges** — header.masthead.wrap "TV TouchlineValue PlayersModel & sources"
  the nav's content runs 48px from the left and 48px from the right (read from its outermost blocks: no .wrap): the margin is 64-120px at 1440px (one container, equal margins, 2px either way) (SR-6)
- **container-edges** — main#main > div.page-heading.hero "The European football indexFootball mark"
  the content of section 1 runs 48px from the left and 48px from the right (read from its outermost blocks: no .wrap): the margin is 64-120px at 1440px (one container, equal margins, 2px either way) (and 2 more like it: "IPlayer directory Find a", "Â© 2026 Touchline ValueSo") (SR-6)
- **container-edges** — a.skip-link "Skip to content"
  a <a> at the top of the page, outside header.nav, main, footer.closing and nav.actionbar (SR-6)
- **container-edges** — div#identity > div > h2 "Erling Haaland"
  the h2 starts 437px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)
- **container-edges** — section#details > section.stats-panel.panel > p.section-kicker "III / Player profile"
  3 text blocks start on a left line at x 401, 353px from the container's left: text starts on the container's left, or on one split line (x 618, 732, 846) (also "Performance inputs", "Domestic league data through 30 ") (and 3 more like it: "Valuation trajectory", "Performance inputs", "Player directory") (SR-6)
- **container-edges** — section#details > div.profile.panel "Erling HaalandManchester City Â· Premier "
  a box over half the container wide runs 376-1392px, not on the container's lines at 48-1392px (SR-6)
- **container-edges** — section#details > section.chart-panel.panel "II / Market outlookValuation trajectoryT"
  a box over half the container wide runs 376-1392px, not on the container's lines at 48-1392px (and 1 more like it: "III / Player profilePerf") (SR-6)
- **row-lines** — div#stats "0.82Goals / 900.24Assists / 9097%Starts "
  a row of 6 items: its first item starts at 401px, the container's left line at 48px; its last item ends at 1367px, the container's right line at 1392px (2px either way) (SR-7)
- **flush** — section#details > div.profile.panel "Erling Haaland Manchester City Â· Premier"
  its first line sits 0px under the top edge of section#details, where the ground changes
- **overlap-text** — section#details > div.profile.panel "Erling Haaland Manchester City Â· Premier"
  lies over the text "Barcelona" (span > small) (and 3 more like it: "II / Market outlook Valu", "III / Player profile Per", "2026")
- **overlap-text** — footer.site-footer > nav > a:nth-of-type(1) "Source code"
  lies over the text "Federico Valverde Real Madrid" (button.player-button > span)
- **overlap-text** — footer.site-footer > nav > button:nth-of-type(2) "Use notes"
  lies over the text "â‚¬90m" (button.player-button > b)
- **no-visual** — main#main > div.page-heading.hero "Football market value forecasts"
  no picture, effect or mock in this section; a feature section needs a visual
- **no-visual** — main#main > div.workspace > aside.directory.panel "Player directory"
  no picture, effect or mock in this section; a feature section needs a visual
- **off-grid** — p#snapshot "Squad data Â· 10 Nov 2026"
  left edge at 33px, 17px off the page margin at 16px (11 elements, like p.page-intro)
- **contrast** — ul#players > li:nth-of-type(6) > button.player-button > b "â‚¬140m"
  body text over a picture reads at 1.9:1 at its worst tenth (needs 4.5:1), on a busy ground
- **contrast** — li:nth-of-type(14) > button.player-button > span > small "Chelsea"
  body text over a effect reads at 1.4:1 at its worst tenth (needs 4.5:1), on a busy ground
- **edge-left** — div.page-heading.hero p.stamp "Squad data Â· 10 Nov 2026"
  starts at x 1213; the lines are 48 and the column starts
- **edge-left** — div.workspace div.profile.panel "Erling HaalandManchester City Â· "
  starts at x 376; the lines are 48 and the column starts
- **edge-left** — div.workspace section.chart-panel.panel "II / Market outlookValuation tra"
  starts at x 376; the lines are 48 and the column starts
- **edge-left** — div.workspace section.stats-panel.panel "III / Player profilePerformance "
  starts at x 376; the lines are 48 and the column starts
