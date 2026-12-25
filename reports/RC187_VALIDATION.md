# RC187 validation
- Base: RC186 source ZIP.
- Initial group: 37 passed (5.74s); final targeted group: 58 passed (10.82s); expanded regression: 135 passed (17.97s), no failures/skips. Groups overlap; not additive. Logs in reports/rc187.
- 6 additional test functions: 5 in test_rc187_proxy_timing.py and one in test_preview_session_reliability.py. Real FFmpeg CFR proxy generation; actual media with shifted packet timestamps rejected by packet gate. Other tests cover cancellation, invalid timestamp data, partial persistent thumbnail cache and preserving pending seek when active proxy changes. Preview controller tests use fake Qt interfaces.
- Full suite not run; Windows GUI, native model inference and portable build not run. No claim of speedup or full VFR support. Packet gate adds bounded demux I/O on proxy generation only.
