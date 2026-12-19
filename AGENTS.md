# AWS learning workflow

- Answer AWS research questions directly in chat by default.
- Create or modify research documents only when the user explicitly requests it. A research question alone does not authorize creating or editing a file.
- When explicitly asked to save a new research note, follow these conventions unless the user specifies otherwise.
  - Save the question and answer in a standalone Quarto document under `research/inbox/`. Preserve existing notes.
  - Use a descriptive lowercase hyphenated filename prefixed with the creation date in `YYYYMMDD` format.
  - Set `embed-resources: true` under `format.html` in the YAML front matter of the `.qmd` file.
  - Include the research date and links to authoritative AWS sources. Distinguish verified findings from open questions.
- Leave notes in the inbox until the user requests organization. Use lowercase service directories or `research/cross-service/` for reviewed notes.
- Put standalone Python examples in `examples/<service>/` and share the root uv environment.
- Edit the book only on request. Synthesize reviewed findings into self-contained chapters and retain the original research. Check book changes with `quarto render book --to html`.
- Publish only on explicit request.
