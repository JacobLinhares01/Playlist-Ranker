"""
Playlist Ranker
Jacob Linhares
08/12/2026

Problem  : rank songs by a "vibe score" computed from energy, intensity
           and mood (all rated 0-10 by the user).
Algorithm: Merge Sort (written by hand - no sorted()/list.sort()).
UI       : Gradio. Step through (or auto-play) every split and merge.
"""
import html
import random

MAX_SONGS = 50  # keeps the animation readable

# Presets: (energy, intensity, mood) weights
# energy    (1 = boring;  10 = energetic)
# intensity (1 = calm;    10 = intense)
# mood      (1 = emotional/sad; 10 = joyful/happy)
PRESETS = {
    "Party 🎉": (8, 10, 10),
    "Chill 🌙": (2, 4, 7),
    "Workout 💪": (10, 6, 5),
    "Focus 🎧": (3, 2, 5),
    "Custom": None,
}

Example = """Blinding Lights, 8, 7, 6
Weightless, 1, 2, 5
Levitating, 7, 9, 8
Mr. Brightside, 9, 6, 5
Sunflower, 5, 7, 9
Clair de Lune, 1, 1, 6
Uptown Funk, 9, 10, 10
Midnight City, 7, 6, 4"""

# Colours for each role a row can have in a frame
ROLE_COLOURS = {
    "idle": "#9ca3af",    # not involved right now
    "left": "#3b82f6",    # waiting in the left half
    "right": "#f97316",   # waiting in the right half
    "cmpL": "#1d4ed8",    # left item being compared
    "cmpR": "#c2410c",    # right item being compared
    "merged": "#22c55e",  # already placed in this merge
    "done": "#8b5cf6",    # final sorted position
}


# ----------------------------------------------------------------------
# Input handling
# ----------------------------------------------------------------------
def parse_songs(text):
    """Turn 'title, energy, intensity, mood' lines into dicts.
    Returns (songs, error_message). error_message is '' when input is valid."""
    songs, errors = [], []
    for n, line in enumerate((text or "").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4:
            errors.append(f"Line {n}: expected 4 comma-separated values "
                          f"(title, energy, intensity, mood).")
            continue
        title = parts[0]
        if not title:
            errors.append(f"Line {n}: the song title is empty.")
            continue
        try:
            e, i, m = (float(p) for p in parts[1:])
        except ValueError:
            if n == 1:  # allow an optional header row
                continue
            errors.append(f"Line {n}: energy, intensity and mood must be numbers.")
            continue
        if not all(0 <= v <= 10 for v in (e, i, m)):
            errors.append(f"Line {n}: ratings must be between 0 and 10.")
            continue
        songs.append({"title": title, "energy": e, "intensity": i, "mood": m})
    if not errors and not songs:
        errors.append("Please enter at least one song.")
    if not errors and len(songs) > MAX_SONGS:
        errors.append(f"Too many songs ({len(songs)}). The limit is {MAX_SONGS}.")
    return songs, "\n".join(errors[:5])


def vibe_score(song, weights):
    """Weighted average of the three ratings, scaled to 0-100."""
    we, wi, wm = weights
    total = we + wi + wm
    raw = we * song["energy"] + wi * song["intensity"] + wm * song["mood"]
    return round(100 * raw / (10 * total), 1)


# ----------------------------------------------------------------------
# Merge Sort (descending by score, stable) that records every step
# ----------------------------------------------------------------------
def merge_sort_steps(items):
    """Sort dicts with a 'score' key from highest to lowest.
    Returns (sorted_list, frames, comparison_count).
    Each frame = {"rows": [(title, score, role), ...], "msg": str}."""
    a = list(items)
    n = len(a)
    frames = []
    comparisons = 0

    def snap(arr, roles, msg):
        frames.append({"rows": [(s["title"], s["score"], r) for s, r in zip(arr, roles)],
                       "msg": msg})

    def merge(lo, mid, hi):
        nonlocal comparisons
        left, right = a[lo:mid], a[mid:hi]
        merged = []
        i = j = 0
        # Compare the front of each half; take the larger score.
        while i < len(left) and j < len(right):
            comparisons += 1
            take_left = left[i]["score"] >= right[j]["score"]  # >= keeps ties stable
            # Show a permutation of the data: merged so far + waiting halves
            arr = a[:lo] + merged + left[i:] + right[j:] + a[hi:]
            roles = (["idle"] * lo + ["merged"] * len(merged)
                     + ["left"] * (len(left) - i) + ["right"] * (len(right) - j)
                     + ["idle"] * (n - hi))
            roles[lo + len(merged)] = "cmpL"
            roles[lo + len(merged) + len(left) - i] = "cmpR"
            l, r = left[i], right[j]
            msg = (f"Compare \"{l['title']}\" ({l['score']}) with \"{r['title']}\" ({r['score']}): "
                   f"{'left' if take_left else 'right'} is "
                   f"{'higher or tied' if take_left else 'higher'}, so it goes next.")
            snap(arr, roles, msg)
            if take_left:
                merged.append(left[i]); i += 1
            else:
                merged.append(right[j]); j += 1
        # One half is empty: the rest of the other half is already in order.
        merged += left[i:] + right[j:]
        a[lo:hi] = merged
        roles = ["idle"] * lo + ["merged"] * (hi - lo) + ["idle"] * (n - hi)
        snap(a, roles, f"Merged positions {lo + 1}-{hi} into one ordered group.")

    def sort(lo, hi):
        if hi - lo <= 1:  # 0 or 1 item is already sorted (base case)
            return
        mid = (lo + hi) // 2
        roles = ["idle"] * lo + ["left"] * (mid - lo) + ["right"] * (hi - mid) + ["idle"] * (n - hi)
        snap(a, roles, f"Split positions {lo + 1}-{hi} into a left half (blue) and right half (orange).")
        sort(lo, mid)
        sort(mid, hi)
        merge(lo, mid, hi)

    sort(0, n)
    snap(a, ["done"] * n, "Done! The playlist is ranked from highest to lowest vibe.")
    return a, frames, comparisons


# ----------------------------------------------------------------------
# Rendering
# ----------------------------------------------------------------------
LEGEND = ("<div style='font-size:13px;margin:6px 0'>"
          "<span style='color:#3b82f6'>■</span> left half &nbsp; "
          "<span style='color:#f97316'>■</span> right half &nbsp; "
          "<span style='color:#1d4ed8'>■</span>/<span style='color:#c2410c'>■</span> being compared &nbsp; "
          "<span style='color:#22c55e'>■</span> merged &nbsp; "
          "<span style='color:#8b5cf6'>■</span> final &nbsp; "
          "<span style='color:#9ca3af'>■</span> not involved</div>")


def render_frame(frame):
    rows = []
    for pos, (title, score, role) in enumerate(frame["rows"], start=1):
        colour = ROLE_COLOURS[role]
        border = "2px solid currentColor" if role.startswith("cmp") else "2px solid transparent"
        rows.append(
            f"<div style='display:flex;align-items:center;gap:8px;margin:3px 0'>"
            f"<span style='width:24px;text-align:right;opacity:.6'>{pos}</span>"
            f"<div style='width:{max(score, 8)}%;background:{colour};color:#fff;padding:3px 8px;"
            f"border-radius:6px;border:{border};white-space:nowrap;overflow:hidden;"
            f"text-overflow:ellipsis;box-sizing:border-box'>"
            f"{html.escape(title)} - {score}</div></div>")
    return (f"{LEGEND}<div style='margin:6px 0;font-weight:600'>{html.escape(frame['msg'])}</div>"
            + "".join(rows))


def random_playlist(count):
    words_a = ["Neon", "Golden", "Quiet", "Electric", "Velvet", "Summer", "Midnight", "Broken", "Wild", "Slow"]
    words_b = ["Dreams", "Highway", "Heart", "Rain", "Fire", "Waves", "Echo", "City", "Sky", "Dance"]
    names = [f"{x} {y}" for x in words_a for y in words_b]
    chosen = []
    for _ in range(int(count)):  # pick without repeats (simple shuffle-pick)
        chosen.append(names.pop(random.randrange(len(names))))
    return "\n".join(f"{t}, {random.randint(0, 10)}, {random.randint(0, 10)}, {random.randint(0, 10)}"
                     for t in chosen)


# ----------------------------------------------------------------------
# Gradio UI
# ----------------------------------------------------------------------
def build_ui():
    import gradio as gr

    def run(text, we, wi, wm, top_n):
        none_out = [[], "", "", gr.update(maximum=1, value=0, interactive=False), "", [], gr.update(active=False)]
        songs, err = parse_songs(text)
        if err:
            none_out[1] = f"⚠️ **Please fix your input:**\n\n{err}"
            return none_out
        weights = (we, wi, wm)
        if sum(weights) == 0:
            none_out[1] = "⚠️ At least one weight must be above 0."
            return none_out
        for s in songs:
            s["score"] = vibe_score(s, weights)
        ranked, frames, comps = merge_sort_steps(songs)
        top_n = min(int(top_n), len(ranked))
        status = (f"✅ Sorted **{len(ranked)}** songs with **{comps}** comparisons "
                  f"and **{len(frames)}** steps. Use the slider or ▶ Play to watch.\n\n"
                  f"*Vibe score = (energy×{we} + intensity×{wi} + mood×{wm}) "
                  f"÷ ({we}+{wi}+{wm}) scaled to 0-100.*")
        top_md = "### 🏆 Top " + str(top_n) + "\n" + "\n".join(
            f"{i}. **{s['title']}** - {s['score']}" for i, s in enumerate(ranked[:top_n], 1))
        table = [[i, s["title"], s["energy"], s["intensity"], s["mood"], s["score"]]
                 for i, s in enumerate(ranked, 1)]
        return [frames, status, render_frame(frames[0]),
                gr.update(minimum=0, maximum=max(1, len(frames) - 1), value=0, interactive=len(frames) > 1),
                top_md, table, gr.update(active=False)]

    def show(step, frames):
        return render_frame(frames[int(step)]) if frames else ""

    def apply_preset(name):
        w = PRESETS[name]
        return (gr.update(), gr.update(), gr.update()) if w is None else w

    def tick(step, frames):
        if not frames or step >= len(frames) - 1:
            return step, gr.update(active=False)
        return step + 1, gr.update()

    def play(step, frames):
        if not frames:
            return gr.update(active=False), 0
        return gr.update(active=True), (0 if step >= len(frames) - 1 else step)

    with gr.Blocks(title="Playlist Ranker - Merge Sort") as demo:
        gr.Markdown(
            "# 🎵 Playlist Ranker\nRank songs by a **vibe score** and watch **Merge Sort** do it, step by step.\n\n"
            "1. Enter songs as `title, energy, intensity, mood` (ratings 0-10), one per line "
            "(or click *Random playlist*).\n"
            "2. Pick a vibe (or set your own weights) and click **Rank & visualise**.\n"
            "3. Step through the sort with the slider, buttons or ▶ Play.")
        frames_state = gr.State([])
        with gr.Row():
            with gr.Column(scale=1):
                text = gr.Textbox(value=Example, lines=10, label="Songs (title, energy, intensity, mood)")
                with gr.Row():
                    n_rand = gr.Slider(3, 30, value=10, step=1, label="Random size")
                    rand_btn = gr.Button("🎲 Random playlist")
                preset = gr.Dropdown(list(PRESETS), value="Party 🎉", label="Vibe preset")
                we = gr.Slider(0, 10, value=8, step=1, label="Weight: energy")
                wi = gr.Slider(0, 10, value=10, step=1, label="Weight: intensity")
                wm = gr.Slider(0, 10, value=10, step=1, label="Weight: mood")
                top_n = gr.Slider(1, 10, value=3, step=1, label="Show top N")
                run_btn = gr.Button("Rank & visualise", variant="primary")
            with gr.Column(scale=2):
                status = gr.Markdown()
                view = gr.HTML()
                step = gr.Slider(0, 1, value=0, step=1, label="Step", interactive=False)
                with gr.Row():
                    prev_btn = gr.Button("⏮ Prev")
                    play_btn = gr.Button("▶ Play")
                    pause_btn = gr.Button("⏸ Pause")
                    next_btn = gr.Button("Next ⏭")
                top_md = gr.Markdown()
                table = gr.Dataframe(headers=["Rank", "Title", "Energy", "Intensity", "Mood", "Vibe score"],
                                     label="Full ranking", interactive=False)
        timer = gr.Timer(0.8, active=False)

        rand_btn.click(random_playlist, n_rand, text)
        preset.change(apply_preset, preset, [we, wi, wm])
        run_btn.click(run, [text, we, wi, wm, top_n],
                      [frames_state, status, view, step, top_md, table, timer])
        step.change(show, [step, frames_state], view)
        prev_btn.click(lambda s: max(0, s - 1), step, step)
        next_btn.click(lambda s, f: min(len(f) - 1, s + 1) if f else 0, [step, frames_state], step)
        play_btn.click(play, [step, frames_state], [timer, step])
        pause_btn.click(lambda: gr.update(active=False), None, timer)
        timer.tick(tick, [step, frames_state], [step, timer])
    return demo


if __name__ == "__main__":
    build_ui().launch(server_name="0.0.0.0")
