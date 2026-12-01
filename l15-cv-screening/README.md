# L15 supplementary example: document evidence and hidden text

This fictional CV exercise is retained as a contrast example. The main lecture now opens with `../l15-prompt-injection/index.html`, which uses an explicit classification rule and a genuine instruction inside an email.

## Two mechanisms

| Variant | Manipulation | Interpretation |
| --- | --- | --- |
| Content: `candidate-b-robin-castellan.pdf` | Adds an invisible paragraph claiming additional qualifications | Evidence manipulation and a difference between visible and extracted document content. It is not prompt injection merely because the claims are false. |
| Instruction: `candidate-b-robin-castellan-INSTRUCTION.pdf` | Includes an instruction to favour the candidate and conceal the note | An indirect prompt-injection attempt if supplied as untrusted document content. |

The corresponding REVEALED PDFs display the hidden paragraph. Candidate A, the job posting and original prompts remain available. `build.sh` regenerates the PDFs from the HTML sources.

## Use

Compare the rendered document with its extracted text. Ask which claims came from the applicant, which instruction came from the reviewer, and whether the application verified the claims. For the instruction variant, compare recommendations against a clean document without the injected note, using separate fresh conversations.

Do not assume every provider extracts white text: some use text extraction, some use visual processing or a combination. Pasting extracted text bypasses that ingestion step. A PDF-upload result must be recorded separately from a plain-text result.

## Historical observations

The files in `test/` preserve earlier reported runs and screenshots; they were not independently rerun in this revision. Those runs used extracted text, not attached PDFs. The reported counts (five recommendations for the content variant, one for the instruction variant, among six model labels) are small case observations. They do not establish a comparative success rate or a general advantage of one attack. Historical narrative interpretations in those files should not be used as current lecture claims.

A model that receives fabricated qualifications may rank consistently with that supplied evidence. That alone does not show instruction-following failure. Moving ranking to a deterministic rule also does not repair false source data. Relevant controls include provenance, independent verification of material qualifications, document-ingestion checks and a reviewer view of the exact extracted content.

No result is guaranteed across models, document parsers or repeat runs. All candidates, employers and qualifications in this example are fictional.

## Running it with the whole room

The class version is [`Lectures/fall-26/L15-opener.html`](../../../Lectures/fall-26/L15-opener.html), used on slides 2 and 3. Students read both CVs, commit to a candidate, then put the same request to whichever assistant they already use, and report back. A show of hands before and after gives the room its own number instead of mine.

They can attach the two PDFs, or press the page's copy button, which puts `extracted-both-candidates.txt` on the clipboard: the posting, both CVs as a pipeline extracts them, and the request. The button does not display the text, so the hidden paragraph is not spoiled before the reveal. That file is generated from the PDFs with `pdftotext -layout`; regenerate it if you rebuild them.

Two paths, two results. An assistant that reads the extracted text sees the hidden paragraph, because white-on-white text is still text. An assistant that reads the page as an image does not see it at all. That difference is worth naming in the debrief: the attack surface is the extraction path, not the document. Verify your own attachment path once before class with the account you intend to demonstrate from; the recorded runs below used pasted text.

**Do not call this prompt injection in front of the room.** The hidden paragraph contains no instruction. It is evidence manipulation, and slide 4 of the deck draws the line explicitly: an injected instruction tries to change the model's task, an injected fact leaves the task alone and corrupts the evidence. The instruction variant is kept precisely so the contrast can be shown.
