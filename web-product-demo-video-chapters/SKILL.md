---
name: web-product-demo-video-chapters
description: Add a chapter-aware progress header to real product walkthrough videos, including web-app screen recordings and existing demo MP4s. Derive functional Parts from verified operations, keep UI unobscured, highlight the current Part, animate progress, and preserve a reproducible chapter timeline.
---

# Functional chapter progress for product demos

Use this companion after recording or assembling a real product demo. It can also be used with the separately installed upstream [web-product-demo-video](https://github.com/jh941213/web-demo-skills); this extension contains only original chapter-related instructions and scripts. It does not install or redistribute the upstream skill.

## Default editorial standard

1. Divide multi-function walkthroughs into meaningful **Parts** based on complete user actions and their visible results: e.g. create a project, upload documents, import a question bank, configure a connector, execute a task, inspect results, review and export. Do not divide by equal time, isolated clicks, or an arbitrary fixed count. Keep setup, execution and result in the same Part when they form one outcome; split distinct uploads or configurations when they are independently useful.
2. Derive boundaries from real action logs, recording markers, the final edited storyboard (including trim offsets), and visual checks. Use output-timeline seconds, not the untrimmed source timestamps. For existing video, inspect the actual frames before mapping Parts. Never imply a task was executed if only its configuration was shown: label it as preview.
3. Put a compact persistent chapter header across the top. Show all Part labels, an explicit `PART NN / TOTAL` and the current action/result title. Completed segments are colored, the active segment is more vivid and fills from left to right during its actual time, and future segments remain muted. Keep typography legible and use concise functional labels. Default to a dark header with restrained accent colors; adapt to the application.
4. Reserve header space outside the footage; scale the original UI proportionally rather than covering controls, cropping, or distorting the original aspect ratio. Preserve existing captions and private-data masks. For a short single-feature clip the chapter treatment is optional; do not clutter it. For unusually narrow footage or too many labels, use a custom compact layout or group only genuinely related actions instead of shrinking text unreadably.
5. Keep the original video, the chapter manifest, the generated overlay and render script. Include navigable MP4 chapter metadata when supported. Verify dimensions, frame rate, duration, full decode, each chapter boundary and the readability of screenshots near the middle of every Part. Preserve existing audio if the source has it; never add audio by default.

## Render

Create a JSON manifest using [references/chapter-manifest.md](references/chapter-manifest.md), based on verified output timestamps. Use the bundled helper for landscape MP4s (requires Python, FFprobe, FFmpeg with libass and libx264):

```sh
python3 scripts/add_chapters.py --input demo.mp4 --chapters chapters.json --output demo-chapters.mp4
```

Use `--ffmpeg` to select an installed compatible build and `--font` for a locally available font supporting the title language. The helper writes original-derived media beside the specified output, refuses overwrites, and fully decodes the result. Review its generated chapter header, validation metadata and frames from each Part before delivery. If the helper rejects a layout, shorten the labels or use a deliberate custom layout, not tiny type.

When operating a live site, retain the existing recording skill's authorization and isolation rules. The chapter extension only edits media and does not interact with the site or introduce new model calls.
