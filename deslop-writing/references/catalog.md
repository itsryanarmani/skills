---
deslop: off
---

# deslop-writing pattern catalog

138 AI-writing tells merged from eight projects. Each entry names the tell and says what
it looks like and how to fix it. Many give a bad example. Tags show which sources list it:
[hum] humanizer, [zh] Humanizer-zh, [stop] stop-slop, [nas] no-ai-slop,
[aaw] avoid-ai-writing, [tn] talk-normal, [st] sloptrim, [vale] vale-ai-tells,
[all] every source.
Licenses and copyright notices: `../NOTICE.md`. Regex rules: `../scripts/patterns.py`.

This file names tells on purpose, so its front matter turns the detector off.

### A. Content and framing (what the sentence claims or stages)

A1. **Significance inflation** [hum][aaw][nas][vale][st][zh] - an ordinary fact is dressed as a turning point, legacy, or trend. Includes hedge-then-puff, "place in a wider history", "shaped conversations about X".
Bad: "The institute was founded in 1989, marking a pivotal moment in regional statistics." Fix: "The institute was founded in 1989 as part of a push to decentralize government work."

A2. **Stock challenges / outlook section** [hum][aaw][vale] - "Despite these challenges... continues to thrive", "Challenges and Legacy", "Future Outlook". A non-statement. Name the challenge and the response, or cut.
Bad: "Despite challenges, the town continues to thrive." Fix: "The town has recurring water shortages."

A3. **Generic conclusions and future-narrative closers** [hum][aaw][nas][st][vale] - "The future looks bright", "Only time will tell", "may become one of the most important trends". A prediction with nothing testable. End on the last concrete fact.
Bad: "Exciting times lie ahead." Fix: (cut; end on the last fact).

A4. **Vague attribution** [hum][aaw][nas][stop][vale][st] - "Experts argue", "Studies show", "Industry reports suggest", "widely regarded as". Name the source or cut. Never invent one.
Bad: "Experts believe it plays a crucial role." Fix: name the real study and link it, or cut the claim. Do not write a source you cannot cite.

A5. **Notability name-dropping** [hum][aaw] - a list of prestige outlets or followers stands in for what the person said. Also "historical analogy stacking" (printing press, telegraph, internet).
Bad: "Cited in the NYT, BBC, and FT, with 500,000 followers." Fix: state what she said, from the source you have: "In her FT column she argued that rents follow wages." If you have no source, cut the line.

A6. **Vague third-party validation** [aaw] - "independent testing confirms", "analysts agree" with no name. Keep named, checkable audits.
Bad: "Third-party benchmarks show we lead." Fix: "SOC 2 Type II, audited by <named firm>."

A7. **Vague connection** [hum][zh] - "associated with", "in connection with" hide the real relationship.
Bad: "He is associated with the orchestra." Fix: "He founded and conducts the orchestra."

A8. **Superficial -ing tails** [hum][aaw][nas][vale][st] - a participle phrase glosses a fact as meaningful: "highlighting", "underscoring", "reflecting", "showcasing", "symbolizing". The tell is an abstract object (commitment, importance, legacy). Keep concrete consequences ("ensuring two workers never claim the same job").
Bad: "It added file search, highlighting its commitment to workflows." Fix: "It added file search, so users can find old drafts without leaving the editor."

A9. **Meaning-telling without -ing** [aaw] - "this represents a broader shift", "it speaks to a larger trend", "speaks volumes". Same move.
Bad: "The decision symbolizes a commitment to excellence." Fix: state the concrete consequence or cut.

A10. **Sayings that sound deep / aphorism formulas** [hum][aaw][stop] - "X is the language of Y", "at its core", "the real question is", "X becomes a trap", "what really matters". Replace with the specific claim. Also cut "quotables" that read like pull-quotes [stop].
Bad: "Symmetry is the language of trust." Fix: "Users find symmetric layouts more predictable."

A11. **Mannered prose** [aaw][vale] - a figure of speech where a literal phrase exists ("a dial worth turning", "earns its keep", "heavy lifting", "buckles under its own weight"). Test: would a literal phrase say it more exactly? Vale splits these into many "Figurative*" families (carries, lands, holds, reaches, sits, strikes, wins, pays...). Keep metaphors the writer develops on purpose.
Bad: "The caching layer earns its keep." Fix: "The cache cuts query time once the table passes a million rows."

A12. **Vague declaratives** [stop] - announces importance without the thing: "The reasons are structural", "The stakes are high", "The implications are significant".
Bad: "The implications are significant." Fix: name the implication.

A13. **Telling instead of showing / self-labeling significance** [stop][aaw][nas][vale] - "This is genuinely hard", "That last move is the contrarian one", "This is the interesting part", "This matters because...". Let facts carry the weight. Keep a consequence that is concrete ("This matters because retries can charge the customer twice").
Bad: "That third point is the real story." Fix: cut the label.

A14. **Performed insight / persuasive-authority tropes** [hum][aaw][nas][stop][vale] - "sit with that", "that's not nothing", "the punchline is", "make no mistake", "the truth is", "turns out", "the real story was". Stages a reveal, adds no fact.
Bad: "That's not nothing." Fix: give the size (only if the source has it).

A15. **False exclusivity / faux-insight setup** [nas][aaw][vale] - "what nobody tells you", "the part everyone misses", "the dirty secret", "a failure mode nobody's naming". Flatters the writer as lone expert and claims scarcity of knowledge.
Bad: "Here's what nobody tells you about hiring." Fix: "Hiring slows once the team passes 20."

A16. **Novelty inflation and invented labels** [aaw] - "coined the term", "a concept nobody names". Also coined compounds never defined ("coordination tax", "exact-head checks"). Define on first use or use plain verbs.
Bad: "We hit the supervision paradox." Fix: say what happened.

A17. **False concession and false balance** [aaw][vale] - "While X is impressive, Y remains a challenge" with both halves vague; "both sides have merit". Name the concession and the gap, or take a position.
Bad: "While the model is impressive, scaling remains a challenge." Fix: "The model handles 10k rows; it times out at 1M."

A18. **Tradeoff-free promises** [aaw] - "faster without sacrificing quality". Names no cost and no mechanism. Keep when the object is concrete and the mechanism is named ("without requiring downtime because it copies in batches").
Bad: "Scales to millions without compromising security." Fix: name the cost avoided and how.

A19. **Speculative gap-filling** [hum][aaw] - a guess dressed as background: "likely grew up in", "maintains a low profile", "appears to have studied". Cut, or state what the source lacks.
Bad: "She likely grew up in a middle-class home." Fix: "The sources say nothing about her early life."

A20. **Narrative pivots** [vale] - "something shifted", "and then it clicked", "that changed everything", "flipped the script".
Bad: "And then everything changed." Fix: say what changed.

A21. **Absolutes and lazy extremes** [stop][vale][aaw] - "every", "always", "never", "the only way forward", "there's no denying". Unverifiable scope. Also universal subject/object claims ("handles all edge cases").
Bad: "Taught in every first-year course." Fix: "Taught in introductory biochemistry."

A22. **False agency** [stop][nas][aaw] - inanimate things do human verbs: "the decision emerged", "a bet lives or dies", "the data tells us". Name the actor when the source does. Keep conventional personification ("the data shows adoption is early").
Bad: "The complaint becomes a fix." Fix: "The team fixed it that week."

A23. **Narrator-from-a-distance** [stop] - "Nobody designed this", "This happens because...", "People tend to...". Put the reader in the scene; "you" beats "people".
Bad: "Nobody designed this." Fix: "You don't sit down one day and decide to..."

A24. **Writing about the document, not the subject** [hum][stop][aaw][nas][vale] - "this section is organized by owner", "the table below compares", "anything unconfirmed is flagged rather than guessed", "as mentioned above".
Bad: "The figures below are drawn from published pricing." Fix: "Prices are each vendor's published rate."

A25. **Diff-anchored writing** [hum][aaw][st] - docs narrate the change ("was added to replace the old loop"). Describe the thing as it is. Changelogs and migration guides are exempt.
Bad: "This function was added to replace the loop." Fix: "This function uses a hash map for O(1) lookups."

A26. **Re-explaining what the reader knows** [hum] - a reply rebuilds background and buries the decision in the last line. Lead with the decision, keep one fact they lack. Act only when the surrounding thread is visible.
Bad: five sentences of diagnosis, then "so I'd open a ticket". Fix: "Agreed, workaround. I'd open a separate ticket."

A27. **Recap flattery and acknowledgment loops** [aaw][tn] - restates the other person's work or the question before answering ("You're asking about retries."). Cut unless it orients the reader in a reply.
Bad: "Thanks for the legwork on the migration script and rollback plan, which..." Fix: answer.

A28. **Low information density / portability test** [nas][aaw] - a sentence that could move unchanged to another company or product is filler. Treadmill effect: a big cut loses nothing.
Bad: "The integration improved efficiency." Fix: "The integration cut deploy time from 40 to 4 minutes."

A29. **Hedge stacking** [hum][aaw][vale][st] - "could potentially", "might arguably", "it's also possible". One qualifier is human; the stack cancels itself. Never remove the last hedge or turn a risk into an assertion [st].
Bad: "It could potentially possibly affect outcomes." Fix: "It may affect outcomes."

A30. **Dramatized contrast against the crowd** [aaw] - "while everyone else was still debating". Invented lagging crowd. Teaser form: "the call most leaders won't make".
Bad: "We shipped in 2022 while everyone else debated." Fix: "We shipped in 2022."

A31. **Incomplete comparison** [vale] - "significantly faster" with no "than".
Bad: "Significantly faster." Fix: "40% faster than v1."

A32. **Moral-adjective and "real/actual" inflation** [aaw] - "an honest shape", "flagged honestly", "real on-chain tokenomics", "genuine utility". Names no contrast; implies the rest is fake. Keep named contrasts ("real revenue, not grants").
Bad: "Real flexibility." Fix: state the property.

---

### B. Structure and rhythm

B1. **Not X but Y (negative parallelism)** [hum][stop][nas][aaw][tn][st][vale] - the strongest tell in current prose [hum]. Forms: "It's not just X, it's Y"; "The question isn't X. It's Y."; split across sentences ("This doesn't mean X. It means Y."); "rather than merely/simply"; "stops being X and starts being Y"; "less like X, more like Y"; clipped tail ", no guessing"; "X, not Y" for an alternative nobody raised. State Y. Keep it when the negative half corrects a belief the reader actually holds, or both halves carry information.
Bad: "It's not merely a song, it's a statement." Fix: state what the song does.
Bad (split): "This does not mean every choice is equal. It means no outside system confirms which is right." Fix: "The choices differ, but nothing outside will tell you which is right."

B2. **Negation chains and negative listing** [stop][nas][aaw][vale][tn] - "No fluff. No filler. No jargon."; "Not a tool. Not a toy. A platform."; "It wasn't X. It wasn't Y. It was Z." Say what the thing is. Spec lists ("no dependencies, no telemetry") are fine.
Bad: "No setup, no config, no hassle." Fix: "It installs with one command."

B3. **One-line closers and dramatic fragments** [hum][stop][nas][aaw][vale] - a one-sentence paragraph that restates the paragraph; "That is the real win."; "Read that again."; rows of fragments ("No aesthetic prior. No nostalgia."); "every. single. day."; mic-drop kickers. Merge into one sentence with a claim, or delete.
Bad: "Caching cuts repeat work. That is the real win." Fix: "Caching cuts repeat work."

B4. **Forced triads (rule of three)** [hum][stop][aaw][st][vale] - items arrive in threes to sound complete: "innovation, inspiration, and insights"; three parallel examples; verb tricolons; colon into a triple. Check each item adds a distinct idea. Keep three when there are three.
Bad: "Attendees can expect innovation, inspiration, and insights." Fix: "The event has talks and panels."

B5. **Repeated sentence openings / stacked anaphora** [hum][aaw][vale][st] - runs of "She... She... She..." or "It's... It's... It's...". Merge or change subject. Deliberate rhetoric is fine.
Bad: "She noted the door. She noted the lock." Fix: "She noted the door and its lock."

B6. **Staged run-up before the point** [hum][stop][nas][aaw][vale][tn] - "Here's the thing:", "Here's what you need to know", "Let me be clear", "The uncomfortable truth is", "Honestly?", "Look,", "Real talk". Includes "the part": "the hard part is", "the part worth sharing". Remove the run-up.
Bad: "Is it worth the price? Honestly? It depends on usage." Fix: "Whether it's worth the price depends on usage."

B7. **Arguing with no one** [hum][aaw] - "This isn't about X", "I'm not saying", "To be clear", "A tempting approach would be...". Rejects an objection or option that appears nowhere else.
Bad: "A tempting approach is a cron restart, but that drops sessions. Tokens rotate in place." Fix: "Tokens rotate in place every 24 hours."

B8. **Rhetorical setups and questions** [stop][nas][aaw][vale] - "What if I told you...", "Think about it:", "And that's okay.", opener questions ("So why should you care?"), stacked questions, self-answer volleys ("The result? Faster."). Make the point.
Bad: "What if the best teams optimize for learning? They do." Fix: "The best teams optimize for learning."

B9. **Colon reveals, label-and-explain, shell nouns, pseudo-clefts** [nas][vale][aaw] - "The catch: ...", "The best part: it learns.", "The problem is that...", "What X does is Y". Plain sentence instead. Use colons for lists, labels, quotes.
Bad: "The detail that makes it work: a separate agent grades it." Fix: "A separate agent grades it, which makes it work."

B10. **Formulaic and zoom-out openings** [aaw][nas][vale][tn][st] - "In today's rapidly evolving...", "In the realm of", "Since the dawn of", "Gone are the days", "Have you ever wondered", "Whether you're X or Y". Open with the subject.
Bad: "In today's fast-paced world, apps matter." Fix: start with the specific app.

B11. **Speculative scenario openers** [aaw][vale] - "Imagine a world where...". Make the claim. Instructional "imagine you have a sorted array" is fine.

B12. **Summary and recap endings** [nas][aaw][tn][vale][st] - "In conclusion", "Ultimately", "Overall", "The bottom line is", a final paragraph restating the piece. End on the last concrete point or next action.

B13. **Signposting and meta-narration** [stop][nas][aaw][vale][st][tn] - "Let's dive in", "In this section we'll", "The rest of this essay", "As we'll see", "What you'll learn", "Here's a breakdown". Delete and begin.
Bad: "In this article, we will explore caching." Fix: start with caching.

B14. **Cataloguing lead-ins / numbered-list inflation** [aaw][vale][st] - "Three key takeaways", "Five things to know", "Below you'll find". Use a list only when there are that many parallel items.

B15. **Sentence-length monotony** [stop][aaw][st][vale] - metronome rhythm; three similar-length sentences in a row; mechanical short-long alternation. Vary by clarifying, not by chopping into fragments. Measured human CV about 0.65 vs 0.40-0.44 for models [aaw].

B16. **Uniform paragraph length / identical paragraph structure** [aaw][st][vale] - every paragraph the same size and shape (point, detail, background). Keep regular structure where genre demands it.

B17. **Every paragraph ends punchy** [stop][nas][st] - vary endings; do not close each paragraph with a one-liner.

B18. **Heading repeated in the first sentence** [hum][aaw][st] - "## Performance" then "Speed matters." Cut the warm-up.

B19. **Excessive structure** [aaw][nas][st] - more than 3 headings under 300 words; 8+ bullets in under 200 words; generic headers ("Overview", "Key Points", "Conclusion"); headers over two-sentence sections.

B20. **Bullets where prose belongs** [nas][aaw][st][tn] - mid-essay bullet injection; bullets as decoration. Lists stay for steps, parameters, comparisons.

B21. **Bare noun-phrase bullet lists** [aaw] - 5+ bullets of short adjective-plus-noun phrases with no verb ("Stable performance / Reliable connectivity"). Symmetric, nothing checkable. Not for changelogs or parameter docs.

B22. **Inline-header (bold label) lists** [hum][aaw][st][vale] - "**Performance:** Performance improved by..." The label repeats the item. Fold into prose.
Bad: "- **Security:** Security has been strengthened." Fix: "The update adds end-to-end encryption."

B23. **Parallel staccato and identical skeletons** [vale][aaw] - "A cart is an object. A chat room is an object." Combine or vary.

B24. **Stranded auxiliary contrast** [aaw] - "The tool died; the data didn't." Fine once; a recurring tic otherwise.

B25. **Consequence clauses and participles** [vale] - ", so the X is Y", ", leaving the user...", ", making it easy to...". Often a tail restating an effect; end the sentence and state the effect on its own.

B26. **Transition clusters** [aaw][vale][st] - Moreover/Furthermore/Additionally, or the same connector 3+ times in a section. Use "and", "but", "so", or restructure.

B27. **Synonym cycling** [nas][aaw][st] - rotating "developers / engineers / practitioners / builders" for one referent. Repeat the clear word.

B28. **Wh- and "So"/"Look," sentence starters** [stop] - "What makes this hard is...", "Why this matters...", paragraphs opening "So", sentences opening "Look,". Restructure or cut. Opinionated; apply only with other tells.

B29. **Paragraph-reshuffle immunity** [aaw] - if two body paragraphs can swap without the reader noticing, there is no through-line. Report; fix only if restructuring is allowed.

B30. **Paragraph-scale repetition** [hum] - the same contrast, triad, or closer repeated after every section is the same tell at larger scale. Check shape across paragraphs, not just sentences.

---

### C. Word choice

C1. **AI vocabulary (tiered)** [all] - Tier 1 (review every hit): delve, tapestry, testament, realm, beacon, paradigm, embark, pivotal, underscore, showcase, intricate/intricacies, meticulous, seamless, vibrant, bustling, daunting, holistic, actionable, impactful, learnings, ever-evolving, enduring, nestled, deep dive, unpack, best practices, synergy, thought leader, interplay, symphony, load-bearing (abstract nouns only). Tier 2 (flag 2+ in one paragraph): harness, navigate, foster, elevate, unleash, streamline, empower, bolster, spearhead, resonate, revolutionize, facilitate, underpin, nuanced, crucial, multifaceted, myriad, plethora, encompass, cultivate, illuminate, juxtapose, transformative, cornerstone, paramount, poised, burgeoning, nascent, quintessential, overarching, quietly. Tier 3 (flag at density, one word repeated at least max(3, 3% of words)): significant, innovative, effective, dynamic, scalable, compelling, unprecedented, exceptional, remarkable, sophisticated, instrumental, world-class.
Keep technical senses (robust estimator, test harness, ecosystem in biology). Lists drift per model release; older markers like delve have declined in newer models but still draw reader reaction [aaw].
Bad: "We delve into a rich tapestry." Fix: "We examine the history."

C2. **Copula avoidance** [hum][aaw][nas][vale][st] - serves as, stands as, functions as, boasts, features, represents, marks, offers, maintains. Use is/are/has. Keep when the role is real ("serves as chair").
Bad: "The gallery boasts four spaces." Fix: "The gallery has four spaces."

C3. **Hollow intensifiers and filler adverbs** [stop][nas][aaw][vale] - really, just, literally, genuinely, honestly, simply, actually, deeply, truly, fundamentally, inherently, inevitably, importantly, crucially. "Actually" is fine when it marks a named expectation gap. stop-slop bans all -ly adverbs; nas and aaw keep ones that carry contrast or voice.
Bad: "This actually makes it simpler." Fix: "This makes it simpler."

C4. **Business jargon** [stop][nas][vale] - navigate challenges, unpack, lean into, game-changer, double down, circle back, moving forward, on the same page, low-hanging fruit, flywheel, moat language.
Bad: "Lean into discomfort." Fix: "Accept it."

C5. **Filler phrases and wordiness** [aaw][nas][vale] - in order to, due to the fact that, in terms of, when it comes to, at the end of the day, with regard to, has the ability to, a wide range of, serves to, tends to.
Bad: "In order to win." Fix: "To win."

C6. **Formal verbs** [aaw][vale] - utilize, facilitate, commence, ascertain, endeavor, terminate, implement (for "do"). Wordiness, not authorship evidence [aaw].

C7. **Throat-clearing hedges** [aaw][nas][vale][stop] - "It's important to note that", "It's worth noting", "It should be noted", "Needless to say", "The reality is". State the fact.

C8. **Confidence-calibration adverbs** [aaw][vale][stop] - Notably, Interestingly, Importantly, Significantly, Crucially, Surprisingly, Undoubtedly, Certainly. Tell the reader how to feel instead of showing the fact. One in 2,000 words is fine.

C9. **Passive voice and subjectless fragments** [hum][stop][zh][aaw][st][vale] - hides the actor; "No config needed." Active voice when the actor matters. Terse registers (README feature lists, changelogs, commit subjects) are exempt; passive is correct when the actor is unknown.
Bad: "The config is loaded by the CLI at start." Fix: "The CLI loads the config at start."

C10. **Verb-phrase nominalization** [nas] - "made a decision", "has the ability to", "conducted an analysis". Use the verb.

C11. **Hyphenation habits** [hum][aaw][st] - keep the hyphen before a noun, drop it after (a high-quality report / the report is high quality); open or close compounds (codebase, real time); stacked hyphenated modifiers ("high-quality, well-architected, future-proof").

C12. **Metaphor families** [vale][aaw] - growth (nurture, incubate, nascent), journey (along the way, paving the way), motion (feeds into, strand), fusion (folds into, absorbs), enforcement (armed, teeth), evasion (slips through), mortality (dies, survives), depletion (budget, starve). Vale's rules say disable per domain (medicine, maritime, physics). Say what literally happens.

C13. **Anthropomorphic verbs on tools and code** [vale][stop] - "the function wants", "the check refuses", "the test teaches", "a noisy signal", "a healthy cache". Disable for domains where it is literal.

C14. **Strategy and dev-blog buzzwords** [aaw][vale] - flywheel, moat, "batteries included", "it just works", "zero config", "sane defaults", "fits in your head". Slogan in place of a demonstrable property.

C15. **Vague endorsement "worth [verb]ing"** [aaw] - worth reading / a look / your time / exploring. Give the reason.

C16. **Ambiguous domain terms** [aaw] - "proof" or "proof point" in cryptography writing. Judgment only.

C17. **Evaluative adjectives with no evidence** [aaw] - dependable, clearer, practical, steady (Tier 2); significant, innovative (Tier 3). Rate something without describing it.

---

### D. Punctuation and formatting

D1. **Em dash as universal connector** [all] - lets the writer skip choosing how clauses relate. Policy differs: hum/stop forbid unless the writer's sample uses them; nas allows 1-2 in long drafts; aaw relaxes to "flag clusters" in essays and docs and notes it is weak evidence (13.5% of human paragraphs in its audit); st allows one per paragraph; vale flags every one. Default merged policy: review each; remove clusters and decorative uses; follow a voice sample if one exists. Exempt: code, paths, URLs, and `- **Term** - description` list separators [aaw].
Bad: "The policy -- announced without warning -- affects workers." Fix: "The policy, announced without warning, affects workers."

D2. **Double hyphen and spaced en dash as dash** [hum][aaw][vale] - same fix. Do not touch CLI flags in code.

D3. **Bold as decoration** [hum][nas][aaw][st][zh] - bold on random phrases or every list label. At most one bolded phrase per major section, or none. Keep warning labels and skim anchors that help.

D4. **Emoji in headings and bullets** [hum][nas][aaw][st][zh] - rocket, lightbulb, check marks as bullets. Remove. A social post may keep one or two at line end [aaw].

D5. **Arrow bullets and decorative rules** [hum][st] - "->" or arrow glyph as bullet; 3+ standalone horizontal rules in 25 lines or a rule between every section; a top-level title repeated in the first heading. Keep arrows that mean flow.

D6. **Title Case headings** [hum][aaw][st][vale] - use sentence case unless the house style says otherwise. Do not edit headings in files where anchors matter [zh].

D7. **Curly quotes and apostrophes** [hum][aaw][st][zh] - weak alone; Word, macOS, and iOS auto-curl. Match the destination. Preserve locale-correct marks (French guillemets, German low quotes). Chinese text keeps Chinese quotes [zh].

D8. **Hashtag stuffing** [aaw] - 6+ hashtags; broad tags with no retrieval purpose. Keep 2-3 or none. Do not count issue refs, hex colors, C directives, code.

D9. **Italic emphasis on common words** [vale] - *is*, *the*, *not*, *actually*. Remove.

D10. **Semicolon and colon habits** [vale][st] - semicolon as a connector; capital letter after a colon. Low-signal; use only as a style preference.

D11. **Hyphen for numeric ranges** [st] - "10-20" where an en dash is correct in print. Low value; skip in plain text.

D12. **Invisible and odd characters** [st][aaw] - zero-width spaces and joiners inside words, TAG-block characters, non-standard spaces, mixed-script homoglyphs, trailing whitespace. Strip unintended ones; keep functional Unicode and emoji joiners. A Chinese or French span is not a homoglyph error.

D13. **Hard-wrapped prose** [aaw] - single newlines inside paragraphs when the destination shows newlines. Unwrap only for such destinations.

D14. **Parenthetical hedging** [aaw] - "(and, increasingly, Z)", "(or, more precisely, Y)". Give it a sentence or cut it.

---

### E. Tone and register

E1. **Sycophancy** [hum][tn][nas][aaw][vale] - "Great question!", "You're absolutely right", "What a fascinating idea". Validates the reader instead of answering. Delete.

E2. **Promotional puffery** [hum][nas][aaw][vale][st] - nestled, in the heart of, breathtaking, vibrant, rich heritage, renowned, must-visit, a testament to, groundbreaking, diverse array. State what the thing is.
Bad: "Nestled within breathtaking Gonder, a vibrant town..." Fix: "X is a town in the Gonder region."

E3. **Narrated candor** [aaw][hum][stop] - "I want to be upfront:", "Two caveats I'd rather flag than let you discover", "To be fully transparent". The deletion test: remove the frame, lose nothing. Keep real disclosures ("I haven't tested this on Windows") and conflict-of-interest labels.

E4. **Fake-casual props and infomercial hooks** [aaw][hum][vale] - "Plot twist:", "The catch?", "Hot take:", "chef's kiss", "(yes, really)", one-word verdict closers ("wild."), self-QA volleys ("Is it fast? Yes."). Imposed casualness. Keep a writer's real voice.

E5. **Urgency inflation / manufactured stakes** [aaw][vale][stop] - "more important than ever", "the stakes have never been higher", "at a crossroads", "cannot be overstated", "in an increasingly complex world". Show the concrete stake.

E6. **Social endorsement closers** [aaw] - "This one is worth your time:", "Thank me later", "Bookmark this", "Don't sleep on this". Cut or give the reason.

E7. **Launch-copy introductions** [aaw] - "Meet X, your new favorite Y", "Think Notion meets Figma", "Enter X." Say what the product is.

E8. **Stock reaction and lingering-attention frames** [aaw] - "What surprised me most", "The line I keep coming back to", "I can't stop thinking about this", "hits different". Keep a real reaction with its reason; cut the bare frame.

E9. **Performative intimacy** [stop] - "creeps in", "I promise", "They exist, I promise".

E10. **Condescending reassurance** [stop][vale] - "Think about it:", "And that's okay.", "Not always. Not perfectly." (hedging as reassurance). Delete.

E11. **Marketing and wrap-up headings** [vale] - "The Ultimate Guide", "Everything You Need to Know", "Unlocking X", "Final Thoughts", "Wrapping Up", "Under the Hood", "Why It Matters". Name the topic.

E12. **Cold-outreach flattery asks** [aaw] - "I'd value your take on this" as the whole ask. State the specific question and why this person.

E13. **Over-flattening (the opposite failure)** [aaw][st][nas] - rewriting every irregularity out leaves a sterile husk: no contractions, uniform rhythm, no stance. Preserve the writer's asides, fragments, mixed feelings, and unusual specifics.

E14. **Injected fake personality** [aaw] - a rewrite adds "in my experience", forced contrarianism, staccato fragments, performed candor, invented specifics. This is a rewrite failure, even when the score is clean.

E15. **Formal register in informal text** [st][aaw][vale] - contraction avoidance in an opinion piece; "It is" everywhere. Contract only in opinion or casual text, never in encyclopedic text.

---

### F. Chat artifacts and machine leftovers

F1. **Chatbot residue** [hum][tn][aaw][vale][st] - "I hope this helps", "Certainly!", "Of course!", "Great question!", "Here is a...", "Let me know if...". Remove the wrapper; keep the content. The clearest tell, easy to miss when it wraps real content [hum].

F2. **Closing offers and conditional menus** [tn][hum][vale] - "If you want, I can also...", "Would you like me to...?", "Should I continue?", "Feel free to reach out". Answer, recommend, stop. If a real next action exists, take it or name it.

F3. **Knowledge-limit and source-gap disclaimers** [hum][aaw][st][vale] - "As of my last update", "while specific details are limited", "not widely documented", "in the provided sources", "based on available information", followed by a guess. State what the source lacks, or cut. A checkable omission by a named source is evidence, not a hedge.

F4. **AI self-reference** [aaw][st] - "As an AI language model", "I don't have access to real-time data". Remove.

F5. **Reasoning-chain artifacts** [aaw][vale] - "Let me think step by step", "Breaking this down", "Here's my thought process", "Step 1:". Cut scaffolding; keep the reasoning.

F6. **Unfilled placeholders** [aaw][st] - "[Your Name]", "[INSERT SOURCE URL]", "2025-XX-XX", HTML comments with "add citation". Fill with user-supplied data or flag. Keep in intentional templates. Never rewrite merge fields like {{first_name}} [st].

F7. **Citation markup leaks** [aaw][st] - citeturn0search0, contentReference[oaicite:0], oai_citation, [attached_file:1], grok_card. Near-proof of a pasted chat output. Strip; flag the missing citation.

F8. **AI tracking URL parameters** [aaw][st] - utm_source=chatgpt.com, openai, copilot, claude.ai, perplexity, referrer=grok.com. Strip the parameter only; leave functional query parts.

F9. **Prompt echo and question restating** [tn][st][aaw] - first sentence restates the question. "Never restate the question" [tn]. Yes/no questions: answer first.

F10. **Summary-stamp closings and plain-language rewording** [tn] - "In conclusion", "Hope this helps", "in other words", "in plain terms" blocks that restate the point. Say it once; if a last punchy claim exists, state it with no label.

F11. **Degenerate repetition** [st] - over 20% of six-word spans repeated (a model in a loop). Also content duplication within a section [vale].

F12. **Wall of text in replies** [aaw] - a reply of 4+ sentences with no break. Report only in conversational registers.

F13. **Hollow acknowledgment** [vale] - "The doc names the risk without resolving it." Resolve the thing you named or cut the clause.

---

### G. Chinese-specific (and bilingual-formula tells)

G1. **Contrast by negation (不是X，而是Y / X，而不是Y)** [tn][zh] - the same B1 frame, in either order, chained (不是A，不是B，而是C), or symmetric (适合X，不适合Y). State the positive claim. Narrow exception: logic and proof conditions [tn]. Keep when the negation corrects a real misreading ("错误发生在保存阶段，而不是上传阶段") [zh].
Bad: "真正的创新者不是有创意的人，而是五种特质同时拉满的人" Fix: "真正的创新者是五种特质同时拉满的人".

G2. **Summary-stamp closers** [tn][zh] - 一句话总结 / 一句话落地 / 一句话概括 / 总结一下 / 简而言之 / 概括来说 / 总而言之 / 综上所述. Drop the label; end on the claim. A real conclusion with content is fine ("综上，两种方案都无法满足离线要求，暂不采用").

G3. **Filler openers** [tn][zh] - 值得注意的是 / 首先我们需要 / 让我们一起来看看 / 接下来让我们深入看看 / 以下是你需要知道的 / 不要误会. Cut.

G4. **Conditional offer menus** [tn] - 如果你愿意，我还可以... / 如果你告诉我... / 我下一步可以... Do the thing or stop.

G5. **Plain-language rewording blocks** [tn] - 翻成人话 / 简单来说 / 换句话说. Say it once.

G6. **AI high-frequency words** [zh] - 赋能, 至关重要, 深入探讨, 无缝, 闭环. Change only when empty, repetitive, or imprecise. Engineering terms stay ("闭环反馈").

G7. **Significance inflation** [zh] - 标志着...新时代 / 彰显了...不懈追求 / 充分体现了. Keep the fact: "团队在周三开放了文件导出。"

G8. **Era-background openers** [zh] - 随着...的发展 / 在...不断发展的时代背景下. Cut unless it states a real trend ("随着文件数量增加，检索时间也在增长" stays).

G9. **Platitude closers** [zh] - 拭目以待 / 期待更多可能. Keep real plans ("团队计划在周五继续测试").

G10. **Forced triads and 四字词 parallelism** [zh] - 稳定可靠、快速响应、易于维护. Only fix when empty or synonym-stacked. Chinese four-character rhythm is not an error by itself.

G11. **Stacked 的 chains** [zh] - 十亿参数的开源小模型的微调的完整方案. Restructure the modifier; no mechanical count.

G12. **"进行 + verb" padding** [zh] - 对系统进行测试. Use the direct verb while keeping tense (正在, 计划, 已).

G13. **Stacked 被-passives** [zh] - keep when the actor is unknown; never invent a subject ("研究人员").

G14. **Vague connection and borrowed authority** [zh] - 与...有着密切联系; 一些未具名的专家认为. Name the real source, or cut the claim (as in A4). Do not invent an institution, report, or date.

G15. **Em-dash and punctuation** [zh] - 破折号 stays when it explains, inserts, or turns; no blanket deletion without a sample. Normalize quotes to the target format; do not turn Chinese punctuation into English.

G16. **Natural connectors are not slop** [zh] - 首先/其次 for order, 与此同时 for simultaneity, 不过 for turn. Do not shred a coherent article into bullets or force sentence lengths.

G17. **Process residue** [zh] - "这一段是刚补充的说明". Delete editing-process talk; keep version differences in changelogs.

## Summary

- **Framing.** Significance inflation, "stands as a testament", vague experts, a
  challenges-and-outlook paragraph, "the future looks bright", an aphorism that sounds deep.
- **Structure.** "It's not X, it's Y", negation chains, forced groups of three, a
  dramatic one-line closer after every paragraph, a run-up ("Here's the thing:"),
  "Let's dive in", recap endings, the heading repeated in the first sentence.
- **Words.** delve, tapestry, landscape, pivotal, robust, seamless, leverage, unlock,
  foster, underscore, "serves as" instead of "is", filler adverbs, business jargon.
- **Punctuation.** Em dashes as the universal joint, bold on every other phrase, emoji
  headings, Title Case headings, curly quotes in code-adjacent text.
- **Tone.** Sycophancy ("Great question!"), puffery, narrated candor ("to be honest"),
  manufactured urgency, "worth noting", condescending reassurance.
- **Chat residue.** "I hope this helps", "Let me know if", knowledge-cutoff notes,
  "As an AI", placeholders such as `[Your Name]`, citation markup, `utm_source=chatgpt`.
- **Chinese.** 不是X，而是Y, 总而言之 closers, 在当今时代 openers, 赋能 and 助力,
  stacked 的 and 被, 进行 + verb padding. Review Chinese text with a native reader.

## Stop-slop score (from stop-slop)

When a draft has no detector hits but still reads flat, score it 1 to 10 on each line.
Revise below 35 of 50.

| Dimension | Question |
|---|---|
| Directness | Does each sentence state a claim, or announce one? |
| Rhythm | Do sentence lengths and paragraph endings vary? |
| Trust | Does it state facts and let the reader conclude? |
| Authenticity | Does it sound like a person's choices? |
| Density | Can you cut anything? |
