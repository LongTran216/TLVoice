# RC430 Resource Inventory
- Added read-only inventory of pip, uv, HF Xet, Torch, ModelScope, Ollama and LM Studio cache locations, including selected environment overrides.
- Counts logical bytes, deduplicates hard links within the additional inventory, skips overlapping roots and reparse points, bounds scans to 100000 entries per root, reports incomplete scans.
- Integrated into existing environment report; no deletion, no package changes, no new dependencies.
- 373 RC400+ tests passed; 3 new tests. No Windows GUI/NTFS, real models or media inference tested. Story logic unchanged; corpus benchmark not repeated.
- Content duplicates, external app dependencies, package removal, cache purge, comprehensive workflow optimization remain unresolved. Cache roots are heuristic; no full disk scan. Logical sizes are not reclaimable bytes. Separate HF Hub report may overlap custom roots.
