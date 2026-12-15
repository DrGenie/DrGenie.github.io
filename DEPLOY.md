# Updating mesfingenie.com

1. Unzip `mesfingenie-site.zip`.
2. In github.com/DrGenie/DrGenie.github.io choose Add file, then Upload files.
3. Drag in everything from the unzipped folder and commit.

GitHub builds and publishes the site in a few minutes (Actions tab).

The site now has three sections: Profile (/), Research (/research/) and
Teaching (/teaching/). Old folders still in the repository (about, publications,
tools/index.qmd, grants, conferences, supervision, writing, cv/index.qmd) are
ignored by the build and can stay. Their old addresses forward to the new pages.

To add a paper, add an entry to `assets/publications.json`. The papers list,
the paper count and the three newest papers on the Profile page update from it.
