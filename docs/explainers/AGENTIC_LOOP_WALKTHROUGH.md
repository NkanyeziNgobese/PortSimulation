# Agentic Loop Walkthrough (Option B)

This doc keeps the narrative framing separate from code comments.
Use it when you need a short, spoken-friendly walkthrough.

## Interview Q&A

Q: "Why only one iteration?"
A: We keep Option B to one iteration because repeated loops create:
- Long runtimes (reviewers need fast verification)
- Messy artifacts (multiple runs create many folders and harder audit trails)
- Confusing narrative (harder attribution: which action caused which improvement?)

For governance and reviewer experience, one iteration is the clean, auditable default.
