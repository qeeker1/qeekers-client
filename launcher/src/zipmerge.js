// Fügt zwei ZIP-/JAR-Dateien ohne Neupacken zusammen (für die Qeekers-Mod: Code je Version + gemeinsame Bilder und Sounds).
const fs = require('fs');

function split(buf) {
  let e = buf.length - 22;
  while (e >= 0 && buf.readUInt32LE(e) !== 0x06054b50) e--;
  if (e < 0) throw new Error('Keine gültige ZIP-Datei.');
  const count = buf.readUInt16LE(e + 10), size = buf.readUInt32LE(e + 12), start = buf.readUInt32LE(e + 16);
  return { data: buf.subarray(0, start), dir: Buffer.from(buf.subarray(start, start + size)), count };
}

function mergeZips(a, b, out) {
  const x = split(fs.readFileSync(a)), y = split(fs.readFileSync(b));
  for (let p = 0; p < y.dir.length;) { // Verweise der zweiten Datei verschieben
    if (y.dir.readUInt32LE(p) !== 0x02014b50) throw new Error('ZIP-Verzeichnis beschädigt.');
    y.dir.writeUInt32LE(y.dir.readUInt32LE(p + 42) + x.data.length, p + 42);
    p += 46 + y.dir.readUInt16LE(p + 28) + y.dir.readUInt16LE(p + 30) + y.dir.readUInt16LE(p + 32);
  }
  const end = Buffer.alloc(22), count = x.count + y.count;
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(count, 8); end.writeUInt16LE(count, 10);
  end.writeUInt32LE(x.dir.length + y.dir.length, 12);
  end.writeUInt32LE(x.data.length + y.data.length, 16);
  const tmp = `${out}.tmp`;
  fs.writeFileSync(tmp, Buffer.concat([x.data, y.data, x.dir, y.dir, end]));
  fs.renameSync(tmp, out);
}
module.exports = { mergeZips };
