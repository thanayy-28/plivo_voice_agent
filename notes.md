Read up about the barge-in mechanism but found that pipecat's plivo example already handles barge-ins appropriately.
Tested it on 21/12/26 at 18:05pm and it worked successfully.
Call UUID: d8dc8ef4-6834-42e5-920d-22f81898b800


Call handoff by Dial:
Test call:

| | A-leg (caller-me) | B-leg (human) |
|---|---|---|
| Call UUID | d443f6bf-c83a-4bb9-a277-e9936a6fda69 | 7c929cb9-adf9-4153-90ca-5a4de56964a6 |
| Duration | 1m 24s | 1m 1s |
| Hangup cause | End Of XML Instructions | Normal Hangup |
| Hangup source | Plivo | Callee |

No. of legs: 2
Entities on the line: Caller and Human (since the bot leaves when stream ends)
Caller wait time: 4 s



Call handoff by Transfer API:
Test call:

| | A-leg (caller-me) | B-leg (human) |
|---|---|---|
| Call UUID | 5a794ed0-5a54-4ddd-99f3-4e7678578b1f | 5127cde3-860c-4c6a-a0f6-04e6172bc09d |
| Duration | 58s | 30s |
| Hangup cause | Normal Hangup | Normal Hangup |
| Hangup source | Callee | Caller |

- Number of legs: 2
- Entities on the line: Caller and Human (since the bot leaves when stream ends)(same as Dial method)
- Caller wait time: 1 s



Call handoff by MPC:
Test call:

| | A-leg (caller-me) | Human agent leg | Other records(possible through mpc) |
|---|---|---|---|
| Call UUID | 8e4b0231-28e7-4bcb-ac3c-65f3b5a7671a | 35f04b8f-7d88-4913-9dc4-7434b4bef623 | ... |
| Duration | 2m 42s | 2m 9s | ... |
| Hangup cause | Normal Hangup | Multi Party Call Ended | ... |
| Hangup source | Callee | API Request | ... |

- Number of legs: 2 (could be more with MPC)
- Entities on the line: Caller and Human (since the bot leaves, but bot can be programmed to stay in MPC method)
- Caller wait time: 5 s





TTFB readings:
1) 2026-12-22 14:44:18.139 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.056s
2) 2026-12-22 14:34:06.511 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.050s
3) 2026-12-22 00:57:05.738 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.066s
4) 2026-12-22 00:57:34.934 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.058s
5) 2026-12-22 00:57:21.325 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.059s
6) 2026-12-21 18:06:43.991 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.085s
7) 2026-12-21 18:06:38.260 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.087s
8) 2026-12-21 18:06:24.103 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.131s
9) 2026-12-21 18:06:14.564 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.094s
10) 2026-12-21 18:05:59.603 | DEBUG    | pipecat.processors.metrics.frame_processor_metrics:stop_ttfb_metrics:175 - PlivoTTSService#0 TTFB: 0.129s


Median= (0.066+0.085)/2= 0.0755 s = 75.5 ms
