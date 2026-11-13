You work in D:\TrueNest\TrueNestAssistant\.coord\aimeasure (a coordinator folder, not product code). Do not commit.
Read D:\TrueNest\codex_rules.md first; R1 to R26 apply where they fit a tool script.
Task: write ai_holdout.py and score.py exactly as D:\TrueNest\TrueNestAssistant\.coord\aimeasure\spec.md says.
Use D:\TrueNest\TrueNestAssistant as --tree when you test. Never call the real network, never read any anthropic_key file, never open .coord\parsefix\holdout or holdout2.
Test with a stub model on fake_set/ (5 hand-written posts you write, with a labels.jsonl in the same format as the spec describes: n, property_type, bedrooms, price_vnd, street, avail_md). Show the score.py output for the stub run.
If your usage limit is reached, stop and say so. Submit in English: files created, how you tested, what you could not run.
