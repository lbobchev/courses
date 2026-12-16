---
name: release-notes
description: Write release notes from the git log since the last tag. Use when the user asks for release notes or a changelog entry.
disable-model-invocation: true
allowed-tools: Bash(git describe *) Bash(git log *) Read
argument-hint: "[version]"
arguments: [version]
---

Write release notes for version $version.

1. Run `git describe --tags --abbrev=0` to find the last tag.
2. Run `git log <tag>..HEAD --oneline` to list the commits since that tag.
3. Group the commits under the headings Added, Changed, and Fixed.
4. Write one short sentence for each commit. Use plain words.
5. Print the notes as Markdown. Do not write a file.

If there is no tag, say so and stop.
