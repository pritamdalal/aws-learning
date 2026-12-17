# AWS learning workflow

- For AWS research questions, save the question and answer in a standalone Quarto document under `research/inbox/` unless the user requests otherwise. Use descriptive lowercase hyphenated filenames. Preserve existing notes.
- Include the research date and links to authoritative AWS sources. Distinguish verified findings from open questions.
- Leave notes in the inbox until the user requests organization. Use lowercase service directories or `research/cross-service/` for reviewed notes.
- Put standalone Python examples in `examples/<service>/` and share the root uv environment.
- Edit the book only on request. Synthesize reviewed findings into self-contained chapters and retain the original research. Check book changes with `quarto render book --to html`.
- Publish only on explicit request.
