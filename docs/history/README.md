# History

These files are historical. Read them only when a task needs an earlier
decision, receipt, or procedure. Current facts are in the root
[CONTEXT.md](../../CONTEXT.md), [TODO.md](../../TODO.md), and
[HANDOFF.md](../../HANDOFF.md).

## Working-document snapshots — December 6, 2026

Exact bytes of the root records before the repository cleanup, from source
commit `349ee520df54dc91480abb298dd6a9b118ad45cf`.

| File | SHA256 |
|---|---|
| [2026-12-06-HANDOFF.md](2026-12-06-HANDOFF.md) | `d30d202dc03a2f5bc25945879cb09544233d7fa62ffaf4979cdf07f7c73c44e7` |
| [2026-12-06-CONTEXT.md](2026-12-06-CONTEXT.md) | `b90e751b89ae657df2efcba3391d3f4b1b0bb47682fc9976b7b9428df3892d02` |
| [2026-12-06-TODO.md](2026-12-06-TODO.md) | `eba7062d037ebc507354c94c082feea83a5a91f307d53235a5589ac55828276a` |

Links inside the snapshots can point to removed files. Read those files at
the archive tag below.

## Removed history files

The cleanup removed old plans, specs, agent session reports, dated evidence,
research notes, roadmaps, and the retired Mac launchd files. The tag
[`archive/2026-12-06-before-cleanup`](https://github.com/Khamel83/argus/tree/archive/2026-12-06-before-cleanup)
keeps all of them. To restore one file:

```sh
git fetch origin tag archive/2026-12-06-before-cleanup
git checkout archive/2026-12-06-before-cleanup -- <path>
```
