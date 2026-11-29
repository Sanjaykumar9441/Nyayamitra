# NyayaMitra AI

Read `SPEC.md` completely before doing anything. Start with **Part 0** (operating guide) and follow **Part C** (build phases).

Key rules:
- Safety, privacy and "no invented law" rules (SPEC Part 0 §0.5) override everything else.
- Build the MVP first; stretch and deferred items wait until the acceptance criteria pass.
- External services sit behind adapters. Runtime authentication always requires Supabase; test-only identities are injected into tests and are not exposed as application routes.
- Keep `PROGRESS.md` updated at the end of each phase.
