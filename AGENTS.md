# Engineering instructions

Read PROJECT_STATUS.md, NEXT_SESSION.md and the latest remote history before editing. Follow the roadmap in dependency order. Aim for six to seven reviewed atomic commits per scheduled session. Test every change, use a fast-forward-only publication, and stop to reconcile if the upstream moves. At the 12 December 4:30 PM IST slot, check the foundation milestone. If it is complete, start the outstanding Bronze work in NEXT_SESSION.md. If another session is still publishing, coordinate before writing.

Use deterministic synthetic data and offline validation. Do not provision or run Fabric, Azure, any other cloud service, or paid compute. Keep generated data, secrets and environments out of Git. Label deployment designs separately from locally validated behavior. Update status, roadmap, next-session notes and the development log every run. Report actual tests, commit SHAs, unresolved issues and next steps.
