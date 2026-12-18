## What changed and why

Keep each pull request to one change. Unrelated fixes belong in their own pull requests, and small focused ones get reviewed faster. Larger changes start as an issue first.

**Linked issue:** #

Link the issue this change belongs to; if there is no issue, say so and why. Summarise the change and the reasoning, and quote the document and section it touches where that helps a reviewer land in the right place.

## Checks

Delete this section if the pull request does not touch `Man-Spec/`.

- [ ] Edit the YAML sources under `Man-Spec/examples/registry/` and the schemas under `Man-Spec/schema/`; never hand-edit `Man-Spec/examples/build/ogdp-registry.json`, which `build.py` regenerates.
- [ ] `python Man-Spec/tools/validate.py` passed (install the tools first with `pip install -r Man-Spec/tools/requirements.txt` if needed)
- [ ] `python Man-Spec/tools/build.py` passed

## Registry spec lists

A pull request is also how a manufacturer submits its spec list to the OGDP registry, once the registry is live. `Man-Spec/README.md` describes the files to write and the validation rules they follow.

## Every pull request

- Review and merge are not a specification change. Only a published revision is authoritative; see "How decisions and revisions are managed" in CONTRIBUTING.md.
- This repository is licensed CC BY 4.0. Only submit material you have the right to contribute under it.
- Full guidance for issues, proposals and pull requests: CONTRIBUTING.md.
