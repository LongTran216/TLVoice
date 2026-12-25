# RC412 – Dynamic Relationship Graph
Base: actual RC411 ZIP. No new dependencies or models. GUI/media unchanged.

Opt-in `parse_story(..., relationship_observer=callback, relationship_experiment=False)` produces immutable snapshots with directed relation edges, coarse source-segment offsets, scene and turn indices, local departure hints and candidate reasons. Experimental proposal only for adjacent anchored direct question and reply marker; no recursive inference, no overwrite of existing assignments. Exact relation declarations, exact departure/return predicates, event observation/recall edges and explicit speech recipient. Eight-turn edge lifetime is an uncalibrated design choice; departures persist until return, direct speech or detected scene reset. Edges are evidence, not verified facts or proof of physical presence. Scene detection is heuristic. No automatic merging of anonymous identities. Observer row indices refer to pre-expansion segments; offsets refer to original source. No UI toggle. No full scene solver or learned relation extractor.

Measured default versus RC411 saved baseline: every segment start/end/speaker/method identical. Experimental mode also made zero changes.

| Corpus | Characters | Segments | Snapshots | Distinct directed evidence edges | Departure snapshots | New candidates |
|---|---:|---:|---:|---:|---:|---:|
| Chí Cao Chúa Tể | 231991 | 1081 | 540 | 4 | 0 | 0 |
| Đô Thị Vạn Giới Chí Tôn | 526205 | 3429 | 1673 | 10 | 0 | 0 |
| Biến Thân Tề Thiên Đại Thánh | 784308 | 7147 | 3546 | 22 | 0 | 0 |

All original text and spans preserved in both modes. These are development corpus measurements, not precision/recall. No manually labeled independent gold corpus. No real corpus departure recognized. No coverage improvement; leave experiment off. Need broader independently validated extraction and scene segmentation rather than lowering thresholds. 364 selected tests passed, including 13 RC412 cases. No Windows/DPI, model inference, full-suite or target CPU/RAM acceptance performed.
