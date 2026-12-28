# Chapter manifest

Supply an ordered JSON array. Each object contains:

- `start` and `end`: seconds on the **final edited** video, starting at zero and ending at its actual duration. Parts are contiguous and non-overlapping. Fractional seconds are accepted.
- `short`: a concise label visible in the all-Parts header.
- `title`: a more descriptive title for the currently active Part.
- Optional `part`: sequential one-based index (the helper derives it regardless).

Illustrative example for a 15-second recording, not a required template:

```json
[
  {"start": 0, "end": 4.2, "short": "新建项目", "title": "创建独立演示项目"},
  {"start": 4.2, "end": 9.6, "short": "上传资料", "title": "上传两份演示文档"},
  {"start": 9.6, "end": 15, "short": "查看结果", "title": "查看上传确认与结果"}
]
```

Ensure the durations correspond to actual source content. If editing trims or speeds, map raw event times to the final video, then review frame evidence at each boundary. A tiny short label may be needed if the film has many functional Parts. All Parts remain visible; do not fake equal-duration segments in the metadata.

The default header uses equal-width visual segments to keep chapter names readable, with a time-proportional fill inside the active segment. Its progress is not a proportional-length global time ruler. It reserves a band of approximately 10% of video height and scales the UI within the remaining area without cropping. Navigation chapter timestamps are embedded separately in the MP4. The font is configurable; verify the chosen language glyphs.
