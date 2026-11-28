/**
 * Check that two builds of the development data decode to the same figures (format changes of R6).
 * Usage: node scripts/compare-dev-data.ts <old dev folder> [<new dev folder> = public/dev]
 * Compares every <level>.props.json and <level>/<mode>.json present in both folders through the web's own
 * decoders (devdata.ts): region properties must be identical, and every breakdown must have the same year, source,
 * categories (in order), counts and shares (both formats carry the shares rounded to 6 decimals).
 */
import { readdirSync, readFileSync, existsSync, statSync } from "node:fs";
import { join } from "node:path";
import { decodeMode, propsFromColumns, type EncodedMode, type PropsFile } from "../src/devdata.ts";

const [oldDir, newDir = "public/dev"] = process.argv.slice(2);
if (!oldDir) throw new Error("usage: node scripts/compare-dev-data.ts <old dev folder> [<new dev folder>]");
const read = (p: string) => JSON.parse(readFileSync(p, "utf-8"));
let problems = 0;
let checked = 0;
let oldBytes = 0;
let newBytes = 0;
const fail = (msg: string) => {
  if (problems++ < 20) console.log("DIFF", msg);
};

for (const f of readdirSync(oldDir).filter((x) => x.endsWith(".props.json"))) {
  const b = join(newDir, f);
  if (!existsSync(b)) continue;
  oldBytes += statSync(join(oldDir, f)).size;
  newBytes += statSync(b).size;
  const pa = propsFromColumns(read(join(oldDir, f)) as PropsFile);
  const pb = propsFromColumns(read(b) as PropsFile);
  checked++;
  if (pa.length !== pb.length) fail(`${f}: ${pa.length} vs ${pb.length} features`);
  for (let i = 0; i < Math.min(pa.length, pb.length); i++) {
    if (JSON.stringify(pa[i]) !== JSON.stringify(pb[i])) {
      fail(`${f} #${i}: ${JSON.stringify(pa[i]).slice(0, 200)} vs ${JSON.stringify(pb[i]).slice(0, 200)}`);
      break;
    }
  }
}

for (const dir of readdirSync(oldDir).filter((x) => statSync(join(oldDir, x)).isDirectory())) {
  for (const f of readdirSync(join(oldDir, dir))) {
    const a = join(oldDir, dir, f);
    const b = join(newDir, dir, f);
    if (!existsSync(b)) {
      fail(`${dir}/${f} missing in the new build`);
      continue;
    }
    oldBytes += statSync(a).size;
    newBytes += statSync(b).size;
    const ma = decodeMode(read(a) as EncodedMode);
    const mb = decodeMode(read(b) as EncodedMode);
    checked++;
    if (ma.length !== mb.length) fail(`${dir}/${f}: ${ma.length} vs ${mb.length} rows`);
    for (let i = 0; i < ma.length; i++) {
      const x = ma[i];
      const y = mb[i];
      if (!x || !y) {
        if (x !== y) fail(`${dir}/${f} #${i}: ${JSON.stringify(x)} vs ${JSON.stringify(y)}`);
        continue;
      }
      if (x.year !== y.year || x.source_id !== y.source_id || !!x.nodata !== !!y.nodata) {
        fail(`${dir}/${f} #${i}: header ${x.year}/${x.source_id} vs ${y.year}/${y.source_id}`);
        continue;
      }
      const cx = x.cats ?? [];
      const cy = y.cats ?? [];
      const same = cx.length === cy.length &&
        cx.every((c, j) => c[0] === cy[j][0] && c[1] === cy[j][1] && c[2] === cy[j][2]);
      if (!same) fail(`${dir}/${f} #${i}: ${JSON.stringify(cx).slice(0, 200)} vs ${JSON.stringify(cy).slice(0, 200)}`);
    }
  }
}
console.log(`${checked} files compared, ${problems} differences; ${(oldBytes / 1e6).toFixed(1)} MB -> ${(newBytes / 1e6).toFixed(1)} MB`);
process.exit(problems ? 1 : 0);
