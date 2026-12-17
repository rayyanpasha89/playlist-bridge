/** Export the three presenter documents using Chrome's PDF engine and local fonts. */
"use strict";
const { chromium } = require("playwright-core");
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const path = require("node:path");
const format = [
  ["defense_cues", "Cue-Cards", "Presenter cues", 3],
  ["live_demo", "Demo-Runbook", "Live demonstration", 1],
  ["viva_handbook", "Viva-Handbook", "Technical viva", 1],
];
const css = `
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:"Helvetica Neue",Arial,sans-serif;background:white;color:#211e36;-webkit-print-color-adjust:exact}
section{width:210mm;height:296.7mm;position:relative;padding:15mm 16mm 14mm;break-after:page}
section:last-child{break-after:auto}
header,footer,h2{display:flex;justify-content:space-between;align-items:center;gap:14px}
header{padding-bottom:11px;border-bottom:2px solid #211e36;font:650 17px "Avenir Next",Arial}
header b:before{content:"";display:inline-block;width:28px;height:12px;background:#ffab85;border-radius:10px 10px 2px 2px;margin-right:10px}
header span{color:#5535c9}
footer{position:absolute;bottom:10mm;left:16mm;right:16mm;font-size:13px;color:#5e596f}
main{font-size:18.5px;line-height:1.37}
article{padding-top:1.25em}
h2{line-height:1.14;letter-spacing:-.04em;margin:0 0 .6em;font-family:"Avenir Next",Arial,sans-serif;font-size:1.68em;font-weight:650}
h2 span{border-radius:9px;background:#ebe6ff;color:#5036ba;letter-spacing:0;padding:7px 10px;font:600 .47em "Helvetica Neue",Arial;white-space:nowrap}
h3{font-weight:650;color:#392589;font-size:1.12em;line-height:1.2;margin:1.02em 0 .28em}
strong{font-weight:650;color:#3d2b89}
p{margin:.64em 0 0}
h3+p{margin:0}
a{color:inherit;text-decoration:underline;text-decoration-color:#a49fd7;text-underline-offset:3px}
.defense_cues main{display:grid;grid-template-rows:repeat(3,1fr);height:248mm;font-size:20px;line-height:1.26}
.defense_cues article+article{border-top:1px dashed #8270c4}
.defense_cues h2{font-size:1.32em}
.defense_cues article{padding:1.1em 0 .8em}
.defense_cues p{margin:.32em 0}
.defense_cues p:nth-child(3){font-weight:500}
.defense_cues h2 span{font-size:.62em}
.live_demo p{margin:1em 0 0}.live_demo h2{color:#211e36}.live_demo p:last-child{background:#f1edff;padding:.7em .9em;border-left:5px solid #5b3ad2;border-radius:0 8px 8px 0}
`;
async function print(b, [file, suffix, title, n], folder) {
  const dest = path.join(folder, "Playlist-Bridge-" + suffix + ".pdf");
  if (fs.existsSync(dest)) throw Error("Choose an unused folder.");
  const src = fs
    .readFileSync("docs/" + file + ".md", "utf8")
    .split("\n## ")
    .slice(1);
  const entries = JSON.parse(
    execFileSync(
      ".venv/bin/python",
      [
        "-c",
        'import sys,json,markdown_it; md=markdown_it.MarkdownIt("commonmark",{"html":False});print(json.dumps([md.render(x) for x in json.load(sys.stdin)]))',
      ],
      { input: JSON.stringify(src.map((x) => x.slice(x.indexOf("\n") + 1))) },
    ),
  );
  let html =
    '<meta charset="utf-8"><title>Playlist Bridge · ' +
    title +
    "</title><style>" +
    css +
    '</style><body class="' +
    file +
    '">';
  for (let i = 0; i < src.length; i += n) {
    html +=
      "<section><header><b>Playlist Bridge</b><span>" +
      title +
      "</span></header><main>";
    for (let j = i; j < i + n; j++) {
      const [h, sub] = src[j].split("\n")[0].split(" | ");
      html +=
        "<article><h2>" +
        h +
        "<span>" +
        sub +
        "</span></h2>" +
        entries[j] +
        "</article>";
    }
    html +=
      "</main><footer><span>Rayyan Pasha &nbsp; / &nbsp; 18 December 2026</span><b>" +
      String(i / n + 1).padStart(2, "0") +
      " &nbsp;/&nbsp; " +
      src.length / n +
      "</b></footer></section>";
  }
  const p = await b.newPage();
  await p.route("**/*", (r) => r.abort());
  await p.setContent(html + "</body>");
  await p.emulateMedia({ media: "print" });
  const sizes = await p.evaluate(async () => {
    await document.fonts.ready;
    return [...document.querySelectorAll("section")].map((sec) => {
      const main = sec.querySelector("main"),
        footer = sec.querySelector("footer");
      let size = parseFloat(getComputedStyle(main).fontSize);
      const ok = () =>
        main.getBoundingClientRect().bottom + 16 <
          footer.getBoundingClientRect().top &&
        [...main.children].every(
          (c) =>
            c.scrollWidth <= c.clientWidth &&
            c.scrollHeight <= c.clientHeight + 1,
        ) &&
        [...main.children].every(
          (el, i) =>
            el.lastElementChild.getBoundingClientRect().bottom + 10 <
            (main.children[i + 1] || footer).getBoundingClientRect().top,
        );
      while (!ok() && size >= 15) {
        size -= 0.25;
        main.style.fontSize = size + "px";
      }
      if (!ok())
        throw Error("Overflow at " + sec.querySelector("h2").textContent);
      return size;
    });
  });
  console.log(file, sizes);
  await p.pdf({
    path: dest,
    preferCSSPageSize: true,
    printBackground: true,
    tagged: true,
    outline: true,
  });
  await p.close();
}
(async () => {
  const dest = process.argv[2];
  if (!dest) throw Error("Provide a new destination folder");
  fs.mkdirSync(dest);
  const b = await chromium.launch({
    executablePath:
      process.env.PB_CHROME ||
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  });
  try {
    for (const f of format) await print(b, f, dest);
  } finally {
    await b.close();
  }
})();
