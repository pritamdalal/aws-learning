# aws-learning
Project to consolidate AWS learning.

## Learning workflow

1. Capture questions and answers in [research/inbox](research/inbox/).
2. Review and file notes by service in [research](research/).
3. Try out ideas in [examples](examples/) using the shared root Python environment.
4. Consolidate reviewed material in [book/chapters](book/chapters/). Add each chapter to the chapter list in [book/_quarto.yml](book/_quarto.yml) when ready.

## Preview and publish

Run `quarto preview book` from the repository root. To build without a preview server, run `quarto render book`.

In **Settings → Pages → Build and deployment**, select **GitHub Actions** as the source. The site is public. Review the book before pushing to `main`.

Each push to `main` runs **Publish AWS Learning**. GitHub renders the Quarto source and deploys only `book/_book/` to [GitHub Pages](https://pritamdalal.github.io/aws-learning/). Keep that generated directory out of Git. You can also run the workflow manually from **Actions**.
