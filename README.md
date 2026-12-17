<img src="icon.svg" alt="" width="112" align="right">

# Learning Kit

**Read nonfiction in a third to a half of your usual time, use it the same day, and still know it a month later.**

Five small tools in one window: Multi-Pass Reading, which takes a book or article through short timed passes and scores the result, plus flashcards, quizzes, a speed reader for light reading, and a typing trainer. Free, offline, no account. Runs on Windows, Mac and Linux.

![Learning Kit: a Multi-Pass reading, pass 4 of 8, with its timer](docs/pass.png)

*One pass at a time: what it's for, how to do it, and a clock. The first time you open the app, a tutorial walks you through every tool, and you do one real thing at each step.*

---

## Why this exists

Most people read every nonfiction book the same way: first word to last, at one speed, once. A 250-page book takes five or six hours, and two weeks later they couldn't say three things it taught them.

We ran into this the hard way. We took a well-known weekend speed-reading course, used its methods on our own reading, and kept notes. Some parts clearly helped: looking at how a book is built before reading it, writing questions first, and explaining the book out loud afterwards. Its central promise, taking in whole pages at a glance, didn't hold up, and the research doesn't support it (Rayner et al. 2016).

So we did what the course didn't: **we checked every step against reading and memory research,** about 35 studies and reviews, and gave every claim a verdict: supported, partly supported, untested or rejected. What survived is the **Multi-Pass Reading System**. It has three working ideas:

> **Your eyes have a speed limit, so read less, not faster. Choose how deep you need a book before you start. Pull what you read back out of your head before you close the book.**

Re-reading and highlighting *feel* productive, but they rate "low" for learning. Testing yourself and spreading study out are the only two of ten common study methods rated "high" (Dunlosky et al. 2013). Every tool here is built on that.

## What it can replace

| If you use… | It's good at… | What's missing, and what Learning Kit does instead |
|---|---|---|
| **Anki** | Spaced flashcards, very flexible | It starts blank, so you decide what's worth a card and how to read the book. Here **Multi-Pass Reading** produces your questions and answers as you read, and **Flashcards** keep the facts. |
| **Quizlet** | Making and sharing study sets | It's built around studying a set now. Here the **Quiz** shows *why* after every answer and drills only the ones you missed. Your history stays on your computer. |
| **Blinkist** and other book-summary apps | The gist of a book in 15 minutes | Reading someone else's summary is re-reading, so little of it sticks. Here a **Gist** reading takes about a sixth of your normal time, and you answer your own questions from memory before you close the book. |
| **Readwise** and other highlight-review apps | Resurfacing your highlights | Seeing a highlight again is still re-reading. Here you map the book from memory, then check it, and your **scorecard** shows what you actually kept. |
| **Spreeder** and other speed-reading apps | Pushing your words-per-minute up | Flashing words removes your ability to glance back, so you understand less of hard text. Here the time saving comes from reading less of the book, not from reading faster. The **Speed Reader** is for light reading only, and Left jumps back a sentence. |

## The tools

| Tool | What it does |
|---|---|
| **Multi-Pass Reading** | Plan a reading from your own reading speed and a chosen depth, do it in timed passes, score it with six checks, and log it toward twenty hours of practice. Your notes go into a Markdown file per text. |
| **Flashcards** | Spaced review from a plain text file (`question :: answer`). Cards you know come back less often. |
| **Quiz** | Multiple choice from a JSON deck, with the reason after every answer. Drills the ones you missed. Comes with a deck for each unit of the Multi-Pass workbook. |
| **Speed Reader** | One word at a time in the same spot. For light reading. |
| **Typing** | Learn the Colemak keyboard layout on your normal keyboard, with no settings changed. |

## Download

Free, no account. Get the file for your computer from the [latest release](https://github.com/sebaytlabs/learning-kit/releases/latest):

| Your computer | File | Then |
|---|---|---|
| Windows 10 or 11 | `LearningKit-<version>-windows-setup.exe` | Run it. If Windows says *Windows protected your PC*, click **More info → Run anyway** (once). |
| Mac with Apple chip (M1 and later) | `LearningKit-<version>-mac-ARM64.dmg` | Open it and drag Learning Kit to Applications. The first time, macOS says it can't check the app: open **System Settings → Privacy & Security**, scroll down and click **Open Anyway** (once). |
| Mac with Intel chip | `LearningKit-<version>-mac-X64.dmg` | Same as above. |
| Linux | `LearningKit-<version>-x86_64.AppImage` | Make it runnable (right-click → Properties → *Allow executing*, or `chmod +x` it), then double-click it. |

The apps aren't signed with a paid developer certificate yet, which is why Windows and macOS ask once.

## Start

To run it from source instead, you need Python 3.9 or newer.
- **Windows and Mac:** the installer from [python.org](https://www.python.org/downloads/) includes everything.
- **Linux:** also run `sudo apt install python3-tk` (or your distro's equivalent).

```
git clone https://github.com/sebaytlabs/learning-kit
cd learning-kit
python3 learning_kit.py
```

The first time, a **tutorial** runs by itself. A ring shows one part of the window at a time, a card beside it says what that part is for, and you do one real thing before moving on:
1. Add something to read to your queue.
2. Plan it and start its first pass.
3. Review a flashcard.
4. Answer a quiz question.
5. Try the speed reader.
6. Type a few letters in Colemak.

It takes about five minutes. The **▶ Tutorial** button runs it again any time. **F1** on any page explains that page.

Your data lives in `~/.learning-kit/`: your reading log and notes, card progress and quiz history. Set `LEARNING_KIT_HOME` to keep it somewhere else, such as a synced folder.

## Multi-Pass Reading, step by step

**1. Plan.** Give the length (pages, or words for an article) and choose a depth. The budget is your own normal reading time divided by the depth's number. The app works out your normal time from your reading speed, which you measure once.

| Depth | Budget | What you come away with |
|---|---|---|
| **Gist** | normal time ÷ 6 | What the book argues, how it's organized, and answers to your most important questions. Enough to decide whether to read it, or to talk about it briefly. It doesn't rival a full reading. |
| **Working** | normal time ÷ 3 | The main idea of every important chapter, detailed answers to your questions, a map you can talk from, and page anchors to pull any passage in seconds. Enough to apply it. |
| **Mastery** | normal time ÷ 2 | Everything in Working, plus the parts that matter read through in full. Half is the only ratio research has tested. |

**2. Read it in passes,** each with one job and a timer, all in one sitting:

| Pass | Job | Share of a Working budget |
|---|---|---|
| 0 Aim | One sentence ending "...so that I can ___". Choose the depth, set the timer. | about 3% |
| 1 Survey | Covers, contents, the start of the introduction, the end of the last chapter. Go on or stop. | about 8% |
| 2 Scan | Every page, a second or two each, mapping where things are. | about 10% |
| 3 Question | Key terms, then your questions. Question 1 is always: *what is the author's main argument, and the strongest reason they give?* | about 8% |
| Reset | Optional: two minutes away from the page. | 2 minutes, extra |
| 4 Hunt | Find and read closely only what answers your questions, two pages at most at a time, noting the page and top, middle or bottom. | about 50% |
| 5 Read-through | Mastery only: the important chapters start to finish. | added time |
| 6 Lock-in | Book closed: map it, explain it aloud for 2 minutes, mark what you're unsure of. Then open it, fix, and anchor every branch. | about 21% |

If a pass runs over, the app takes the time out of the hunt, never the lock-in.

**3. Score it** with six checks, against the text and not your feelings: time against budget, a 2-minute explanation, questions answered from memory (80% or better), errors (2 or fewer), gaps (fewer each time), and seconds to pull an exact sentence (15 or fewer; the app has a stopwatch for it). For every check you miss, it shows the likely cause and the one thing to change, and reminds you of that change at your next reading.

**4. Practise.** Every reading is logged toward twenty hours, in three stages: articles first, then short books, then full books. Each stage starts at Mastery. After two readings in a row that meet every target, the app recommends Working, and after a Working miss it moves you back to Mastery. So your speed comes from your results, not from a target time. At 5, 10 and 20 hours it asks for a checkpoint: read at Working depth, then count how many points of an independent summary (a review, a study guide) your map caught. The log is also saved as a spreadsheet file (`practice-log.csv`).

The method itself isn't written into the code. It's a data file, `methods/multi-pass.json`, made from the same source as the system's workbook. Change the method there and the app follows.

### Why each part is there, and what the evidence says

| Claim | Verdict | Evidence |
|---|---|---|
| Training your eyes lets you read thousands of words a minute with full understanding. | Rejected | Clear vision covers about 15 characters a glance; understanding falls sharply above about 600 words a minute (Rayner et al. 2016; McConkie & Rayner 1975; Carver 1985). |
| Selective reading (survey, scan, hunt) gets a text's main ideas in a fraction of the time. | Partly supported | Skimming the whole text beat reading half of it on important ideas in one experiment, not in another, and never on details (Duggan & Payne 2009). |
| In half your normal time, selective reading can match a full reading on the main ideas. | Partly supported | Half is the one ratio tested (Duggan & Payne 2009). Skimming without a target loses important and unimportant material alike (Masson 1982), which is why every reading has an aim and questions. |
| A third of your normal time (Working) keeps the main ideas and your answers. | Untested | No study has tested it. The scorecard and the checkpoints test it on you. |
| Writing questions before reading improves learning of what they ask. | Supported | 97 comparisons pooled (St. Hilaire et al. 2024). |
| Recalling it from memory right after reading makes it usable now. | Supported, with a limit | Testing beats restudy at delays under a day too (Rowland 2014; Adesope et al. 2017), but five minutes later rereading did as well (Roediger & Karpicke 2006). The immediate gain is finding and fixing your gaps. |
| You have to sleep on it before you can use it. | Rejected | Sleep helps you keep it (Diekelmann & Born 2010), not use it. |
| Page anchors let you pull a passage in seconds. | Plausible, weakly supported | People remember where information is better than the information (Sparrow et al. 2011), but a related finding failed to replicate (Camerer et al. 2018). You time it yourself. |
| You can tell how well you understood by how it feels. | Rejected | Readers judge their own understanding poorly (Thiede et al. 2003). Hence the scorecard. |
| Twenty hours of practice makes the skill usable. | A rule of thumb | Kaufman's working figure (Kaufman 2013); practice with fast feedback is what drives improvement (Ericsson et al. 1993). |

**What we left out:**
- **Taking in pages at a glance.** The eye sees only a few letters sharply at a time, and no study we found shows meaning taken in from pages without reading them. The scan maps where things are. It doesn't absorb them.
- **Waiting days between sittings.** An earlier version of this app spread a book over a month. Spacing helps you *keep* a book, so that's what Flashcards and Quiz are for. It isn't needed to *use* one, so a reading now happens in one sitting.
- **"Learning styles" and left-brain/right-brain claims.** Well-documented myths (Pashler et al. 2008; Nielsen et al. 2013).

### About speed reading

The speed reader is honest about what it's for. Showing words one at a time feels fast, but it takes away the glances back that reading depends on, so you understand less of hard material. The large review on this concludes that doubling or tripling reading speed without losing comprehension is unlikely (Rayner et al. 2016). Use it for light reading, and press **Left** to jump back a sentence whenever you need it.

### About the flashcard schedule

A card you get right comes back in 2 days, then 4, 8, 16, and every 32 days after that. A card you miss comes back the next day and starts over. Spacing your reviews out matters a lot: students who recalled each answer once in each of three spaced sessions kept 68% a week later, against 26% for three recalls in one session (Rawson et al. 2018, reviewed in Rawson & Dunlosky 2022). The exact schedule matters much less: experiments find growing gaps and equal gaps about the same over the long run (Karpicke & Roediger 2007; Latimier et al. 2021). We use growing gaps because they keep the daily pile small.

### About Colemak

Colemak is a keyboard layout that puts about three-quarters of your typing on the home row, against about a third on QWERTY, so your fingers travel less. Whether that makes you *faster* is not well established. Most of the case for it is comfort. Expect your speed to drop for several weeks while you learn. The Typing page lets you try it without changing any settings, so you can decide before you commit.

## Make your own decks and cards

Both can be made inside the app: **New card file** and **Add cards** on the Flashcards page, and **New deck** on the Quiz page. Your own files are kept in `~/.learning-kit/my-cards/` and `~/.learning-kit/my-decks/`. The file formats are below if you'd rather write them by hand.

**Cards:** a `.txt` file, one card per line:

```
What is spaced review? :: Seeing a card again just before you'd forget it
```

**Quiz deck:** a `.json` file:

```json
{"title": "My book", "questions": [
  {"q": "Question?", "options": ["right", "wrong", "wrong"], "answer": 0, "why": "Because ... (p. 12)"}
]}
```

`answer` is the position of the right option, counting from 0. Options are shuffled every run. If a deck has a mistake in it, the Quiz page names the question and keeps the rest of your decks working.

## Screenshots

![Home: five tools.](docs/home.png)
*Home: five tools.*

![Planning a reading: length, depth, and the budget split between the passes.](docs/plan.png)
*Planning a reading: length, depth, and the budget split between the passes.*

![After a reading: six checks, the fault finder, and the one thing to change.](docs/score.png)
*After a reading: six checks, the fault finder, and the one thing to change.*

![Quiz: every answer shows why, with its source.](docs/quiz.png)
*Quiz: every answer shows why, with its source.*

![Typing: learn Colemak on your normal keyboard.](docs/typing.png)
*Typing: learn Colemak on your normal keyboard.*

## Related tools

These come from the same studio and the same problem: learning a lot with little time.

- **[Transcribe Folder](https://github.com/sebaytlabs/transcribe-folder).** Turn lectures, courses and talks into searchable text, then pull your questions and cards from it.
- **[SimpleBrain](https://github.com/sebaytlabs/simplebrain).** A notes app with a *Learning Note* for each book, linked to everything else you know.
- **[Day Blocks](https://github.com/sebaytlabs/day-blocks).** Give reading a fixed block in your week, so the twenty hours of practice actually happen.

## Limits, plainly

- The tested evidence mostly comes from students and short texts. Whole books are a reasonable extension, not a tested one, and the Working and Gist ratios are untested: your scorecard is the test.
- The app doesn't know your book. The aim, questions and map are yours, and their quality is what you get out.
- Twenty hours is a rule of thumb, not a guarantee.
- No sync between devices. Point `LEARNING_KIT_HOME` at a synced folder if you need that.

## Sources

- Adesope, O. O., Trevisan, D. A., & Sundararajan, N. (2017). Rethinking the use of tests: a meta-analysis of practice testing. *Review of Educational Research*, 87(3), 659–701.
- Camerer, C. F., et al. (2018). Evaluating the replicability of social science experiments in Nature and Science between 2010 and 2015. *Nature Human Behaviour*, 2, 637–644.
- Carver, R. P. (1985). How good are some of the world's best readers? *Reading Research Quarterly*, 20(4), 389–419.
- Diekelmann, S., & Born, J. (2010). The memory function of sleep. *Nature Reviews Neuroscience*, 11, 114–126.
- Duggan, G. B., & Payne, S. J. (2009). Text skimming: the process and effectiveness of foraging through text under time pressure. *Journal of Experimental Psychology: Applied*, 15(3), 228–242.
- Dunlosky, J., et al. (2013). Improving students' learning with effective learning techniques. *Psychological Science in the Public Interest*, 14(1), 4–58.
- Ericsson, K. A., Krampe, R. T., & Tesch-Römer, C. (1993). The role of deliberate practice in the acquisition of expert performance. *Psychological Review*, 100(3), 363–406.
- Karpicke, J. D., & Roediger, H. L. (2007). Expanding retrieval practice promotes short-term retention, but equally spaced retrieval enhances long-term retention. *JEP: Learning, Memory, and Cognition*, 33(4), 704–719.
- Kaufman, J. (2013). *The First 20 Hours: How to Learn Anything... Fast!* Portfolio/Penguin.
- Latimier, A., Peyre, H., & Ramus, F. (2021). A meta-analytic review of the benefit of spacing out retrieval practice episodes on retention. *Educational Psychology Review*, 33, 959–987.
- Masson, M. E. J. (1982). Cognitive processes in skimming stories. *JEP: Learning, Memory, and Cognition*, 8, 400–417.
- McConkie, G. W., & Rayner, K. (1975). The span of the effective stimulus during a fixation in reading. *Perception and Psychophysics*, 17, 578–586.
- Nielsen, J. A., et al. (2013). An evaluation of the left-brain vs. right-brain hypothesis with resting state functional connectivity MRI. *PLoS ONE*, 8(8), e71275.
- Pashler, H., et al. (2008). Learning styles: concepts and evidence. *Psychological Science in the Public Interest*, 9(3), 105–119.
- Rawson, K. A., & Dunlosky, J. (2022). Successive relearning: an underexplored but potent technique. *Current Directions in Psychological Science*, 31(4), 362–368.
- Rayner, K., Schotter, E. R., Masson, M. E. J., Potter, M. C., & Treiman, R. (2016). So much to read, so little time: how do we read, and can speed reading help? *Psychological Science in the Public Interest*, 17(1), 4–34.
- Roediger, H. L., & Karpicke, J. D. (2006). Test-enhanced learning: taking memory tests improves long-term retention. *Psychological Science*, 17(3), 249–255.
- Rowland, C. A. (2014). The effect of testing versus restudy on retention: a meta-analytic review of the testing effect. *Psychological Bulletin*, 140(6), 1432–1463.
- Sparrow, B., Liu, J., & Wegner, D. M. (2011). Google effects on memory: cognitive consequences of having information at our fingertips. *Science*, 333, 776–778.
- St. Hilaire, K. J., Chan, J. C. K., & Ahn, D. (2024). Guessing as a learning intervention: a meta-analytic review of the prequestion effect. *Psychonomic Bulletin and Review*, 31, 411–441.
- Thiede, K. W., Anderson, M. C. M., & Therriault, D. (2003). Accuracy of metacognitive monitoring affects learning of texts. *Journal of Educational Psychology*, 95(1), 66–73.

## Tests

```
python3 -m unittest discover tests
```

## License

MIT. Made by [Sebayt Labs](https://sebaytlabs.com). We build free tools when the usual ones are too expensive, too complicated, or don't do the job.
