# Optional shot information-beat preflight
Small original standard-library metadata advisory before expensive rendering. Unlike structural scene/storyboard contracts or decoded visual pulse gates, it checks the declared **time until distinct visible information**, not merely shot count or shot duration. It does not replace structural validation, actual decoded motion/pulse checks, fact checking, creative direction, semantic review or approval. No external execution, files, network, LLM, APIs or renderer.

## Contract
A plan has fps (exact integer 30 only), total_frames (1–18000), and a list of 1–180 shots. Each shot has id, start_frame, end_frame_exclusive, and optional source_id, view_kind and events (0–16). The shot ranges are absolute half-open integer intervals; they must cover the timeline exactly without overlaps, gaps, duplicate IDs or empty shots. Fractional fps or frames, booleans, fields outside the schema and invalid ID syntax raise TimelineError. A malformed timeline is not a guess about content.

Each event's required frame is the planned first moment of visible evidence, in its shot range, with strictly increasing clocks. Optional kind, subject_id, action_id, visible_payoff_id, before_token and after_token are opaque bounded labels, case-insensitive. Missing/None/placeholder values and unknown kinds/views are metadata UNKNOWN, not a valid new information event. Kinds state_change, comparison_reveal, new_detail_reveal can support a **declared** beat only when all meaningful labels are present and the before/after states differ. Camera_only/crop_only/zoom_only/lighting_only/transition_only/repeated_view never qualify, despite alternative labels. A cropped or zoomed view can qualify only with a separate explicit new-detail or state/comparison declaration, not by changing the crop alone. The same subject+payoff or subject+before/after pair cannot restart the clock merely by renaming the action/source/shot. A real new visible idea still needs independent verification; invented distinct labels can fool metadata and this tool does not detect dishonesty.

The first frame anchors the initial interval; only supported declarations restart the clock. A final interval ends at total_frames. Intervals longer than max_gap_frames (default 120, configurable integer 1–120 only) are flagged. Exactly 120 frames equals 4 seconds and is not a long-interval warning. Unknown metadata within a long interval is flagged separately; an unknown event remains unresolved until the next event in the shot or its end. Even short intervals may have UNKNOWN metadata. A valid declaration does not mean an actual rendered event exists.

## Synthetic example

    from shot_beat import inspect
    from test_shot_beat import plan, shot, ev
    report = inspect(plan([shot('A', 0, 230, [
        ev(0), ev(115, 'opened', 'latched', 'latch_visible', action='latch')
    ])]))

The synthetic fixture has two declared information events in one long shot, so both planned intervals are within 120 frames. It has no measured visual content and is not a production pass. All return values keep render_authorized, production_ready, semantic_approval and overrides_actual_gate false.

Run python -B -m unittest -v test_shot_beat.py for fully synthetic exact boundaries, long intervals, valid declared change, repeated semantic states with different source/crop, false zoom label, unknown metadata, no shots/gap/overlap/duplicate, malformed clocks and unsupported entries. No private footage, topics, timing evidence, paths, source fingerprints, runtime measurements or previous audit data are distributed.
