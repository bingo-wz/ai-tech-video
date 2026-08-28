import {createHash} from "node:crypto";
import {createWriteStream} from "node:fs";
import {mkdir, readFile, rename, rm} from "node:fs/promises";
import {Readable} from "node:stream";
import {pipeline} from "node:stream/promises";
import {fileURLToPath} from "node:url";

const FONT_URL =
  "https://raw.githubusercontent.com/notofonts/noto-cjk/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf";
const FONT_SHA256 = "2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b";
const fontPath = fileURLToPath(
  new URL("../src/assets/fonts/NotoSansCJKsc-Regular.otf", import.meta.url)
);
const temporaryPath = `${fontPath}.download`;

const digest = async (path) =>
  createHash("sha256").update(await readFile(path)).digest("hex");

const validExistingFont = async () => {
  try {
    return (await digest(fontPath)) === FONT_SHA256;
  } catch (error) {
    if (error?.code === "ENOENT") return false;
    throw error;
  }
};

if (await validExistingFont()) {
  console.log(`font ready: ${fontPath}`);
  process.exit(0);
}

await mkdir(new URL("../src/assets/fonts/", import.meta.url), {recursive: true});
await rm(temporaryPath, {force: true});
console.log("downloading pinned Noto Sans CJK SC font...");
const response = await fetch(FONT_URL, {redirect: "follow"});
if (!response.ok || !response.body) {
  throw new Error(`font download failed: HTTP ${response.status}`);
}
await pipeline(Readable.fromWeb(response.body), createWriteStream(temporaryPath));
const actualSha256 = await digest(temporaryPath);
if (actualSha256 !== FONT_SHA256) {
  await rm(temporaryPath, {force: true});
  throw new Error(
    `font checksum mismatch: expected ${FONT_SHA256}, received ${actualSha256}`
  );
}
await rename(temporaryPath, fontPath);
console.log(`font installed: ${fontPath}`);
