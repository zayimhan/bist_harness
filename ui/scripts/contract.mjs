// Sözleşme testi (tests/test_ui_contract.py çağırır): görünüm modelleri ön yüzün veri katmanından
// (data/live.ts liveFromView + applyEvent) hatasız geçer; çağrı ve durum sayıları korunur.
// node --experimental-strip-types ui/scripts/contract.mjs <görünüm JSON klasörü>
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { liveFromView } from "../src/data/live.ts";

const dir = process.argv[2];
const out = {};
for (const name of readdirSync(dir).filter((f) => f.endsWith(".json")).sort()) {
  const view = JSON.parse(readFileSync(join(dir, name), "utf8"));
  const live = liveFromView(name, view);
  out[name] = {
    calls: live.calls.length,
    executed: live.calls.filter((c) => c.eid).length,
    harness_codes: live.calls.filter((c) => c.code).map((c) => c.code),
    states: live.states,
    corrections: live.corrections.length,
    other: live.other.length,
    has_result: !!live.result,
  };
}
console.log(JSON.stringify(out));
