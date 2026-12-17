// Run on the dedicated local Day 14 page with its preset fields. No reactions.
// The final request marker changes for every response, including repeat inputs.
async (mode, count) => {
  const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
  const marker = () => document.body.innerText.match(/Five alternatives ready\s*·\s*(Known songs|Cold start)\s*·\s*Response ([0-9a-f]{8})/);
  const measurements = [];
  if (document.title !== "Playlist Bridge | Explain a bridge" ||
      !["Known songs", "Cold start"].includes(mode) || count > 51) throw Error("Wrong target");
  for (let i = 0; i < count; i++) {
    const button = [...document.querySelectorAll("button")].find(b => b.innerText.trim() === "Build five bridges");
    if (document.visibilityState !== "visible" || !button || button.disabled) throw Error("Form unavailable");
    const before = marker()?.[2];
    const start = performance.now();
    button.click();
    let value;
    do {
      await frame();
      if (performance.now() - start > 4000) throw Error("No completed result");
      value = marker();
    } while (!value || value[1] !== mode || value[2] === before);
    await frame();
    const duration = performance.now() - start;
    const body = document.body.innerText;
    const elapsed = body.match(/API round trip ([\d.]+) ms/);
    const proof = mode === "Known songs" ? "The neural model ranked" : "catalog tags match";
    if (!elapsed || !body.includes("Bridge 5") || !body.includes(proof) ||
        body.includes("cached popular songs") || document.visibilityState !== "visible") throw Error("Incomplete result");
    measurements.push([+duration.toFixed(2), Number(elapsed[1])]);
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  return measurements;
}
