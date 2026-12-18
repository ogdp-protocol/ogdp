# Contributing to OGDP

OGDP, the Open General Device Protocol, is an open protocol specification for exchanging device data between devices and the applications that control them. This repository holds the specification, its human README, and the manufacturer-facing documentation package under `Man-Spec/`.

Feedback, implementation reports, proposals and documentation fixes are all welcome. The current published specification is `draft-ogdp-protocol-0.1.md`; the friendly overview is `README.md`, and the guide for writing registry spec lists is `Man-Spec/README.md`.

## The published specification is authoritative

> **A discussion or a merged pull request is not an accepted change to the OGDP specification. Only an explicitly published specification revision is authoritative.**

Keep this in mind whatever you are reading or writing here:

- An issue, a comment or an open pull request does not amend the specification. It records a proposal.
- Documentation, guides, schemas, examples and even merged changes to them are working material. They support the specification; they do not extend or override it.
- An experimental extension is not a specification change. It is a manufacturer working in the space the specification leaves open.
- The text of `draft-ogdp-protocol-0.1.md` is what implementations are built to today. If a guide, a schema, an example, a comment or an issue appears to conflict with it, the published specification wins, and the discrepancy should be reported so the working material can be corrected.

Changes to the specification itself take effect only when the maintainers publish a new revision (see the last section of this document).

## Before you open an issue

The public tracker is GitHub Issues at https://github.com/ogdp-protocol/ogdp/issues.

- Search the existing issues, pull requests and (if the repository enables them) discussions first. Your point may already be made, and a comment on the existing thread is more useful than a duplicate.
- Know which document you are reading. Feedback about the protocol itself belongs against `draft-ogdp-protocol-0.1.md`; feedback about the manufacturer guide, the schemas or the examples belongs against the files in `Man-Spec/`. Saying which file and section you mean saves a round of questions.
- Open one issue per topic. Three small issues are easier to act on than one sprawling one.
- Be concise, specific and technical. Quote the passage, state what you expected and what the text says, and give the use case if the matter is one of design rather than wording.
- Be constructive. Pointing at a problem is welcome; suggesting how to fix it is more welcome still. So is evidence: implementations, traces and test results carry more weight than preferences.

## Specification feedback

Open an issue. Include:

- The document and section, or a short quote, so readers land in the same place you did.
- What is unclear, wrong or missing, stated plainly.
- Why it matters: the use case or implementation experience behind it.
- Suggested wording if you have one. If you do not, that is fine too; a clear problem statement is enough.

Specification feedback is welcome on any part of the published document, and also on the README and the `Man-Spec/` package where they explain it. Filing feedback does not change the specification: it starts a discussion that the maintainers may later fold into a published revision.

## Reporting implementation problems

Use the same issue tracker. Include:

- The implementation's name and version.
- Which specification revision you implemented against (currently `draft-ogdp-protocol-0.1.md`).
- The transport binding in use (WebSocket, TCP, UDP, BLE GATT or other), since several behaviours depend on it.
- What happened and what you expected.
- A minimal reproduction, and where it helps a frame trace or log excerpt. Redact secrets, private keys, credentials, tokens and personal data before posting anything; a public issue is not a place for material a device or deployment should not disclose.

Please also say whether you believe your implementation follows the published specification or not. That single sentence decides where the work goes: a bug in an implementation is usually fixed in the implementation, while behaviour the specification permits but makes awkward becomes a specification feedback item. If you are not sure which it is, describe what you observed and let the discussion sort it out.

If the problem includes a genuine security vulnerability, do not open a public issue. Contact the maintainers privately first (for example through their GitHub profiles), agree on handling, and publish only what has been agreed.

## Proposing changes to the protocol

Open an issue first. A large pull request that arrives without a prior discussion is hard to review and rarely lands, so let the issue carry the case:

- The problem or use case, and the constraints that shape it (constrained devices, lossy or reordered links, no central server, no runtime registry access).
- The proposed change, stated concretely: which sections, message types, capability identifiers or registry rules it touches.
- The compatibility impact. Does it break existing devices, controllers, saved rules or logs? The specification keeps allocation permanent: registry types are marked `deprecated` rather than reallocated, and compatible additions such as a new capability never change the protocol version field. An incompatible change would take a new protocol name on the bindings rather than a higher version number, so proposals should say which kind they are.
- Alternatives you considered and why they fall short.

A few boundaries are fixed by the specification itself and worth knowing before you propose: message types `0x1` to `0xD` are defined in Section 5, `0xE` is reserved, and extended types under `0xF` are allocated by the specification alone; capability identifiers `0x0000` to `0x000F` are reserved for the protocol (with `0x0000` to `0x0002` implicit on every device). Manufacturers allocate their own capability identifiers from `0x0010` to `0xFFFF` without approval from anyone, so a proposal is only needed when something must change in the specification text itself.

Ground proposals in the protocol's design principles: semantics live outside the protocol in the spec list, the header is fixed and the types are simple, the protocol is transport-independent, and no device depends on a registry at runtime. A proposal that fights these principles needs to explain why the principle should yield.

The maintainers decide whether a proposal is taken forward. An accepted idea still becomes authoritative only when a published revision carries it.

## Submitting pull requests

- Fork the repository and work on a branch.
- Keep each pull request scoped to one change. Do not mix an unrelated typo fix into a schema change or vice versa; small focused requests get reviewed faster.
- Describe what changed and why, and link the issue it belongs to. Documentation fixes, clarifications, examples, schema improvements and tooling changes are all welcome on their own merits.
- If the pull request touches `Man-Spec/`, keep the package consistent and run its tools before submitting:

  ```
  pip install -r Man-Spec/tools/requirements.txt
  python Man-Spec/tools/validate.py
  python Man-Spec/tools/build.py
  ```

  Edit the YAML sources under `Man-Spec/examples/registry/` and `Man-Spec/schema/`; never hand-edit the generated `Man-Spec/examples/build/ogdp-registry.json`, which `build.py` regenerates and which must stay byte-identical for identical YAML. `validate.py` checks single files and directories; `build.py` validates the whole registry tree and the cross-file references, and refuses to write anything if a check fails.
- Keep the repository's licence in mind (see `LICENSE`, Creative Commons Attribution 4.0). Only submit material you have the right to contribute under it.
- Review and merge are not specification changes. Merging a pull request makes the repository better; the maintainers carry accepted material into a new published revision when one is issued.
- Keep discussion civil and evidence-based. Review comments are about the change, and strong disagreement with evidence is more useful than polite vagueness.

## Experimental extensions

OGDP is designed so that manufacturers can extend their devices without changing the protocol. If you are building something the specification does not define yet, there is room for it, and none of the following requires permission from the project:

- **Product-specific capabilities.** Allocate capability identifiers from your own block, `0x0010` to `0xFFFF`, document them in your product's spec list, and ship. No protocol approval is needed; the protocol never inspects a payload, and an undocumented payload is still valid and carried as opaque bytes.
- **Unregistered devices.** Manufacturer identifiers `0xFF00` to `0xFFFE` are the unregistered range, intended for prototypes, short runs and enthusiast builds. A device there announces, is addressed and interoperates like any other; it can never claim **OGDP Compliant**, because that claim belongs only to products whose (M-ID, T-ID) pair is entered in the OGDP registry.

Whatever is experimental should be identified as such:

- Put the word "Experimental" in the capability's name and description in its spec list, and explain it in the product documentation your entry links to. Consumers then know what they are decoding.
- Do not use identifiers the specification reserves. Message types `0x1` to `0xD`, the reserved `0xE`, extended types under `0xF`, and capability identifiers `0x0000` to `0x000F` belong to the specification alone. An experiment stays inside the manufacturer's own capability block.
- Do not present an experimental extension as an OGDP standard, and do not use the term OGDP Compliant for a product without a registry entry, whatever its conformance.
- Do not change a binding's protocol name or claim conformance for wire behaviour you have altered. The binding rules in Section 11 are part of conformance; if your experiment needs different framing, say what you are doing rather than calling it OGDP.

If an experiment proves itself, bring it back through the normal process: an issue describing what you built, what worked and what did not, then a pull request if the maintainers want it considered for the specification. Promotion into the specification happens only through a published revision.

## How decisions and revisions are managed

The OGDP project's maintainers steward this repository and publish the specification's revisions. The working arrangement is deliberately light:

- Decisions are made in public. Issues and pull requests carry the discussion, the alternatives considered and the reasoning, so the record survives the decision.
- There is no voting requirement. Anyone can make a case, and anyone with evidence - implementations, traces, deployment experience - strengthens it. The maintainers weigh technical merit, interoperability, the protocol's design principles, compatibility with what already exists, and implementation experience, then decide what to take forward.
- The specification advances by publication. A revision is a new published document with its revision identifier and date, assigned and recorded by the maintainers; the current one is `draft-ogdp-protocol-0.1.md`. Until a revision is published, the previous published text remains authoritative, however lively the discussion.
- Working material - the README, the `Man-Spec/` guides, the schemas, the examples and the generated registry JSON - is maintained to agree with the published text, and corrected when it drifts. It never overrides the specification.
- Allocation stays permanent. A registry type that is withdrawn is marked `deprecated` and remains addressable forever; identifier blocks that have been published are not silently repurposed. Changes respect that history, which is why proposals are asked to state their compatibility impact up front.

If something in this document is unclear or wrong, that is a contributing improvement like any other: open an issue.
