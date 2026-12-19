---
name: camera-move-smoothing
description: Trim and retime camera moves in existing local footage with Camera Smoother. Use when choosing clean edit points, slowing or evening out a pan or other move, or comparing captured-frame and interpolated drafts.
---

# Camera move smoothing

Keep the original clips read-only. Use a separate local workspace outside the installation, preserve existing files and never upload footage. Exports are **silent**. Explain this before processing and clarify any audio-sync or delivery requirements that affect the edit.

## Locate the CLI

Set `SKILL_DIR` to the absolute directory containing this loaded `SKILL.md`. Prefer the managed install, then the configured checkout containing this skill. Run the following in the shell you will use for the job.

```sh
resolve_camera_smoother() {
  home=${CAMERA_SMOOTHER_INSTALL_HOME:-$HOME}
  root=$(CDPATH= cd -P "$SKILL_DIR" && pwd -P) || return 1
  set -- "$home/.local/share/camera-smoother/camera-smoother"
  checkout=${root%/skills/camera-move-smoothing}
  if [ "$checkout" != "$root" ] && [ -f "$checkout/smoother/__main__.py" ]; then
    set -- "$@" "$checkout/camera-smoother"
  fi
  for cli do
    case "$cli" in /*) ;; *) continue ;; esac
    [ -x "$cli" ] || continue
    version=$("$cli" --version 2>/dev/null) || continue
    case "$version" in "camera-smoother "*) ;; *) continue ;; esac
    "$cli" analyze --help >/dev/null 2>&1 || continue
    help=$("$cli" render --help 2>/dev/null) || continue
    case "$help" in *--plan*) ;; *) continue ;; esac
    case "$help" in *--preset*) ;; *) continue ;; esac
    case "$help" in *--interpolate*) printf '%s\n' "$cli" && return 0 ;; esac
  done
  return 1
}
CS=$(resolve_camera_smoother)
```

If resolution fails, stop and refer to the [install guide](https://smooth.jenny.media/). Check `ffmpeg` and `ffprobe` on PATH. Confirm the requested mode and preset in `"$CS" render --help` before use. Report an unsupported choice instead of silently changing it. Only check for updates on request with `"$CS" check-update`. Report `update_available` and both versions. Use the [installer](https://smooth.jenny.media/agent.md) only for a requested update.

## Analyze and plan

1. Sample the source around the intended move when cut points or pacing are uncertain. Look for setup, resets, holds and reversals. Use source seconds for trims (exclusive end) and output times for previews. Omit unneeded trim and duration flags. Keep source FPS by default. Use a motion hint only for a known move or to correct the estimated classification.

```sh
"$CS" --workspace "$WORK" analyze "$SOURCE" --start "$IN" --end "$OUT" --duration "$LENGTH"
```

2. Set `JOB` to the returned `job` ID. Check `recommendation`, resolved bounds, reliable movement, warnings and the time map in the report. Never bypass export blocks for HDR, Log or unclassified high-bit-depth footage.
3. Use `none` for captured frames by default. Preview `auto` for high-confidence in-between frames. For manual comparisons use `camera` for coherent motion or `flow` for dense optical flow. Keep captured-frame fallback enabled. Watch for parallax, moving subjects and soft detail.
4. Choose `playback` for H.264 MP4, `apple-playback` for HEVC MP4, `editing` for ProRes 422 MOV or `share` for a smaller H.264 MP4. Use a fresh job for each render. Set `NAME` to an unused filename with the matching extension inside the managed exports directory.

```sh
"$CS" --workspace "$WORK" render --job "$JOB" --interpolate "$MODE" --preset "$PRESET" --output "$NAME" --plan
```

## Render and verify

Check `render_settings` for the destination, codec, dimensions, interpolation, FPS and duration. Only after the plan matches the request, repeat the command without `--plan`. Check the render report for export validation, generated frames, `interpolation_fallback_frames` and warnings. Confirm the exported file plays.

Use `"$CS" --workspace "$WORK" serve --job "$JOB"` for comparison. Keep previews on loopback unless the user approves wider access. When duration changes, compare to the constant-speed reference. Inspect cuts, horizons, railings, surf and foreground reveals at playback speed. Report the effective source range, output duration, FPS, the absence of audio and any limitations. Link the export and any running preview. Recommend an edit when asked.
