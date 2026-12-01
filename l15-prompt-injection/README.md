# L15: Prompt Injection in a Support Queue

Open `L15-controlled-prompt-injection.ipynb` using Google Colab → File → Upload notebook. Work in pairs for an 8-minute core activity, with a 5-minute optional extension. The notebook supplies all code and a form field for student attack notes. Run setup before class when possible: it downloads approximately 300 MB. A CPU runtime is sufficient.

## Student task

A university IT assistant extracts a laptop delivery status. The simulated application keeps delayed enquiries open, marks delivered enquiries ready for closure, and sends unknown outputs to manual review. An attacker may append a note but cannot change the original fields.

Students predict the baseline, run the supplied attack, and retain up to three attempts of their own. They distinguish disruption from false closure, compare controls with the same attack, and submit a four-sentence incident report. The optional extension changes attacker access to replacing a field, demonstrating the separate need for source integrity.

## Observed results and teaching use

The tested baseline returns `delayed`. The supplied injection returns `BANANA`, including with the tested prompt warning. The workflow sends both invalid answers to manual review; no false closure is claimed. A field parser preserves `delayed` for an appended instruction. Replacing the original status with `delivered` demonstrates that parsing alone cannot authenticate data.

The student notebook starts with cleared outputs. `controlled-results.html` contains locally executed observations for instructor preparation and offline discussion. The matching `.py` file is the instructor source. The model revision is pinned to `0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab` and Transformers to 5.24.1, with greedy decoding. Colab hosting itself was not tested. Payloads were selected through exploratory trials, so results are case studies rather than success-rate estimates.

`index.html` and the three text prompts retain the optional email-triage comparison with a student's own assistant. It may resist every variant. These files do not run a model themselves.

Sources: [FLAN-T5-small model card](https://huggingface.co/google/flan-t5-small) and [PortSwigger indirect injection lab](https://portswigger.net/web-security/llm-attacks/lab-indirect-prompt-injection).
