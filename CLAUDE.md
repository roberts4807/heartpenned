# HeartPenned: notes for Claude

HeartPenned (heartpenned.com) is an AI greeting-card web app owned by Robert. The site is mostly one file, `index.html`, plus serverless functions in `api/`. `main` auto-deploys to Vercel.

## Workflow (always follow)

1. Start a new branch from the latest `main`, named `topic-MM.DD.YY` (e.g. `new-headers-11.16.26`). Never commit to `main`.
2. Make the changes, run the checks below, commit, push.
3. Robert tests the Vercel preview (make a card and download the PDF).
4. When he confirms, open a PR. **Robert merges; Claude never merges.** Robert deletes the branch after merging.

### Checks before every push

- `index.html` still ends with `</html>`.
- Every inline `<script>` block passes `node --check` (extract each block to a .js file and check it).
- For header changes: no duplicate `id` in `CARD_HEADERS`, no duplicate `label` within an occasion, and every `image` resolves to a `.jpg` in `public/headers/`.

### Git and GitHub in a Claude session

- Clone shallow; push with `git -c push.negotiate=true push -u origin BRANCH`.
- GitHub GraphQL is blocked, so `gh pr create` fails. Use REST: `gh api repos/roberts4807/heartpenned/pulls -f title=... -f head=BRANCH -f base=main -F body=@file`.
- End PR descriptions with the Claude Code attribution line.

## Card-writing rules Robert cares about

- Never assume anything about anyone's personality or character unless the sender typed it.
- No jokes about an illness, injury or treatment, at any seriousness level.
- When the sender gives little, lean classic (store-card style), not invented detail.
- Any prompt change for one occasion must leave every other occasion's prompt unchanged. Check by building the prompt with old and new `api/generate.js` for the same inputs and diffing.
- Show Robert new screen wording and prompt text before building.
- After every generation, `tidyCard()` fixes "Happy Christmas", drops "genuinely"/"genuine", and keeps exactly one sign-off as the very last line. If a card still has a `HARD_PHRASES` match (avoid-list phrases that keep slipping through), one extra call rewrites just those sentences; the rewrite is kept only if it has fewer matches. Birthday cards with no age to mention also check `AGE_PHRASES` (your forties, the person you've become, earlier birthdays, still standing…), and the rewrite drops the age idea. Vercel logs "Card phrase rewrite" and "Card phrase watch" (`SOFT_PHRASES`: marks, steady, in your chest). `maxDuration` is 60.
- Occasions that aren't holidays (`HOLIDAY_OCCASIONS` in `api/generate.js`) are told not to mention a season, the holidays or the time of year unless the sender did. A Thank you with no "What are you thanking them for?" answer is told to keep the thanks simple and general. Cards without the classic close (thin, classic, and the four modes) get "two or three paragraphs; the first is two or three sentences, never a single line". Thin cards with nothing shared always get the "open warmly, in two or three sentences" opening (never "open with what the sender shared"); Shorten keeps "open warmly and simply". Birthday cards (unless the sender gave the age to mention) are told not to mention or hint at their age, decade, getting older or stage of life.

## Details page choice

- Regular occasions start the "Tell us about them" page with "How personal should it be?": Make it personal (default, yellow outline, "Even one detail makes a difference.") or Keep it classic ("Traditional, no personal details."). Classic folds the questions away, shows a one-line note, and Next goes straight on (`detailChoice`, `pickDetail()`). Typed answers are kept but not sent while classic is chosen. The skip-all pop-up still shows when personal is chosen and nothing is answered. Ratings record `classic (chose up front)` or `classic (skipped all, pop-up)`.
- When Keep it classic is chosen, the note lists their choices in bold (occasion, relationship, tone, feelings; `fillClassicSummary()`) and offers an optional one-line "Add one small touch?" (`t-touch`, sent as `A.touch`). In `api/generate.js` a touch only changes classic prompts: the CLASSIC CARD WITH ONE TOUCH line puts it once, in one sentence, mid-card, with no follow-up sentence and nothing it shapes elsewhere (a quality is never turned into what it does for others). With a funny, playful or lighthearted tone, humor comes from the occasion, never from the touch or the person. Ratings record `classic + touch`; the touch text is never saved. Thinking of you ratings add the classic note after "behind it".

## Occasion modes

- `OCC_MODES` in `index.html` gives some occasions their own flow: Sympathy (`key: 'loss'`, details page `q9s`), Get well (`'getwell'`, `q9g`), Apology (`'apology'`, `q9a`), and Thinking of you when "What's behind it?" is "Going through a hard time" (`'Thinking of you: hard time'`, `'hardtime'`, `q9t`; `occMode()` picks it from `A.tyReason`). Each sets its own tone chips, feel chips, a details page in place of "Tell us about them" (no "Keep it classic" pop-up), whether "What's your relationship like?" is optional, and which relationship chips show. Occasions not listed use the regular flow.
- Mode tone and feel chips are built from those lists; the regular ones are the HTML in `#qc6` and `#qc8`. Every tone page is choose one (tapping another chip swaps the choice).
- Details-page answers go to the server as `A.loss`, `A.getwell`, `A.apology` or `A.hardtime`.
- Thinking of you always asks "What's behind it?" (page `q4t`, before the tone page; optional). `A.tyReason` is `hard time`, `just because`, `missing them` or `big change`. Only hard time is a mode; the other three keep the regular flow and get a one-line occasion rule in the prompt. Those three also swap "Tell us about them" questions 1 and 2 (`tyQuestionsKey()`, `GQ_TEXT`): just because (What made you think of them? / What do you want them to know?), missing them (What do you miss most about them? / A memory with them you think about?, which goes to `A.memory`), big change, shown as "Life change" (What's changing for them? / What do you hope for them?; question 4 becomes "Anything else to include?"). Their labels are in `DETAIL_LABELS`.
- Congratulations keeps the regular flow, but its first two detail questions are "What are you congratulating them on?" (with an optional "Has it happened yet?" row: It just happened / It's coming up, `#cg-when-row`, `A.congratsWhen`) and "Why is this significant for them?"; they go to the server in `A.misc` with their own labels (in `DETAIL_LABELS`). In `api/generate.js`, `congratsRule` adds the Congratulations occasion rule when question 1 is answered, and "It hasn't happened yet…" when `A.congratsWhen` is `coming`. There is no "New milestone" occasion any more (merged into Congratulations).
- Thank you keeps the regular flow, but its first two detail questions are "What are you thanking them for?" and "What difference did it make?" (`setDetailQuestions()`); they go to the server in `A.misc` with their own labels, which are in `DETAIL_LABELS`.
- In `api/generate.js`, `isLoss`, `isGetwell`, `isApology` and `isHardtime` switch in each mode's role, opening, middle, occasion rule, tone guides and its block (THE LOSS, THE SITUATION, THE APOLOGY, THE HARD TIME); length is 75–100 words (Shorten still gives 50–80); no random focus angle and no thin or classic switching. Revisions carry the same rules.
- Relationship chips are the 7 in `#rel-chips`, always in this order: Loving, Easy and comfortable, Complicated, Rebuilding, Long distance, Friendly, Casual acquaintance. A mode's `rel` list may only hide chips, never reorder them. Sympathy, Get well and hard time show Loving, Complicated, Long distance, Friendly, Casual acquaintance (`MODE_REL_CHIPS`); Apology shows all 7. Complicated shows on every occasion.
- The plan and exact prompt text are in Robert's Claude Doc "HeartPenned: Harder Occasions Strategy".

## Card screen

- Under the card, one row of three "shape it" buttons (`.shape-row`, light blue with a yellow outline and a short promise): Something not right? ("We'll fix just that"), Try new version ("A fresh take"), Edit myself ("It's your card", `id="edit-bar"`, hidden while editing; the edit box has the same yellow outline, grows to fit the whole card and starts with the cursor at the top). Then Love it! Pick a design and Back to questions. The row stacks on screens under 380px.
- There is no Shorten button; `shortenCard()` is still in the code. "Something not right?" offers Too long and Too short.
- Above the card: "Your first draft" (`.draft-label`, 16px bold); it follows the draft on screen ("Your second draft"…, `updateDraftName()`). Version tabs read Draft 1, Draft 2… Above the shape-it row, in bold: "Read it out loud. Does it sound like you? If not, shape it." (`.draft-nudge`, 13px).
- "Something not right?" chips start with **Sounds like AI** (bold). It fills the box with "It sounds like AI"; `expandNote()` in `api/generate.js` swaps that for `SOUNDS_LIKE_AI_NOTE` (a rewrite checklist), keeping anything typed after it. Robert preferred the first version of that checklist; extra lines (no new facts, replace stock sentences) made rewrites clipped and vague, so they were taken out.
- Revisions: Try new version sends the full prompt plus `anotherSuffix()` (different opening, flow and closing; keep the paragraph rules). Something not right? (including Too long, Too short and Sounds like AI) uses its own shorter prompt (`isRev` in `buildPrompt`), which carries the core rules plus the card's CLASSIC CARD line, the PARAGRAPHS rule (cards without the classic close), FINAL LINE and the birthday no-age line. When adding a first-draft rule that revisions also need, add it there too.

## Card ratings (testers and Prolific)

- Thumbs up/down show under each card version only for testers (`?tester=1`, remembered for the browser tab) and Prolific participants (`PROLIFIC_PID`, `STUDY_ID`, `SESSION_ID` in the link). Thumbs down opens reason chips and a note. Thumbs up shows optional "What worked?" chips (saved as `liked`; must match `LIKED` in `feedback.js`) and an optional "Anything else?" note.
- `api/feedback.js`: POST saves one rating in the Redis hash `fb:all`; GET lists them and needs `?key=` matching the `FEEDBACK_KEY` environment variable. The reason chips in `index.html` must match `REASONS` in `feedback.js`.
- A rating saves the card text and the sender's choices only. Private free-text answers are never saved. Keep it that way.
- Robert reviews ratings at `/feedback.html` (asks for the key once per site).
- On a Vercel preview, the Vercel sign-in drops `?tester=1`. Add it to the address after the page loads.
- Prolific participants start on the home page like everyone else. "Write my card" (`startQ()`) sends them to the consent screen (`#screen-consent`) until they agree, then Start goes to the first question. Consent is saved by `api/feedback.js` (`type: 'consent'`) in the Redis hash `fb:consent`, one entry per Prolific ID.
- For Prolific links, Google Analytics and the Tally script are not loaded (the consent wording relies on this), and the Tally feedback prompt never shows.
- The Done screen (`#screen-done`) redirects to Prolific with `PROLIFIC_COMPLETION_CODE` in `index.html`. Set that constant to the study's completion code before publishing the study.
- Prolific participants don't see Email it or the reminder (Prolific doesn't allow asking for names or emails); Text it, Print, Copy and gift cards stay.
- Study flow for Prolific: after each card the delivery screen shows a study bar ("That's card 1 of 2", "Would you send this card?" Yes/Maybe/No; Maybe or No adds a required, choose-any "What would make you send it?" saved as `fix`: personal, shorter, tone, lessai, edit, other; Other opens an optional one-line box saved as `fixOther`) that leads to the second card, then to the exit screen (`#screen-exit`: vs a store card, would you use it next time, a required one-line reason (`why`), how they'd pay (`pay`: per card, monthly, only if free) with a price follow-up for per card or monthly (`price`), device, optional comment), saved as `type: 'exit'` in `fb:exit` (one per Prolific ID), then Done. Each card's entry also records which send options were tapped (`tried`: text, copy, pdf, mail; button names only), shown on `/feedback.html`. Progress is kept in sessionStorage `hp_study`. Comparison step (once per participant): after the first personal card on a regular occasion (not the four modes, not a card that's already classic), the study bar button says "One more quick look →" and opens `#screen-compare`. It writes a classic version from the same answers (`classic: true`, memory and misc cleared) and shows both, open: "Classic version" first, then "Your personalized version". It asks "Which would you be more likely to send?" (The personalized one / The classic one / Equally likely; saved as `compare.prefer`: personal, general, either) plus an optional one-line `why`. Both card texts are saved in that card's `compare`; if the classic version fails, `compare: { failed: true }` and they can go on. `/feedback.html` shows the totals and both cards. Participants don't see the "How personal should it be?" choice (`hideChoiceForStudy()`). "Love it! Pick a design" is blocked until every version on screen is rated, a thumbs down needs at least one reason chip before the participant can revise, edit or move on (`reasonBlocked()`; testers keep them optional), and a thumbs down with reasons shows a nudge toward the revision buttons. The "Write another card" link is hidden for participants.
- After sending, one box (`#feedback-prompt`): the tip first (`#tip-card`: "Did HeartPenned help?" / "A tip helps keep the lights on. Always optional, always appreciated." / gold **Leave a tip ♥** button #B8963E; `TIP_URL` = ko-fi.com/heartpenned, GA `tip_click`, never for Prolific), then a quiet line "How did it go? Give feedback (under a minute)" (`#feedback-line`, hidden while a tester's inline form shows). The sender's email copy in `api/send.js` says "If HeartPenned helped, a tip helps keep the lights on. Always optional, always appreciated." (the recipient's copy has none). Don't use the word "free" in tip asks. "Simply reply to respond to sender." shows only on the recipient's copy when the sender gave their email (`canReply`, i.e. a reply-to is set); otherwise replies would land in hello@heartpenned.com.
- Home screen (`#screen-landing`, Dec 13 2026): no header wordmark, About top right (`.home-nav`); the logo `public/home-logo.png` (middle blue #2A5A9A tile, white H-p, larger gold heart; the tab and app icons are still the older navy ones); every other screen's header (`.nav-brand`, also on privacy and terms) shows the same logo small (`.nav-logo`, 30px) and the name spelled HeartPenned ("Penned" in italics); "Welcome to HeartPenned" / "Greeting Cards" / gold heart with thin lines fading out on both sides (`.home-rule`) / "A new way to find the right words for any occasion" / Write my card; then one button (`.home-about`) holding "What is HeartPenned?" and "You know that feeling, standing in the card aisle…" that opens About.
- Desktop home (Dec 13 2026, screens 1000px and wider only; phones unchanged): two columns. Left: the home content in `.home-main`, left-aligned and larger. Right: `#home-sample`, a sample card (fireplace header, shortened Sarah/Logan Christmas card) under three step pills (1 · Answer a few questions, 2 · Get a draft, 3 · Pick a design), captioned "A sample card, written in a few minutes". `playHomeSample()` plays once after fonts load (about 20 seconds): step 1 shows five quick questions inside the card (occasion: Christmas; relationship: Loving; tone: Warm and heartfelt; feel: Deeply loved + Appreciated; a memory typed in), then step 2 types the card, then the design fades in; then "↻ Watch it again" shows to replay it. With prefers-reduced-motion the finished card shows at once. Swap the sample for a non-holiday card after Christmas.
- Every screen after home (`.screen:not(#screen-landing)`) has a pale blue background (#E8EFF8) with its content on a white rounded `.panel` (the class is on each screen's content wrapper; the loading screen has no panel). Footers (`.page-foot`): the question screens say "Your answers are only used to write your card." with the small logo; About, card, design and send screens show "© 2026 HeartPenned · Privacy · Terms" (those links open in a new tab so a card in progress isn't lost). The small signature on cards (screen, text picture, PDF, folded back) is spelled HeartPenned.
- Chips (`.chip`, Dec 13 2026): 1px outline #9AAAC4; picked = 2px navy #1A3A6A outline on pale blue #E3EBF7 (padding drops 1px so nothing shifts), words stay regular weight, no check mark. Gentle (grey) chips follow the same pattern in grey.
- Typing boxes (`.text-input`, `.number-input`, `.email-field`): same 1px #9AAAC4 outline; while typing, a navy #1A3A6A outline (border plus a 1px ring, so nothing shifts) and a very pale blue fill #F3F7FC. The name box (`.name-input`) is an underline that turns 2px navy. The card edit box keeps its yellow outline.
- Back buttons (`.btn-back`) and Skip (`.skip-link`) at the bottom of question pages use the same 1px #9AAAC4 outline, and so do the Draft 1 / Draft 2 tabs (`.ver-tab`; the active one stays solid navy).
- Send page boxes (`.d-btn`) and the "How personal should it be?" boxes (`.pick`) have the same 1px #9AAAC4 outline; picked = navy #1A3A6A at 2px (`.d-btn.active` uses a 1px ring so nothing shifts; `.pick` padding drops to match). Make it personal keeps its yellow outline.
- `/terms.html` is the terms page (18 and up; linked from the home footer, "Privacy · Terms").
- Daily counts: `api/generate.js` (`countCard`) counts first drafts (`stat:new:DATE`) and all writes incl. revisions (`stat:gen:DATE`) by New York date, kept 9 days; `/feedback.html` shows the last 7 days and today's use of the daily cap (`GEN_CAP` in `api/feedback.js`, keep in step with `GLOBAL_PER_DAY`; the cap counter uses UTC days, so it resets at 7 pm New York time).
- `/privacy.html` is the privacy page (linked from the home page and the consent screen). Update it when what the site stores or which services it uses changes.
- Ratings (`fb:all`), consents (`fb:consent`) and exit answers (`fb:exit`) older than 12 months are deleted whenever `/feedback.html` loads. `DELETE /api/feedback?key=...&pid=...` removes everything for one Prolific ID; `/feedback.html` has a box for it.

## Header images

### How headers work

- Headers live in the `CARD_HEADERS` array in `index.html`. Each has `id`, `label`, `occasions: [...]`, `category` (`'classic'` or `'fun'`), `theme`, `image`, and `render(w, h)` returning an `<img src="/public/headers/NAME.png">`.
- `image: 'NAME.png'` is required; without it the PDF silently skips the image.
- A header shows on the Classic or Fun tab of every occasion in its `occasions` list. Each header has exactly one `category`.
- Apology and Sympathy (`SINGLE_HEADER_LIST`) show their suggested headers as one list, classic first, with no Classic/Fun labels and no fallback headers.
- Browse All groups headers by their **first** occasion only, so cross-listed headers don't appear under later occasions there. Robert decided to leave this as is.
- Occasion chips are built in JavaScript from `OCC_ALWAYS`, `OCC_MORE_ALWAYS` and `OCC_SEASONAL` in `index.html` (seasonal ones show from 60 days before their date to 7 days after, otherwise under the "More occasions" chip, which is the last chip). An occasion missing from those lists can't be selected in the card flow. Typed "Other" occasions only get headers tagged `'Other'`. Occasion spelling must match the chip exactly (e.g. `'Get well'`, `'Thinking of you'`).
- `theme` sets the card background and must be one of the `CARD_THEMES` ids: `classic`, `warm`, `blush`, `sage`, `twilight`, `gold`, `slate`, `dusk`. Pick the one closest to the image's colors.
- Place new entries right after the last existing header for their first occasion. Position within an occasion = display order in the picker.
- Exception: occasions in `OWN_HEADERS_FIRST` (currently Hanukkah and Apology) show headers whose first occasion is that occasion before borrowed ones, in the picker and as the starting header. When borrowing headers into an occasion, add it at the end of their `occasions` list.

### Image files

- Images are **JPGs** in `public/headers/`, 1200×403 (3:1), roughly 50–125 KB. Convert Midjourney PNGs with Pillow: flatten onto white if needed, resize to 1200 wide, save JPEG quality ~82, optimized, progressive.
- Code still references `.png`. `vercel.json` rewrites `/public/headers/NAME.png` to `NAME.jpg`. **`vercel.json` must stay.** Never add a real `.png` header.
- Name files `occasion-subject.jpg`, lowercase, no spaces (e.g. `getwell-rainbow.jpg`), so the name shows where the image is used. Header ids follow the same pattern with `-img-` (e.g. `getwell-img-rainbow`).

### Elegant designs

- The design screen's **Elegant** tab (after Suggested) shows 6 no-picture designs (`EL_DESIGNS`: Script, Fine line, Botanical, Classic, Soft frame, Corners) and 6 color dots (`EL_COLORS`: white, ivory, blush, sage, dusk, slate). The sender picks the color; each occasion starts on `EL_OCC_COLOR` (white if not listed). `elColor` resets when a new card reaches the design screen.
- They are not in `CARD_HEADERS`. Ids look like `el-script-blush-birthday` and `findHeader(id)` builds them (`makeElegantHeader`). Always look headers up with `findHeader`, and build image paths with `headerImgSrc(h)`.
- The top is a **transparent PNG** in `public/elegant/` (`OCCKEY-el-DESIGN-COLOR.png`, 1200x400), made by `tools/make-elegant.py` (titles per occasion in `TITLES`; keep in step with `EL_OCC_KEY`). Typed "Other" occasions use `other` (ornament, no words). These are real PNGs on purpose (transparency); the `vercel.json` .png-to-.jpg rewrite only covers `/public/headers/`.
- Christmas has its own ornaments (Dec 2026, style B: red, green and gold accents; title and lines follow the color dot): Script = Lights, Fine line = Lights and star, Botanical = Holly, Classic = Bow, Soft frame = Wreath, Corners = North star (above the title). Drawn by `draw_christmas` in `tools/make-elegant.py` (`DESIGN_SETS`); tile names in `EL_OCC_LABELS`. Hanukkah too (Dec 2026, `draw_hanukkah`: blue symbols, gold flames): Candles, Star and lines, Olive branch, Menorah (nine branches, helper candle higher), Dreidel, Star of David (above the title). Remake only these with `python3 tools/make-elegant.py FONT_DIR christmas,hanukkah`. Their image links carry `?v=2` (set for occasions in `EL_OCC_LABELS`) so browsers and Gmail fetch the new files.
- The card color (`bodyBg`) and the frame (Classic: double, Soft frame: single, Corners) are drawn by the site: `setFrame`/`frameHtml` on screen and in previews, `drawFrameCanvas` in the text picture, `drawFramePdf` in the PDF, and `api/send.js` (`bodyBg`, `frame`, `el-*` theme colors; Corners show as a single line in email).
- Print (PDF and print preview) is always on white; the picture or Elegant top keeps its colors.

### Print at home (folded card)

- The print panel asks **Card style**: Folded card (default) or Full page. The folded card is **print only** (Playfair): cursive was too small to read at folded-card size, so the Message row (`#print-font-row`) is hidden and `currentPrintFont()` returns `'print'`. **Full page** shows the Message row, Print (default) or Cursive (`printFont`; `currentPrintFont()` is always `'print'` for the folded card). A cursive full page draws the message on a 300 dpi canvas in Dancing Script, 20pt down to 16pt to fit (`drawCursiveMessage`), placed in the PDF as an image; the preview uses Dancing Script 18px. The folded message uses ⅓ in margins, line spacing 1.45 and the largest size that fits (14pt down to 8pt). Robert prefers smaller print to changing card length.
- Folded card: one letter sheet, one side, quarter-fold, 4¼ × 5½ (A2 envelope). Top-left panel = front, top-right = back (both drawn upside down so the card opens like a book), bottom-right = message, bottom-left blank. Each panel is a 300 dpi canvas (`drawFoldFront`, `drawFoldInside`, `drawFoldBack`, `FOLD`), used for both the preview and the PDF (`downloadFoldedPDF`). Fronts: Elegant designs use their top and frame; picture designs get a thin border, the picture and the title (`FOLD_TITLES`, same wording as the Elegant tops).
- Full page is the older one-page PDF (`downloadPDF`). GA event `print_pdf` records style, font and design type.

### Midjourney prompt format

Robert generates images himself. When drafting prompts, use this format:

```
**Title:** `subject and details, colors, mood, painterly illustration, wide horizontal banner, white background, no text --ar 3:1 --v 7`
```
