// Tages-Shop: gleiche Auswahl für alle an einem Tag (UTC). Dieselbe Datei liegt im Launcher (src/shopdaily.js).
function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function dayKey(date = new Date()) {
  return date.getUTCFullYear() * 10000 + (date.getUTCMonth() + 1) * 100 + date.getUTCDate();
}

function dailyPicks(shop, date = new Date()) {
  const pool = shop.items.filter((i) => i.price && !i.exclusive).sort((a, b) => (a.key < b.key ? -1 : 1));
  const rand = rng(dayKey(date));
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  const { count, discounted, discount } = shop.daily;
  return pool.slice(0, count).map((it, idx) => ({
    key: it.key,
    oldPrice: idx < discounted ? it.price : null,
    price: idx < discounted ? Math.round((it.price * (1 - discount)) / 10) * 10 : it.price,
  }));
}

// Preis heute (mit Tagesrabatt)
function priceOf(shop, key, date = new Date()) {
  const daily = dailyPicks(shop, date).find((d) => d.key === key);
  if (daily) return daily.price;
  const it = shop.items.find((i) => i.key === key);
  return it ? it.price : null;
}

module.exports = { dailyPicks, priceOf, dayKey };
