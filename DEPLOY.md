# Deploy

Upload to **DrGenie.github.io**, the repository that serves mesfingenie.com:
github.com/DrGenie/DrGenie.github.io/upload/main

Unzip, then drag the folder's contents onto that page and commit. Nothing to
delete.

## Adding a paper

Edit assets/publications.json on GitHub (copy an existing entry, change the
fields, commit). The papers page rebuilds itself on the next deploy.

## Tools

eMANDEVAL Future and STEPS are served from this repository. Dementia Support
Choices, LonelyLess (/LonelyLessDCE/) and the SOIL CRC tool
(/farming-bca-tool-v19/) are served from their own repositories, so updating
those repositories updates the tools. When you release a new BCA version,
change v19 in tools/index.qmd and index.qmd.
