## Summary

- [ ] If source data changed, verify generated includes, assistant model, playground archive and independence reports from a clean checkout.

<!-- What does this PR change, and why? -->

## Evidence (required — see CONTRIBUTING.md)

- [ ] Tests added/updated, and `./bin/peacock test` passes locally
- [ ] Native changes verified with cc or PEACOCK_ZIG, including seed reproduction where applicable
- [ ] `./bin/peacock check examples/*.सूत्र` still passes
- [ ] Docs updated (`docs/`, `SPECIFICATION.md`, `STATUS.md` as applicable)
- [ ] Language change? Design issue linked, grammar delta and diagnostics documented
- [ ] Benchmarks re-run if performance-sensitive

## Test plan

<!-- Commands reviewers can re-run -->

```
./bin/peacock test
```

## Related issues

<!-- Fixes #NNN -->
