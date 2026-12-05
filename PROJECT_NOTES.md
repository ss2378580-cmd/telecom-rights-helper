# Project notes (draft for the submission: check every point and rewrite in your own words)

## Problem and users
Indian mobile and broadband users need to know their rights and procedures (porting, complaints, spam,
unwanted services, vouchers). The information is spread over many TRAI pages and a long handbook.
TODO (group): add your own evidence that this is a problem (survey, interviews). None has been collected.

## Dataset
| Source | Size | Date |
|---|---|---|
| TRAI FAQ pages, 17 categories, trai.gov.in/faqcategory/... | 78 Q&A | see `fetched` in data/trai_faqs.json |
| TRAI Consumer Handbook on Telecommunications | 60 PDF pages | May 2018 |

Preprocessing: HTML tags removed, question numbers removed, exact duplicates dropped, whitespace
normalised, cover/contents pages skipped. 239 chunks in total.
Not used: TRAI porting "Customer Guide" (outdated; it was downloaded but is not indexed).

## Pipeline choices
- Chunking: 800 characters, 120 overlap. The embedding model reads at most 256 tokens. FAQ answers keep
  their question on every piece. Other sizes were NOT compared.
- Embeddings: all-MiniLM-L6-v2. Free, small, runs on a laptop. English only.
- Vector store: ChromaDB, cosine distance, saved on disk.
- Retrieval: top 4, with 2 places reserved for FAQ text.
- Refusal, two layers: best score below 0.40, or the model replies NOT_FOUND.
- Generation: Gemini or Groq, temperature 0, context-only prompt with numbered citations.

## Results without the answer model (results.csv)
| Measure | First version | After retrieval fix |
|---|---|---|
| Retrieval hit@4 (14 supported) | 9/14 | 13/14 |
| Supported wrongly refused | 1/14 | 1/14 |
| Unsupported refused by score alone (6) | 4/6 | 4/6 |

Caveat: the fix was chosen after seeing these 20 questions, so 13/14 is optimistic. Add new questions
of your own and report those separately. "Hit" means a chunk from the expected FAQ category was
retrieved; it does not prove the answer is right.

## Failures found
1. Old document crowded out new: handbook chunks outranked current FAQs. Fixed by reserving FAQ places.
2. Sources conflict: porting charge is Rs 19 in older material and Rs 6.46 in the current FAQ.
   The old handbook can still be retrieved, so check porting answers carefully.
3. Hinglish "paise kat gaye for a caller tune..." is wrongly refused (English-only embeddings).
4. "Jio's cheapest plan" and "Airtel's profit" score 0.42, above the 0.40 cut-off. Only the model's
   NOT_FOUND rule can refuse them. NOT YET TESTED.
Ideas: multilingual embedding model, reranker, date-aware ranking, compare chunk sizes.

## Still to do
- Add an API key, run `evaluate.py --answers`, grade the `correct` and `grounded` columns by hand.
- Prompt history: only one prompt exists so far (PROMPT in rag.py). Test it, change it where it fails,
  and record initial -> refined -> final with example outputs. Do not invent these.
- AI use: this code and draft were written with Claude. Record the errors you find in it.
- Final recommendation, 5-minute slides, backup screen recording.

## First run with the answer model (Groq openai/gpt-oss-120b, prompt v1)
Saved in results_answers_prompt_v1.csv. Not yet graded against sources by a person.
- All 6 unsupported questions were refused.
- 12 of 14 supported questions were answered. Wrongly refused: the Hinglish caller-tune question and
  "What is national roaming?" (although search retrieved a roaming source).
- Broadband speed: the model reported that the FAQ and the 2018 handbook disagree.
- Porting steps leaned on the 2018 handbook; check them against the current FAQ.
- The model name first used (llama-3.3-70b-versatile) returned error 404 and was replaced.
- The model sometimes used different citation brackets; the app now converts them.

## Second round of fixes
| Problem | Cause | Fix |
|---|---|---|
| Hinglish question refused | English-only embeddings | If the first search scores low, the model rewrites the question in English and search runs again |
| Old porting steps used | 2018 handbook out of date (UPC validity 15 days vs 4; charge Rs 4 vs 6.46) | Handbook pages 23-25, 47 and the porting part of page 46 are no longer indexed (239 -> 227 chunks) |
| "What is national roaming?" refused | The documents give charges but no definition | Not a bug: the test label was corrected to "should be refused" |

The answer prompt itself was NOT changed; the only new prompt is the rewrite prompt (REWRITE in rag.py).

Same 20 questions, with answers (results_answers_prompt_v1.csv -> results_with_answers.csv): the Hinglish
caller-tune question is now answered; all 13 supported questions answered; all 7 unsupported refused.
New held-out questions (results_with_answers_held_out.csv): 5 of 6 supported answered, 3 of 3 unsupported
refused. Failure left in on purpose: "How long is my porting code valid?" was refused although the FAQ
says 4 days (30 in J&K, Assam, North East). It uses "porting code" instead of "UPC".
Unsupported questions that pass the score cut-off rely on the model's NOT_FOUND rule.
The earlier "Failures found" and results table above describe the first version.

## Prompt refinement
The app now uses prompt v3; this replaces the notes above saying only one prompt exists. See PROMPT_HISTORY.md.

## Chat behaviour added after user testing
Found by trying the live app: "hi" and "more details" were refused.
- Greetings, "how are you" and thanks get fixed replies (no documents, no sources).
- Follow-ups are rewritten into standalone questions using only the previous question.
- When there is no direct answer, cited related information can be shown, labelled as not a direct answer.
- Unrelated questions are still declined. In the held-out set, "Which operator has the best network in my
  city?" now shows labelled related information instead of a refusal. Conversation checks: chat_test.py.
