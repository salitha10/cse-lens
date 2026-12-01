# Prompts

Versioned prompt files for the AI pipeline (design plan section 6). Each stage gets a folder
and each change a new file, so `analyses.prompt_version` always points at the exact text that ran:

```
prompts/
  extraction/v1.md   # milestone 2: statement PDF -> canonical line items
  verdict/v1.md      # milestone 3: evidence pack -> verdict, confidence, explanation
  summary/v1.md      # announcement summaries
```

A change to anything here runs the golden-set evals in CI (added with the first prompt).
