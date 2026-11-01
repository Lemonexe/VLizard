## Release

### PR template

Release checklist:
- [ ] Create release branch, open a new PR with this `.md` content as template
- [ ] At this branch:
  - [ ] Bump version in `package.json`
  - [ ] Run `npm i` to have `package.lock` updated
  - [ ] Commit `Bump version yyyy.minor.patch`
- [ ] At this branch, build locally & QA:
  - [ ] Windows .exe build
  - [ ] Linux flatpak build
  - [ ] macOS dmg build
- [ ] Prepare release notes
- [ ] Merge this PR, and do the following in quick succession:
  - _Because when it's in `master`, all VLizard copies will advertise an app update, but it's not available until you finish the next steps. It's not ideal, but whatever, VLizard has very few users._
- [ ] Tag `master HEAD` as `yyyy.minor`
- [ ] Create [a github release](https://github.com/Lemonexe/VLizard/releases) `yyyy.minor`
- [ ] Update [zenodo](https://doi.org/10.5281/zenodo.13357210)
