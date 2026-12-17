"use strict";

// Loaded after the original Studio client in the comparison edition only.
(() => {
  const compare = button("Compare & remix", openComparison);
  compare.id = "compare";
  compare.hidden = true;
  $("edit").before(compare);

  const trail = node("section", undefined, "journey");
  trail.id = "journey";
  trail.setAttribute("aria-label", "How this pair reached the screen");
  const dialog = node("dialog");
  dialog.id = "remix";
  dialog.setAttribute("aria-labelledby", "remixTitle");
  document.body.append(dialog);
  let cycle = 0;
  const close = () => {
    cycle++;
    if (dialog.open) dialog.close();
    dialog.replaceChildren();
  };
  dialog.oncancel = close;
  window.addEventListener("hashchange", close);

  function section(label, detail) {
    const part = node("div");
    part.append(node("strong", label), node("p", detail));
    trail.append(part);
    return part;
  }

  function update() {
    compare.hidden = !result || ends.length !== 2 || !!result.fallback;
    if (!result || custom || result.route !== "blend") return;
    trail.replaceChildren();
    $("reasons").prepend(trail);
    if (!result.trace) {
      section(
        "Ranks unavailable",
        "This build has score contributions only. Rebuild to see all three stages.",
      );
      return;
    }
    const { slots, before } = result.trace[number];
    const first = section("1   Find songs", "Neural search and directed links give 100 songs per gap.");
    const second = section(
      "2   Rank songs",
      "Five signals reorder the same lists. A lower rank number is better.",
    );
    slots.forEach(([a, b], j) => {
      for (const [box, rank] of [
        [first, a],
        [second, b],
      ]) {
        const line = node("div", undefined, "traceLine");
        line.append(node("span", current[j].title), node("b", "#" + rank));
        box.append(line);
      }
    });
    const last = section("3   Choose pairs", "The final five favor pairs that repeat fewer artists.");
    last.append(
      node("div", "#" + before + " → #" + (number + 1), "rowMove"),
      node("small", "Pair rank before and after diversity"),
    );
  }

  // One update per completed draw, including the existing editor and reset.
  new MutationObserver(update).observe($("lineup"), { childList: true });

  // Keep manually added tracks available when a user reopens the edit dialog.
  $("edit").addEventListener("click", () => {
    if (!custom || !$("editor").open) return;
    for (const song of current) {
      if (!inEditor.some((s) => s.id === song.id)) inEditor.push(song);
    }
    populatePicks(current.map((s) => s.id));
  });

  function same(a, b) {
    return a.every((s, j) => s.id === b[j].id);
  }

  async function openComparison() {
    if (compare.hidden || !result) return;
    const id = ++cycle,
      seriesId = token,
      source = result;
    const active = () => id === cycle && dialog.open && seriesId === token && result === source;
    const header = node("div", undefined, "row");
    const title = node("h2", "Compare & remix");
    title.id = "remixTitle";
    const cancel = button("Cancel", close, "subtle");
    header.append(title, cancel);
    const status = node("p", "Checking both models for these songs…", "remixStatus");
    status.setAttribute("role", "status");
    dialog.replaceChildren(header, status);
    if (!dialog.open) dialog.showModal();
    cancel.focus();
    const inputs = ends.map((s) => s.id);
    const groups = [];
    try {
      // The server has one worker. Fetch sequentially and reject a rescue list.
      for (const [mode, label] of [
        ["blend", "Balanced"],
        ["boost", "Deep search"],
      ]) {
        const data = mode === source.route ? source : await api("build", { mode, ends: inputs });
        if (!active()) return;
        if (data.fallback || data.route !== mode || data.pairs.length !== 5) throw new Error();
        groups.push({ data, label, ids: new Set(data.pairs.flatMap((p) => p.songs.map((s) => s.id))) });
      }
    } catch {
      if (active()) {
        status.textContent = "Both models need to finish. Your mix is unchanged.";
        dialog.append(button("Try again", openComparison));
      }
      return;
    }
    const more = button("Show ten distinct picks", changeList, "subtle");
    more.id = "different";
    const message = node("div", undefined, "remixMessage");
    message.append(status, more);
    dialog.append(message);
    function describeLists() {
      const other = groups.at(-1).bin.hidden ? groups[1] : groups.at(-1);
      const shared = [...groups[0].ids].filter((x) => other.ids.has(x)).length;
      status.textContent =
        (shared === 0 ? "No songs appear" : shared + (shared === 1 ? " song appears" : " songs appear")) +
        " in both lists. Choose one song for each spot.";
    }
    async function changeList() {
      if (groups.length === 2) {
        more.disabled = true;
        try {
          const data =
            source.route === "distinct" ? source : await api("build", { mode: "distinct", ends: inputs });
          if (!active()) return;
          const ids = new Set(data.pairs.flatMap((p) => p.songs.map((s) => s.id)));
          if (data.route !== "distinct" || data.fallback || data.pairs.length !== 5 || ids.size !== 10)
            throw new Error();
          const item = { data, ids, label: "No repeats" };
          groups.push(item);
          showBin(item);
        } catch {
          if (active())
            status.textContent = "Ten distinct picks are unavailable. Keep these choices or retry.";
          return;
        } finally {
          more.disabled = false;
        }
      }
      const distinct = !groups[1].bin.hidden;
      groups[1].bin.hidden = distinct;
      groups[2].bin.hidden = !distinct;
      more.textContent = distinct ? "Back to Deep search" : "Show ten distinct picks";
      describeLists();
      refresh();
    }
    const queue = node("div", undefined, "queue");
    const bins = node("div", undefined, "bins");
    const footer = node("div", undefined, "remixFoot");
    const summary = node("p");
    summary.setAttribute("aria-live", "polite");
    const picks = [...current];
    const controls = [];
    const apply = button(
      "Use this mix",
      () => {
        if (!active() || picks[0].id === picks[1].id) return;
        const match = source.pairs.findIndex((p) => same(p.songs, picks));
        close();
        if (match !== -1) {
          number = match;
          current = source.pairs[match].songs;
          custom = false;
        } else {
          current = picks;
          custom = true;
        }
        draw();
        $("save").focus();
        notify(custom ? "Your edit is ready to save." : "Pair selected. Save when ready.");
      },
      "primary",
    );
    const reset = button(
      "Reset picks",
      () => {
        picks.splice(0, 2, ...current);
        refresh();
      },
      "subtle",
    );
    footer.append(summary, reset, apply);
    const pick = (song, j) => {
      if (picks[1 - j].id === song.id) return;
      picks[j] = song;
      refresh();
    };
    function showBin(group) {
      const { data, label, ids } = group;
      const bin = node("section", undefined, "bin");
      group.bin = bin;
      const heading = node("div", undefined, "row");
      heading.append(node("h3", label), node("small", ids.size + " unique songs"));
      bin.append(heading);
      const labels = node("div", undefined, "binRow binLabels");
      labels.append(node("span", ""), node("span", "First pick"), node("span", "Second pick"));
      bin.append(labels);
      data.pairs.forEach((pair, i) => {
        const line = node("div", undefined, "binRow");
        line.append(node("small", "0" + (i + 1)));
        pair.songs.forEach((song, j) => {
          const choice = button("", () => pick(song, j), "selectPick");
          choice.setAttribute(
            "aria-label",
            label + " row " + (i + 1) + ", pick " + (j + 1) + ", " + song.title + " by " + song.artist,
          );
          choice.append(describe(song));
          controls.push({ choice, song, j });
          line.append(choice);
        });
        bin.append(line);
      });
      bins.append(bin);
    }
    function refresh() {
      queue.replaceChildren();
      [ends[0], ...picks, ends[1]].forEach((song, i) => {
        const track = node("div");
        track.append(node("small", ["Start", "Pick 1", "Pick 2", "Finish"][i]), describe(song));
        queue.append(track);
      });
      for (const { choice, song, j } of controls) {
        choice.setAttribute("aria-pressed", String(picks[j].id === song.id));
        choice.disabled = picks[1 - j].id === song.id;
        choice.title = choice.disabled ? "Already in the other spot" : label(song);
      }
      const matches = groups.filter((g) => g.data.pairs.some((p) => same(p.songs, picks)));
      const recognized = source.pairs.some((p) => same(p.songs, picks));
      const found = matches.length
        ? "Pair from " + matches.map((g) => g.label).join(" and ") + "."
        : "New combination.";
      summary.textContent =
        found + (recognized ? " Original explanation available." : " Your edit has no model score.");
    }
    groups.forEach(showBin);
    describeLists();
    dialog.append(queue, bins, footer);
    refresh();
  }
})();
