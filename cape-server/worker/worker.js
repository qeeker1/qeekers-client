// Qeekers Cape-Server für Cloudflare Workers (kostenlos, ohne Karte).
// Diese Datei wird von tools/build_worker.py zu worker.js gebaut (Shop- und Tebex-Daten werden eingesetzt).
//
// Einstellungen im Cloudflare-Dashboard (Worker -> Settings):
//   KV-Namespace-Binding:  QK              (Speicher für Coins, Capes, Cosmetics)
//   Variable:              PRESET_BASE     (z. B. https://qeekers-capes.qeekers.workers.dev – dort liegen die Shop-Capes)
//   Secret:                TEBEX_SECRET    (Webhook-Secret aus Tebex)
//   Variable (optional):   ADMIN_UUIDS     (weitere Admin-Accounts, kommagetrennt)
//   Secret (optional):     ADMIN_KEY       (Notfall-Schlüssel für /admin/*)
//
// Endpunkte wie beim Node-Server: /capes, /cosmetics, /shop/*, /admin/grant, /tebex/webhook, /health

const SHOP = {"currency":{"name":"Q-Coins","daily":50,"start":200},"daily":{"count":6,"discounted":2,"discount":0.3},"items":[{"key":"cape:qeeker-white","price":300,"exclusive":false},{"key":"cape:qeeker","price":300,"exclusive":false},{"key":"cape:qeeker-thunder","price":300,"exclusive":false},{"key":"cape:qeeker-galaxy","price":300,"exclusive":false},{"key":"cape:qeeker-gold","price":300,"exclusive":false},{"key":"cape:logo-black","price":0,"exclusive":false},{"key":"cape:logo-white","price":0,"exclusive":false},{"key":"cape:logo-gold","price":0,"exclusive":false},{"key":"cape:logo-yellow","price":0,"exclusive":false},{"key":"cape:logo-purple","price":0,"exclusive":false},{"key":"cape:logo-ice","price":0,"exclusive":false},{"key":"cape:logo-red","price":0,"exclusive":false},{"key":"cape:purpleblud","price":null,"exclusive":true},{"key":"cape:thundersmp","price":null,"exclusive":true},{"key":"cape:team-staff","price":null,"exclusive":true},{"key":"cape:winter","price":300,"exclusive":false},{"key":"cape:xmas","price":300,"exclusive":false},{"key":"cape:sakura","price":300,"exclusive":false},{"key":"cape:aurora","price":300,"exclusive":false},{"key":"cape:lava","price":300,"exclusive":false},{"key":"cape:marble","price":300,"exclusive":false},{"key":"cape:carbon","price":300,"exclusive":false},{"key":"cape:neon","price":300,"exclusive":false},{"key":"cape:sunset","price":300,"exclusive":false},{"key":"cape:thunder","price":0,"exclusive":false},{"key":"cape:ember","price":0,"exclusive":false},{"key":"cape:ocean","price":0,"exclusive":false},{"key":"cape:mint","price":0,"exclusive":false},{"key":"cape:anim-qeeker","price":600,"exclusive":false},{"key":"cape:anim-storm","price":600,"exclusive":false},{"key":"cape:anim-galaxy","price":600,"exclusive":false},{"key":"cape:anim-snow","price":600,"exclusive":false},{"key":"cape:anim-rainbow","price":600,"exclusive":false},{"key":"cape:anim-neon","price":600,"exclusive":false},{"key":"cape:anim-lava","price":600,"exclusive":false},{"key":"cape:anim-aurora","price":600,"exclusive":false},{"key":"cosmetic:angel-wings","price":800,"exclusive":false},{"key":"cosmetic:fallen-wings","price":800,"exclusive":false},{"key":"cosmetic:frost-angel-wings","price":800,"exclusive":false},{"key":"cosmetic:phoenix-wings","price":800,"exclusive":false},{"key":"cosmetic:galaxy-wings","price":800,"exclusive":false},{"key":"cosmetic:sunset-wings","price":800,"exclusive":false},{"key":"cosmetic:daylight-wings","price":800,"exclusive":false},{"key":"cosmetic:demon-wings","price":800,"exclusive":false},{"key":"cosmetic:void-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:frost-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:thunder-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:ember-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:monarch-wings","price":450,"exclusive":false},{"key":"cosmetic:azure-wings","price":450,"exclusive":false},{"key":"cosmetic:qeeker-butterfly","price":450,"exclusive":false},{"key":"cosmetic:sakura-wings","price":450,"exclusive":false},{"key":"cosmetic:mech-wings","price":800,"exclusive":false},{"key":"cosmetic:red-mech-wings","price":800,"exclusive":false},{"key":"cosmetic:gold-mech-wings","price":800,"exclusive":false},{"key":"cosmetic:qeeker-mech-wings","price":800,"exclusive":false},{"key":"cosmetic:crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:ice-crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:emerald-crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:ruby-crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:fairy-wings","price":450,"exclusive":false},{"key":"cosmetic:rose-fairy-wings","price":450,"exclusive":false},{"key":"cosmetic:emerald-fairy-wings","price":450,"exclusive":false},{"key":"cosmetic:royal-crown","price":800,"exclusive":false},{"key":"cosmetic:diamond-crown","price":800,"exclusive":false},{"key":"cosmetic:void-crown","price":800,"exclusive":false},{"key":"cosmetic:qeeker-crown","price":800,"exclusive":false},{"key":"cosmetic:cat-ears","price":250,"exclusive":false},{"key":"cosmetic:white-cat-ears","price":250,"exclusive":false},{"key":"cosmetic:fox-ears","price":450,"exclusive":false},{"key":"cosmetic:propeller-cap","price":450,"exclusive":false},{"key":"cosmetic:gold-halo","price":450,"exclusive":false},{"key":"cosmetic:void-halo","price":450,"exclusive":false},{"key":"cosmetic:frost-halo","price":450,"exclusive":false},{"key":"cosmetic:devil-horns","price":450,"exclusive":false},{"key":"cosmetic:void-horns","price":450,"exclusive":false},{"key":"cosmetic:fox-tail","price":450,"exclusive":false},{"key":"cosmetic:arctic-tail","price":450,"exclusive":false},{"key":"cosmetic:void-tail","price":450,"exclusive":false},{"key":"cosmetic:dragon-tail","price":800,"exclusive":false},{"key":"cosmetic:frost-dragon-tail","price":800,"exclusive":false},{"key":"cosmetic:katana","price":450,"exclusive":false},{"key":"cosmetic:qeeker-katana","price":800,"exclusive":false},{"key":"cosmetic:jetpack","price":800,"exclusive":false},{"key":"cosmetic:frost-jetpack","price":800,"exclusive":false},{"key":"cosmetic:qeeker-jetpack","price":800,"exclusive":false},{"key":"cosmetic:pixel-shades","price":450,"exclusive":false},{"key":"cosmetic:gold-shades","price":800,"exclusive":false},{"key":"cosmetic:cyber-visor","price":800,"exclusive":false},{"key":"cosmetic:qeeker-visor","price":800,"exclusive":false},{"key":"cosmetic:red-visor","price":800,"exclusive":false},{"key":"cosmetic:gentleman","price":450,"exclusive":false},{"key":"cosmetic:ninja-mask","price":250,"exclusive":false},{"key":"cosmetic:clown-nose","price":0,"exclusive":false},{"key":"cosmetic:frost-sword","price":800,"exclusive":false},{"key":"cosmetic:ember-sword","price":800,"exclusive":false},{"key":"cosmetic:void-sword","price":800,"exclusive":false},{"key":"cosmetic:qeeker-sword","price":800,"exclusive":false},{"key":"cosmetic:magic-wand","price":450,"exclusive":false},{"key":"cosmetic:lollipop","price":250,"exclusive":false},{"key":"cosmetic:thunder-hammer","price":800,"exclusive":false},{"key":"cosmetic:pet-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:buddy-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:pet-frost-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:buddy-frost-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:pet-void-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:buddy-void-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:pet-ghost","price":450,"exclusive":false},{"key":"cosmetic:buddy-ghost","price":450,"exclusive":false},{"key":"cosmetic:pet-pink-ghost","price":450,"exclusive":false},{"key":"cosmetic:buddy-pink-ghost","price":450,"exclusive":false},{"key":"cosmetic:pet-bee","price":450,"exclusive":false},{"key":"cosmetic:buddy-bee","price":450,"exclusive":false},{"key":"cosmetic:pet-slime","price":250,"exclusive":false},{"key":"cosmetic:buddy-slime","price":250,"exclusive":false},{"key":"cosmetic:pet-magma-slime","price":450,"exclusive":false},{"key":"cosmetic:buddy-magma-slime","price":450,"exclusive":false},{"key":"cosmetic:pet-qeeker-drone","price":800,"exclusive":false},{"key":"cosmetic:buddy-qeeker-drone","price":800,"exclusive":false},{"key":"cosmetic:pet-cyber-drone","price":800,"exclusive":false},{"key":"cosmetic:buddy-cyber-drone","price":800,"exclusive":false},{"key":"cosmetic:pet-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:buddy-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:pet-arctic-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:buddy-arctic-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:pet-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:buddy-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:pet-orange-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:buddy-orange-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:pet-axolotl","price":450,"exclusive":false},{"key":"cosmetic:buddy-axolotl","price":450,"exclusive":false},{"key":"cosmetic:pet-blue-axolotl","price":800,"exclusive":false},{"key":"cosmetic:buddy-blue-axolotl","price":800,"exclusive":false},{"key":"cosmetic:pet-mini-qeeker","price":800,"exclusive":false},{"key":"cosmetic:buddy-mini-qeeker","price":800,"exclusive":false},{"key":"cosmetic:cloud-hat","price":450,"exclusive":false},{"key":"cosmetic:storm-cloud-hat","price":800,"exclusive":false},{"key":"cosmetic:rain-cloud-hat","price":800,"exclusive":false},{"key":"cosmetic:sunset-cloud-hat","price":450,"exclusive":false},{"key":"cosmetic:saturn-hat","price":800,"exclusive":false},{"key":"cosmetic:ice-planet-hat","price":800,"exclusive":false},{"key":"cosmetic:head-cat","price":250,"exclusive":false},{"key":"cosmetic:head-orange-cat","price":250,"exclusive":false},{"key":"cosmetic:head-fox","price":450,"exclusive":false},{"key":"cosmetic:head-arctic-fox","price":450,"exclusive":false},{"key":"cosmetic:head-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:head-axolotl","price":450,"exclusive":false},{"key":"cosmetic:head-slime","price":250,"exclusive":false},{"key":"cosmetic:knight-helm","price":800,"exclusive":false},{"key":"cosmetic:gold-knight-helm","price":800,"exclusive":false},{"key":"cosmetic:void-knight-helm","price":800,"exclusive":false},{"key":"cosmetic:kabuto","price":800,"exclusive":false},{"key":"cosmetic:qeeker-kabuto","price":800,"exclusive":false},{"key":"cosmetic:headphones","price":450,"exclusive":false},{"key":"cosmetic:pink-headphones","price":450,"exclusive":false},{"key":"cosmetic:qeeker-headphones","price":450,"exclusive":false},{"key":"cosmetic:bunny-ears","price":250,"exclusive":false},{"key":"cosmetic:dark-bunny-ears","price":250,"exclusive":false},{"key":"cosmetic:flame-crown","price":800,"exclusive":false},{"key":"cosmetic:soul-crown","price":800,"exclusive":false},{"key":"cosmetic:witch-hat","price":450,"exclusive":false},{"key":"cosmetic:top-hat","price":450,"exclusive":false},{"key":"cosmetic:santa-hat","price":450,"exclusive":false},{"key":"cosmetic:qeeker-santa-hat","price":450,"exclusive":false},{"key":"cosmetic:light-antlers","price":800,"exclusive":false},{"key":"cosmetic:oni-mask","price":800,"exclusive":false},{"key":"cosmetic:frost-oni-mask","price":800,"exclusive":false},{"key":"cosmetic:gas-mask","price":450,"exclusive":false},{"key":"cosmetic:backpack","price":450,"exclusive":false},{"key":"cosmetic:qeeker-backpack","price":450,"exclusive":false},{"key":"cosmetic:guitar","price":450,"exclusive":false},{"key":"cosmetic:neon-guitar","price":800,"exclusive":false},{"key":"cosmetic:balloons","price":450,"exclusive":false},{"key":"cosmetic:heart-balloons","price":450,"exclusive":false},{"key":"cosmetic:boombox","price":800,"exclusive":false},{"key":"cosmetic:gift-sack","price":800,"exclusive":false},{"key":"cosmetic:soul-scythe","price":800,"exclusive":false},{"key":"cosmetic:gold-scythe","price":800,"exclusive":false},{"key":"cosmetic:sea-trident","price":800,"exclusive":false},{"key":"cosmetic:candy-cane","price":450,"exclusive":false},{"key":"cosmetic:neon-blade","price":800,"exclusive":false},{"key":"cosmetic:red-neon-blade","price":800,"exclusive":false},{"key":"cosmetic:shoe-rocket","price":800,"exclusive":false},{"key":"cosmetic:shoe-qeeker-rocket","price":800,"exclusive":false},{"key":"cosmetic:dance-floor","price":800,"exclusive":false},{"key":"cosmetic:pet-snowman","price":450,"exclusive":false},{"key":"cosmetic:buddy-snowman","price":450,"exclusive":false},{"key":"cosmetic:pet-penguin","price":450,"exclusive":false},{"key":"cosmetic:buddy-penguin","price":450,"exclusive":false},{"key":"cosmetic:head-penguin","price":450,"exclusive":false},{"key":"cosmetic:sky-dragon","price":1200,"exclusive":false},{"key":"cosmetic:jade-dragon","price":1200,"exclusive":false},{"key":"cosmetic:frost-dragon","price":1200,"exclusive":false},{"key":"cosmetic:void-dragon","price":1200,"exclusive":false},{"key":"cosmetic:seraph-wings","price":1200,"exclusive":false},{"key":"cosmetic:void-seraph-wings","price":1200,"exclusive":false},{"key":"cosmetic:ember-seraph-wings","price":1200,"exclusive":false},{"key":"cosmetic:nine-tails","price":1200,"exclusive":false},{"key":"cosmetic:spirit-nine-tails","price":1200,"exclusive":false},{"key":"cosmetic:void-nine-tails","price":1200,"exclusive":false},{"key":"cosmetic:aura-koi","price":800,"exclusive":false},{"key":"cosmetic:aura-gold-koi","price":800,"exclusive":false},{"key":"cosmetic:black-hole","price":1200,"exclusive":false},{"key":"cosmetic:void-black-hole","price":1200,"exclusive":false},{"key":"cosmetic:blade-wings","price":800,"exclusive":false},{"key":"cosmetic:ember-blade-wings","price":800,"exclusive":false},{"key":"cosmetic:void-blade-wings","price":800,"exclusive":false},{"key":"cosmetic:shard-crown","price":800,"exclusive":false},{"key":"cosmetic:void-shard-crown","price":800,"exclusive":false},{"key":"cosmetic:frost-shard-crown","price":800,"exclusive":false},{"key":"cosmetic:ruby-shard-crown","price":800,"exclusive":false},{"key":"cosmetic:shark-hood","price":800,"exclusive":false},{"key":"cosmetic:pink-shark-hood","price":800,"exclusive":false},{"key":"cosmetic:frog-hood","price":450,"exclusive":false},{"key":"cosmetic:dino-hood","price":450,"exclusive":false},{"key":"cosmetic:axolotl-hood","price":800,"exclusive":false},{"key":"cosmetic:shadow-hood","price":800,"exclusive":false},{"key":"cosmetic:blood-hood","price":800,"exclusive":false},{"key":"cosmetic:pet-capybara","price":800,"exclusive":false},{"key":"cosmetic:buddy-capybara","price":800,"exclusive":false},{"key":"cosmetic:pet-duck","price":450,"exclusive":false},{"key":"cosmetic:buddy-duck","price":450,"exclusive":false},{"key":"cosmetic:pet-sir-duck","price":800,"exclusive":false},{"key":"cosmetic:buddy-sir-duck","price":800,"exclusive":false},{"key":"cosmetic:head-capybara","price":800,"exclusive":false},{"key":"cosmetic:head-duck","price":450,"exclusive":false},{"key":"cosmetic:rune-circle","price":800,"exclusive":false},{"key":"cosmetic:frost-rune-circle","price":800,"exclusive":false},{"key":"cosmetic:gold-rune-circle","price":800,"exclusive":false},{"key":"cosmetic:blood-rune-circle","price":800,"exclusive":false},{"key":"cosmetic:orbit-crystals","price":800,"exclusive":false},{"key":"cosmetic:void-crystals","price":800,"exclusive":false},{"key":"cosmetic:frost-crystals","price":800,"exclusive":false},{"key":"cosmetic:sword-orbit","price":800,"exclusive":false},{"key":"cosmetic:ember-sword-orbit","price":800,"exclusive":false},{"key":"cosmetic:qeeker-logo-float","price":800,"exclusive":false},{"key":"cosmetic:cabin-beanie","price":450,"exclusive":false},{"key":"cosmetic:cabin-earflap","price":450,"exclusive":false},{"key":"cosmetic:cranberry-beanie","price":450,"exclusive":false},{"key":"cosmetic:cranberry-earflap","price":450,"exclusive":false},{"key":"cosmetic:evergreen-beanie","price":450,"exclusive":false},{"key":"cosmetic:evergreen-earflap","price":450,"exclusive":false},{"key":"cosmetic:fjord-beanie","price":450,"exclusive":false},{"key":"cosmetic:fjord-earflap","price":450,"exclusive":false},{"key":"cosmetic:qeeker-beanie","price":450,"exclusive":false},{"key":"cosmetic:qeeker-earflap","price":450,"exclusive":false},{"key":"cosmetic:malachit-horns","price":800,"exclusive":false},{"key":"cosmetic:rhodonit-horns","price":800,"exclusive":false},{"key":"cosmetic:tansanit-horns","price":800,"exclusive":false},{"key":"cosmetic:saphir-horns","price":800,"exclusive":false},{"key":"cosmetic:snowstorm-halo","price":800,"exclusive":false},{"key":"cosmetic:bandana-rot","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-rot","price":250,"exclusive":false},{"key":"cosmetic:bandana-blau","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-blau","price":250,"exclusive":false},{"key":"cosmetic:bandana-schwarz","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-schwarz","price":250,"exclusive":false},{"key":"cosmetic:bandana-grün","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-grün","price":250,"exclusive":false},{"key":"cosmetic:bandana-qeeker","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-qeeker","price":250,"exclusive":false},{"key":"cosmetic:bandana-lila","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-lila","price":250,"exclusive":false},{"key":"cosmetic:shoe-sneaker","price":250,"exclusive":false},{"key":"cosmetic:shoe-sneaker-blau","price":250,"exclusive":false},{"key":"cosmetic:shoe-qeeker-sneaker","price":250,"exclusive":false},{"key":"cosmetic:shoe-neon-sneaker","price":250,"exclusive":false},{"key":"cosmetic:shoe-winterstiefel","price":450,"exclusive":false},{"key":"cosmetic:shoe-frost-stiefel","price":450,"exclusive":false},{"key":"cosmetic:shoe-kampfstiefel","price":450,"exclusive":false},{"key":"cosmetic:cabin-sweater","price":450,"exclusive":false},{"key":"cosmetic:cranberry-sweater","price":450,"exclusive":false},{"key":"cosmetic:evergreen-sweater","price":450,"exclusive":false},{"key":"cosmetic:fjord-sweater","price":450,"exclusive":false},{"key":"cosmetic:qeeker-sweater","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-cyan","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-pink","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-gold","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-rot","price":450,"exclusive":false},{"key":"cosmetic:shield-ritterschild","price":450,"exclusive":false},{"key":"cosmetic:shield-kreuzritter","price":450,"exclusive":false},{"key":"cosmetic:shield-donnerschild","price":800,"exclusive":false},{"key":"cosmetic:shield-frostschild","price":800,"exclusive":false},{"key":"cosmetic:shield-glutschild","price":800,"exclusive":false},{"key":"cosmetic:shield-qeeker-schild","price":800,"exclusive":false},{"key":"cosmetic:overlay-neon-pink","price":800,"exclusive":false},{"key":"cosmetic:overlay-ocean","price":800,"exclusive":false},{"key":"cosmetic:overlay-sunset","price":800,"exclusive":false},{"key":"cosmetic:overlay-aurora","price":800,"exclusive":false},{"key":"cosmetic:overlay-toxic","price":800,"exclusive":false},{"key":"cosmetic:overlay-lava","price":800,"exclusive":false},{"key":"cosmetic:overlay-void","price":800,"exclusive":false},{"key":"cosmetic:overlay-sakura","price":800,"exclusive":false},{"key":"cosmetic:overlay-frost","price":800,"exclusive":false},{"key":"cosmetic:overlay-gold","price":800,"exclusive":false},{"key":"cosmetic:overlay-rainbow","price":800,"exclusive":false},{"key":"cosmetic:overlay-galaxy","price":800,"exclusive":false},{"key":"cosmetic:overlay-daylight","price":800,"exclusive":false},{"key":"cosmetic:overlay-moonlight","price":800,"exclusive":false},{"key":"cosmetic:overlay-qeeker","price":800,"exclusive":false},{"key":"cosmetic:aura-first-snow","price":450,"exclusive":false},{"key":"cosmetic:aura-ice-butterflies","price":800,"exclusive":false},{"key":"cosmetic:aura-gold-butterflies","price":800,"exclusive":false},{"key":"cosmetic:aura-pink-butterflies","price":800,"exclusive":false},{"key":"cosmetic:aura-abyss-pearls","price":800,"exclusive":false},{"key":"cosmetic:aura-void-pearls","price":800,"exclusive":false},{"key":"cosmetic:aura-twins","price":800,"exclusive":false},{"key":"cosmetic:aura-binary-stars","price":800,"exclusive":false},{"key":"cosmetic:aura-blaze-rods","price":800,"exclusive":false},{"key":"cosmetic:aura-blue-chip","price":800,"exclusive":false},{"key":"cosmetic:aura-red-chip","price":800,"exclusive":false},{"key":"cosmetic:aura-bucks","price":800,"exclusive":false},{"key":"cosmetic:aura-bubblegum-bucks","price":800,"exclusive":false},{"key":"cosmetic:aura-hearts","price":450,"exclusive":false},{"key":"cosmetic:aura-notes","price":450,"exclusive":false},{"key":"cosmetic:aura-autumn","price":450,"exclusive":false},{"key":"cosmetic:aura-sakura","price":450,"exclusive":false},{"key":"cosmetic:aura-storm","price":800,"exclusive":false},{"key":"cosmetic:aura-gems","price":800,"exclusive":false},{"key":"cosmetic:aura-runes","price":800,"exclusive":false},{"key":"cosmetic:aura-fireflies","price":250,"exclusive":false},{"key":"cosmetic:aura-qeeker","price":800,"exclusive":false},{"key":"cosmetic:aura-moon","price":800,"exclusive":false},{"key":"emote:wave","price":0,"exclusive":false},{"key":"emote:clap","price":0,"exclusive":false},{"key":"emote:point","price":0,"exclusive":false},{"key":"emote:salute","price":0,"exclusive":false},{"key":"emote:tpose","price":0,"exclusive":false},{"key":"emote:facepalm","price":200,"exclusive":false},{"key":"emote:dab","price":250,"exclusive":false},{"key":"emote:floss","price":450,"exclusive":false},{"key":"emote:disco","price":450,"exclusive":false},{"key":"emote:headbang","price":300,"exclusive":false},{"key":"emote:zombie","price":250,"exclusive":false},{"key":"emote:sit","price":200,"exclusive":false},{"key":"emote:bow","price":200,"exclusive":false},{"key":"emote:cheer","price":350,"exclusive":false},{"key":"emote:shrug","price":200,"exclusive":false},{"key":"emote:robot","price":400,"exclusive":false},{"key":"emote:hype","price":300,"exclusive":false},{"key":"emote:running-man","price":450,"exclusive":false},{"key":"emote:victory","price":600,"exclusive":false},{"key":"emote:penguin","price":400,"exclusive":false},{"key":"emote:ymca","price":350,"exclusive":false},{"key":"emote:kung-fu","price":450,"exclusive":false},{"key":"emote:xmas-samba","price":600,"exclusive":false},{"key":"emote:scuba","price":450,"exclusive":false},{"key":"emote:shuffle","price":600,"exclusive":false},{"key":"emote:hand-dance","price":450,"exclusive":false},{"key":"emote:aura-flow","price":600,"exclusive":false},{"key":"emote:arm-wave","price":450,"exclusive":false},{"key":"emote:turbo","price":600,"exclusive":false},{"key":"emote:six-seven","price":600,"exclusive":false},{"key":"emote:criss-cross","price":600,"exclusive":false},{"key":"emote:samba-whisk","price":850,"exclusive":false},{"key":"emote:jumpstyle","price":450,"exclusive":false},{"key":"emote:hip-groove","price":600,"exclusive":false},{"key":"emote:beach-party","price":850,"exclusive":false},{"key":"emote:shush","price":450,"exclusive":false},{"key":"emote:zen","price":850,"exclusive":false},{"key":"emote:ghost-glide","price":850,"exclusive":false},{"key":"emote:smooth-flow","price":600,"exclusive":false},{"key":"emote:head-nod","price":300,"exclusive":false},{"key":"emote:lone-penguin","price":600,"exclusive":false},{"key":"emote:catwalk","price":450,"exclusive":false},{"key":"emote:headspin","price":850,"exclusive":false},{"key":"emote:salto","price":450,"exclusive":false}],"bundles":[{"id":"set-qeeker","items":["cosmetic:qeeker-mech-wings","cosmetic:qeeker-crown","cosmetic:qeeker-sword","cosmetic:pet-qeeker-drone","cosmetic:shoe-qeeker-sneaker","cosmetic:aura-qeeker"],"price":3200,"fullPrice":4250},{"id":"set-himmel","items":["cosmetic:angel-wings","cosmetic:gold-halo","cosmetic:magic-wand","cosmetic:gold-rune-circle","cosmetic:aura-binary-stars"],"price":2500,"fullPrice":3300},{"id":"set-inferno","items":["cosmetic:demon-wings","cosmetic:devil-horns","cosmetic:ember-sword","cosmetic:pet-mini-dragon","cosmetic:blood-rune-circle"],"price":2750,"fullPrice":3650},{"id":"set-froststurm","items":["cosmetic:frost-dragon-wings","cosmetic:frost-sword","cosmetic:pet-frost-mini-dragon","cosmetic:snowstorm-halo","cosmetic:shoe-frost-stiefel","cosmetic:aura-first-snow"],"price":3100,"fullPrice":4100},{"id":"set-void","items":["cosmetic:void-dragon-wings","cosmetic:void-crown","cosmetic:void-sword","cosmetic:pet-void-mini-dragon","cosmetic:aura-void-pearls"],"price":3000,"fullPrice":4000},{"id":"set-winterzauber","items":["cosmetic:pet-orange-cat-buddy","cosmetic:cranberry-beanie","cosmetic:shoe-winterstiefel","cosmetic:cranberry-sweater"],"price":1200,"fullPrice":1600},{"id":"set-galaxie","items":["cosmetic:galaxy-wings","cosmetic:saturn-hat","cosmetic:overlay-galaxy","cosmetic:aura-moon"],"price":2400,"fullPrice":3200},{"id":"set-wolkenreich","items":["cosmetic:daylight-wings","cosmetic:cloud-hat","cosmetic:overlay-daylight"],"price":1550,"fullPrice":2050},{"id":"set-weihnachten","items":["cosmetic:santa-hat","cosmetic:gift-sack","cosmetic:candy-cane","cosmetic:pet-snowman"],"price":1600,"fullPrice":2150},{"id":"set-samurai","items":["cosmetic:katana","cosmetic:kabuto","cosmetic:oni-mask"],"price":1550,"fullPrice":2050},{"id":"set-party","items":["cosmetic:headphones","cosmetic:boombox","cosmetic:dance-floor","cosmetic:shoe-neon-sneaker"],"price":1700,"fullPrice":2300}]};
const TEBEX_PACKAGES = {"7893120":{"coins":500},"7893122":{"coins":1100},"7893124":{"coins":2400},"7893126":{"coins":5000},"7893128":{"coins":11000},"7893129":{"coins":1000,"items":["cape:qeeker"]}};
// Admins: diese Minecraft-Accounts dürfen Coins geben/abziehen und Items verschenken (zusätzlich Variable ADMIN_UUIDS)
const ADMINS = ["6ff570e199e24eeeb81776ea711420b0"];
const CATALOG = {"items":[{"key":"cape:qeeker-white","name":"qeeker White","type":"cape","exclusive":false},{"key":"cape:qeeker","name":"qeeker","type":"cape","exclusive":false},{"key":"cape:qeeker-thunder","name":"qeeker Thunder","type":"cape","exclusive":false},{"key":"cape:qeeker-galaxy","name":"qeeker Galaxy","type":"cape","exclusive":false},{"key":"cape:qeeker-gold","name":"qeeker Gold","type":"cape","exclusive":false},{"key":"cape:logo-black","name":"Logo Schwarz","type":"cape","exclusive":false},{"key":"cape:logo-white","name":"Logo Weiß","type":"cape","exclusive":false},{"key":"cape:logo-gold","name":"Logo Gold","type":"cape","exclusive":false},{"key":"cape:logo-yellow","name":"Logo Gelb","type":"cape","exclusive":false},{"key":"cape:logo-purple","name":"Logo Lila","type":"cape","exclusive":false},{"key":"cape:logo-ice","name":"Logo Eis","type":"cape","exclusive":false},{"key":"cape:logo-red","name":"Logo Rot","type":"cape","exclusive":false},{"key":"cape:purpleblud","name":"PurpleBlud","type":"cape","exclusive":true},{"key":"cape:thundersmp","name":"ThunderSMP","type":"cape","exclusive":true},{"key":"cape:team-staff","name":"Staff","type":"cape","exclusive":true},{"key":"cape:winter","name":"Winter","type":"cape","exclusive":false},{"key":"cape:xmas","name":"Weihnachten","type":"cape","exclusive":false},{"key":"cape:sakura","name":"Sakura","type":"cape","exclusive":false},{"key":"cape:aurora","name":"Aurora","type":"cape","exclusive":false},{"key":"cape:lava","name":"Lava","type":"cape","exclusive":false},{"key":"cape:marble","name":"Marmor","type":"cape","exclusive":false},{"key":"cape:carbon","name":"Carbon","type":"cape","exclusive":false},{"key":"cape:neon","name":"Neon","type":"cape","exclusive":false},{"key":"cape:sunset","name":"Sunset","type":"cape","exclusive":false},{"key":"cape:thunder","name":"Thunder","type":"cape","exclusive":false},{"key":"cape:ember","name":"Ember","type":"cape","exclusive":false},{"key":"cape:ocean","name":"Ocean","type":"cape","exclusive":false},{"key":"cape:mint","name":"Mint","type":"cape","exclusive":false},{"key":"cape:anim-qeeker","name":"qeeker Pulse","type":"cape","exclusive":false},{"key":"cape:anim-storm","name":"Gewitter","type":"cape","exclusive":false},{"key":"cape:anim-galaxy","name":"Galaxy Drift","type":"cape","exclusive":false},{"key":"cape:anim-snow","name":"Schneegestöber","type":"cape","exclusive":false},{"key":"cape:anim-rainbow","name":"Regenbogen","type":"cape","exclusive":false},{"key":"cape:anim-neon","name":"Neon Lauflicht","type":"cape","exclusive":false},{"key":"cape:anim-lava","name":"Lavastrom","type":"cape","exclusive":false},{"key":"cape:anim-aurora","name":"Polarlicht","type":"cape","exclusive":false},{"key":"cosmetic:angel-wings","name":"Engelsflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:fallen-wings","name":"Gefallener Engel","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-angel-wings","name":"Frostengel","type":"cosmetic","exclusive":false},{"key":"cosmetic:phoenix-wings","name":"Phönixflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:galaxy-wings","name":"Galaxieflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:sunset-wings","name":"Abendrotflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:daylight-wings","name":"Himmelblaue Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:demon-wings","name":"Drachenflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-dragon-wings","name":"Void-Drache","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-dragon-wings","name":"Frostdrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:thunder-dragon-wings","name":"Donnerdrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:ember-dragon-wings","name":"Glutdrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:monarch-wings","name":"Monarchfalter","type":"cosmetic","exclusive":false},{"key":"cosmetic:azure-wings","name":"Azurfalter","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-butterfly","name":"qeeker Falter","type":"cosmetic","exclusive":false},{"key":"cosmetic:sakura-wings","name":"Sakura-Falter","type":"cosmetic","exclusive":false},{"key":"cosmetic:mech-wings","name":"Mech-Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:red-mech-wings","name":"Rote Mech-Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:gold-mech-wings","name":"Gold-Mech-Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-mech-wings","name":"qeeker Mech","type":"cosmetic","exclusive":false},{"key":"cosmetic:crystal-wings","name":"Kristallflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:ice-crystal-wings","name":"Eiskristall-Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:emerald-crystal-wings","name":"Smaragd-Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:ruby-crystal-wings","name":"Rubin-Flügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:fairy-wings","name":"Feenflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:rose-fairy-wings","name":"Rosenfee","type":"cosmetic","exclusive":false},{"key":"cosmetic:emerald-fairy-wings","name":"Waldfee","type":"cosmetic","exclusive":false},{"key":"cosmetic:royal-crown","name":"Königskrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:diamond-crown","name":"Diamantkrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-crown","name":"Void-Krone","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-crown","name":"qeeker Krone","type":"cosmetic","exclusive":false},{"key":"cosmetic:cat-ears","name":"Katzenohren","type":"cosmetic","exclusive":false},{"key":"cosmetic:white-cat-ears","name":"Weiße Katzenohren","type":"cosmetic","exclusive":false},{"key":"cosmetic:fox-ears","name":"Fuchsohren","type":"cosmetic","exclusive":false},{"key":"cosmetic:propeller-cap","name":"Propellermütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:gold-halo","name":"Heiligenschein","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-halo","name":"Void-Heiligenschein","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-halo","name":"Frost-Heiligenschein","type":"cosmetic","exclusive":false},{"key":"cosmetic:devil-horns","name":"Teufelshörner","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-horns","name":"Void-Hörner","type":"cosmetic","exclusive":false},{"key":"cosmetic:fox-tail","name":"Fuchsschweif","type":"cosmetic","exclusive":false},{"key":"cosmetic:arctic-tail","name":"Polarfuchs-Schweif","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-tail","name":"Void-Schweif","type":"cosmetic","exclusive":false},{"key":"cosmetic:dragon-tail","name":"Drachenschwanz","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-dragon-tail","name":"Frostdrachen-Schwanz","type":"cosmetic","exclusive":false},{"key":"cosmetic:katana","name":"Katana","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-katana","name":"qeeker Katana","type":"cosmetic","exclusive":false},{"key":"cosmetic:jetpack","name":"Jetpack","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-jetpack","name":"Frost-Jetpack","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-jetpack","name":"qeeker Jetpack","type":"cosmetic","exclusive":false},{"key":"cosmetic:pixel-shades","name":"Deal-With-It-Brille","type":"cosmetic","exclusive":false},{"key":"cosmetic:gold-shades","name":"Gold-Brille","type":"cosmetic","exclusive":false},{"key":"cosmetic:cyber-visor","name":"Cyber-Visier","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-visor","name":"qeeker Visier","type":"cosmetic","exclusive":false},{"key":"cosmetic:red-visor","name":"Rotes Visier","type":"cosmetic","exclusive":false},{"key":"cosmetic:gentleman","name":"Gentleman","type":"cosmetic","exclusive":false},{"key":"cosmetic:ninja-mask","name":"Ninja-Maske","type":"cosmetic","exclusive":false},{"key":"cosmetic:clown-nose","name":"Clownsnase","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-sword","name":"Frostschwert","type":"cosmetic","exclusive":false},{"key":"cosmetic:ember-sword","name":"Glutklinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-sword","name":"Void-Klinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-sword","name":"qeeker Klinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:magic-wand","name":"Zauberstab","type":"cosmetic","exclusive":false},{"key":"cosmetic:lollipop","name":"Riesenlolli","type":"cosmetic","exclusive":false},{"key":"cosmetic:thunder-hammer","name":"Donnerhammer","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-mini-dragon","name":"Mini-Drache","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-mini-dragon","name":"Mini-Drache (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-frost-mini-dragon","name":"Mini-Frostdrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-frost-mini-dragon","name":"Mini-Frostdrache (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-void-mini-dragon","name":"Mini-Void-Drache","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-void-mini-dragon","name":"Mini-Void-Drache (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-ghost","name":"Geistchen","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-ghost","name":"Geistchen (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-pink-ghost","name":"Rosa Geistchen","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-pink-ghost","name":"Rosa Geistchen (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-bee","name":"Biene","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-bee","name":"Biene (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-slime","name":"Schleimi","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-slime","name":"Schleimi (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-magma-slime","name":"Magma-Schleimi","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-magma-slime","name":"Magma-Schleimi (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-qeeker-drone","name":"qeeker Drohne","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-qeeker-drone","name":"qeeker Drohne (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-cyber-drone","name":"Cyber-Drohne","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-cyber-drone","name":"Cyber-Drohne (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-fox-buddy","name":"Mini-Fuchs","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-fox-buddy","name":"Mini-Fuchs (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-arctic-fox-buddy","name":"Mini-Polarfuchs","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-arctic-fox-buddy","name":"Mini-Polarfuchs (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-cat-buddy","name":"Katze","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-cat-buddy","name":"Katze (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-orange-cat-buddy","name":"Orange Katze","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-orange-cat-buddy","name":"Orange Katze (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-axolotl","name":"Axolotl","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-axolotl","name":"Axolotl (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-blue-axolotl","name":"Blauer Axolotl","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-blue-axolotl","name":"Blauer Axolotl (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-mini-qeeker","name":"Mini-qeeker","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-mini-qeeker","name":"Mini-qeeker (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:cloud-hat","name":"Wölkchen","type":"cosmetic","exclusive":false},{"key":"cosmetic:storm-cloud-hat","name":"Gewitterwolke","type":"cosmetic","exclusive":false},{"key":"cosmetic:rain-cloud-hat","name":"Regenwolke","type":"cosmetic","exclusive":false},{"key":"cosmetic:sunset-cloud-hat","name":"Abendrotwolke","type":"cosmetic","exclusive":false},{"key":"cosmetic:saturn-hat","name":"Ringplanet","type":"cosmetic","exclusive":false},{"key":"cosmetic:ice-planet-hat","name":"Eisplanet","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-cat","name":"Katze (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-orange-cat","name":"Orange Katze (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-fox","name":"Fuchs (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-arctic-fox","name":"Polarfuchs (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-mini-dragon","name":"Mini-Drache (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-axolotl","name":"Axolotl (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-slime","name":"Schleimi (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:knight-helm","name":"Ritterhelm","type":"cosmetic","exclusive":false},{"key":"cosmetic:gold-knight-helm","name":"Goldener Ritterhelm","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-knight-helm","name":"Schattenritter","type":"cosmetic","exclusive":false},{"key":"cosmetic:kabuto","name":"Samuraihelm","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-kabuto","name":"qeeker Samuraihelm","type":"cosmetic","exclusive":false},{"key":"cosmetic:headphones","name":"Beat-Kopfhörer","type":"cosmetic","exclusive":false},{"key":"cosmetic:pink-headphones","name":"Beat-Kopfhörer Pink","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-headphones","name":"qeeker Kopfhörer","type":"cosmetic","exclusive":false},{"key":"cosmetic:bunny-ears","name":"Hasenohren","type":"cosmetic","exclusive":false},{"key":"cosmetic:dark-bunny-ears","name":"Schwarze Hasenohren","type":"cosmetic","exclusive":false},{"key":"cosmetic:flame-crown","name":"Flammenkrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:soul-crown","name":"Seelenflammen-Krone","type":"cosmetic","exclusive":false},{"key":"cosmetic:witch-hat","name":"Hexenhut","type":"cosmetic","exclusive":false},{"key":"cosmetic:top-hat","name":"Zylinder","type":"cosmetic","exclusive":false},{"key":"cosmetic:santa-hat","name":"Weihnachtsmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-santa-hat","name":"qeeker Weihnachtsmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:light-antlers","name":"Lichter-Geweih","type":"cosmetic","exclusive":false},{"key":"cosmetic:oni-mask","name":"Oni-Maske","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-oni-mask","name":"Frost-Oni","type":"cosmetic","exclusive":false},{"key":"cosmetic:gas-mask","name":"Gasmaske","type":"cosmetic","exclusive":false},{"key":"cosmetic:backpack","name":"Abenteuer-Rucksack","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-backpack","name":"qeeker Rucksack","type":"cosmetic","exclusive":false},{"key":"cosmetic:guitar","name":"E-Gitarre","type":"cosmetic","exclusive":false},{"key":"cosmetic:neon-guitar","name":"Neon-Gitarre","type":"cosmetic","exclusive":false},{"key":"cosmetic:balloons","name":"Luftballons","type":"cosmetic","exclusive":false},{"key":"cosmetic:heart-balloons","name":"Herzballons","type":"cosmetic","exclusive":false},{"key":"cosmetic:boombox","name":"Boombox","type":"cosmetic","exclusive":false},{"key":"cosmetic:gift-sack","name":"Geschenkesack","type":"cosmetic","exclusive":false},{"key":"cosmetic:soul-scythe","name":"Seelensense","type":"cosmetic","exclusive":false},{"key":"cosmetic:gold-scythe","name":"Goldsense","type":"cosmetic","exclusive":false},{"key":"cosmetic:sea-trident","name":"Meeresdreizack","type":"cosmetic","exclusive":false},{"key":"cosmetic:candy-cane","name":"Zuckerstange","type":"cosmetic","exclusive":false},{"key":"cosmetic:neon-blade","name":"Neonklinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:red-neon-blade","name":"Rote Neonklinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-rocket","name":"Raketenschuhe","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-qeeker-rocket","name":"qeeker Raketenschuhe","type":"cosmetic","exclusive":false},{"key":"cosmetic:dance-floor","name":"Tanzfläche","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-snowman","name":"Mini-Schneemann","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-snowman","name":"Mini-Schneemann (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-penguin","name":"Pinguin","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-penguin","name":"Pinguin (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-penguin","name":"Pinguin (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:sky-dragon","name":"Himmelsdrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:jade-dragon","name":"Jadedrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-dragon","name":"Eisdrache","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-dragon","name":"Void-Drache","type":"cosmetic","exclusive":false},{"key":"cosmetic:seraph-wings","name":"Seraph","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-seraph-wings","name":"Void-Seraph","type":"cosmetic","exclusive":false},{"key":"cosmetic:ember-seraph-wings","name":"Glut-Seraph","type":"cosmetic","exclusive":false},{"key":"cosmetic:nine-tails","name":"Neunschwanz","type":"cosmetic","exclusive":false},{"key":"cosmetic:spirit-nine-tails","name":"Geister-Neunschwanz","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-nine-tails","name":"Void-Neunschwanz","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-koi","name":"Koi-Schwarm","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-gold-koi","name":"Goldkoi-Schwarm","type":"cosmetic","exclusive":false},{"key":"cosmetic:black-hole","name":"Schwarzes Loch","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-black-hole","name":"Void-Singularität","type":"cosmetic","exclusive":false},{"key":"cosmetic:blade-wings","name":"Klingenflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:ember-blade-wings","name":"Glut-Klingenflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-blade-wings","name":"Void-Klingenflügel","type":"cosmetic","exclusive":false},{"key":"cosmetic:shard-crown","name":"Splitterkrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-shard-crown","name":"Void-Splitterkrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-shard-crown","name":"Eissplitterkrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:ruby-shard-crown","name":"Rubinsplitterkrone","type":"cosmetic","exclusive":false},{"key":"cosmetic:shark-hood","name":"Hai-Kapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:pink-shark-hood","name":"Rosa Hai-Kapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:frog-hood","name":"Frosch-Kapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:dino-hood","name":"Dino-Kapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:axolotl-hood","name":"Axolotl-Kapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:shadow-hood","name":"Schattenkapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:blood-hood","name":"Blutkapuze","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-capybara","name":"Capybara","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-capybara","name":"Capybara (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-duck","name":"Ente","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-duck","name":"Ente (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:pet-sir-duck","name":"Sir Ente","type":"cosmetic","exclusive":false},{"key":"cosmetic:buddy-sir-duck","name":"Sir Ente (Buddy)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-capybara","name":"Capybara (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:head-duck","name":"Ente (Kopf)","type":"cosmetic","exclusive":false},{"key":"cosmetic:rune-circle","name":"Runenkreis","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-rune-circle","name":"Frost-Runenkreis","type":"cosmetic","exclusive":false},{"key":"cosmetic:gold-rune-circle","name":"Gold-Runenkreis","type":"cosmetic","exclusive":false},{"key":"cosmetic:blood-rune-circle","name":"Blut-Runenkreis","type":"cosmetic","exclusive":false},{"key":"cosmetic:orbit-crystals","name":"Kristall-Orbit","type":"cosmetic","exclusive":false},{"key":"cosmetic:void-crystals","name":"Void-Kristalle","type":"cosmetic","exclusive":false},{"key":"cosmetic:frost-crystals","name":"Eiskristalle","type":"cosmetic","exclusive":false},{"key":"cosmetic:sword-orbit","name":"Schwerterkreis","type":"cosmetic","exclusive":false},{"key":"cosmetic:ember-sword-orbit","name":"Glut-Schwerterkreis","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-logo-float","name":"Schwebendes qeeker-Logo","type":"cosmetic","exclusive":false},{"key":"cosmetic:cabin-beanie","name":"Hütten-Mütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:cabin-earflap","name":"Hütten-Ohrenmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:cranberry-beanie","name":"Preiselbeer-Mütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:cranberry-earflap","name":"Preiselbeer-Ohrenmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:evergreen-beanie","name":"Tannen-Mütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:evergreen-earflap","name":"Tannen-Ohrenmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:fjord-beanie","name":"Fjord-Mütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:fjord-earflap","name":"Fjord-Ohrenmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-beanie","name":"qeeker-Mütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-earflap","name":"qeeker-Ohrenmütze","type":"cosmetic","exclusive":false},{"key":"cosmetic:malachit-horns","name":"Malachit-Hörner","type":"cosmetic","exclusive":false},{"key":"cosmetic:rhodonit-horns","name":"Rhodonit-Hörner","type":"cosmetic","exclusive":false},{"key":"cosmetic:tansanit-horns","name":"Tansanit-Hörner","type":"cosmetic","exclusive":false},{"key":"cosmetic:saphir-horns","name":"Saphir-Hörner","type":"cosmetic","exclusive":false},{"key":"cosmetic:snowstorm-halo","name":"Schneesturm-Halo","type":"cosmetic","exclusive":false},{"key":"cosmetic:bandana-rot","name":"Bandana Rot","type":"cosmetic","exclusive":false},{"key":"cosmetic:neck-bandana-rot","name":"Halstuch Rot","type":"cosmetic","exclusive":false},{"key":"cosmetic:bandana-blau","name":"Bandana Blau","type":"cosmetic","exclusive":false},{"key":"cosmetic:neck-bandana-blau","name":"Halstuch Blau","type":"cosmetic","exclusive":false},{"key":"cosmetic:bandana-schwarz","name":"Bandana Schwarz","type":"cosmetic","exclusive":false},{"key":"cosmetic:neck-bandana-schwarz","name":"Halstuch Schwarz","type":"cosmetic","exclusive":false},{"key":"cosmetic:bandana-grün","name":"Bandana Grün","type":"cosmetic","exclusive":false},{"key":"cosmetic:neck-bandana-grün","name":"Halstuch Grün","type":"cosmetic","exclusive":false},{"key":"cosmetic:bandana-qeeker","name":"Bandana qeeker","type":"cosmetic","exclusive":false},{"key":"cosmetic:neck-bandana-qeeker","name":"Halstuch qeeker","type":"cosmetic","exclusive":false},{"key":"cosmetic:bandana-lila","name":"Bandana Lila","type":"cosmetic","exclusive":false},{"key":"cosmetic:neck-bandana-lila","name":"Halstuch Lila","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-sneaker","name":"Sneaker","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-sneaker-blau","name":"Sneaker Blau","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-qeeker-sneaker","name":"qeeker Sneaker","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-neon-sneaker","name":"Neon Sneaker","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-winterstiefel","name":"Winterstiefel","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-frost-stiefel","name":"Frost-Stiefel","type":"cosmetic","exclusive":false},{"key":"cosmetic:shoe-kampfstiefel","name":"Kampfstiefel","type":"cosmetic","exclusive":false},{"key":"cosmetic:cabin-sweater","name":"Hütten-Pullover","type":"cosmetic","exclusive":false},{"key":"cosmetic:cranberry-sweater","name":"Preiselbeer-Pullover","type":"cosmetic","exclusive":false},{"key":"cosmetic:evergreen-sweater","name":"Tannen-Pullover","type":"cosmetic","exclusive":false},{"key":"cosmetic:fjord-sweater","name":"Fjord-Pullover","type":"cosmetic","exclusive":false},{"key":"cosmetic:qeeker-sweater","name":"qeeker-Pullover","type":"cosmetic","exclusive":false},{"key":"cosmetic:neon-suit-cyan","name":"Neon-Anzug Cyan","type":"cosmetic","exclusive":false},{"key":"cosmetic:neon-suit-pink","name":"Neon-Anzug Pink","type":"cosmetic","exclusive":false},{"key":"cosmetic:neon-suit-gold","name":"Neon-Anzug Gold","type":"cosmetic","exclusive":false},{"key":"cosmetic:neon-suit-rot","name":"Neon-Anzug Rot","type":"cosmetic","exclusive":false},{"key":"cosmetic:shield-ritterschild","name":"Ritterschild","type":"cosmetic","exclusive":false},{"key":"cosmetic:shield-kreuzritter","name":"Kreuzritter","type":"cosmetic","exclusive":false},{"key":"cosmetic:shield-donnerschild","name":"Donnerschild","type":"cosmetic","exclusive":false},{"key":"cosmetic:shield-frostschild","name":"Frostschild","type":"cosmetic","exclusive":false},{"key":"cosmetic:shield-glutschild","name":"Glutschild","type":"cosmetic","exclusive":false},{"key":"cosmetic:shield-qeeker-schild","name":"qeeker Schild","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-neon-pink","name":"Neon-Pink","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-ocean","name":"Ozean","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-sunset","name":"Sonnenuntergang","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-aurora","name":"Polarlicht","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-toxic","name":"Toxisch","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-lava","name":"Lava","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-void","name":"Void","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-sakura","name":"Sakura","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-frost","name":"Frost","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-gold","name":"Gold","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-rainbow","name":"Regenbogen","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-galaxy","name":"Galaxie","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-daylight","name":"Himmelblau","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-moonlight","name":"Mondlicht","type":"cosmetic","exclusive":false},{"key":"cosmetic:overlay-qeeker","name":"qeeker","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-first-snow","name":"Erster Schnee","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-ice-butterflies","name":"Eis-Schmetterlinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-gold-butterflies","name":"Gold-Schmetterlinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-pink-butterflies","name":"Rosa Schmetterlinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-abyss-pearls","name":"Abgrund-Perlen","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-void-pearls","name":"Void-Perlen","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-twins","name":"Polarlicht-Zwillinge","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-binary-stars","name":"Doppelsterne","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-blaze-rods","name":"Lohenruten","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-blue-chip","name":"Blue Chip","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-red-chip","name":"Red Chip","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-bucks","name":"Geldregen","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-bubblegum-bucks","name":"Kaugummi-Geld","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-hearts","name":"Herzschlag","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-notes","name":"Ohrwurm","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-autumn","name":"Herbstwind","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-sakura","name":"Sakura-Sturm","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-storm","name":"Gewitter","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-gems","name":"Juwelen","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-runes","name":"Runenkreis-Aura","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-fireflies","name":"Glühwürmchen","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-qeeker","name":"qeeker Blitze","type":"cosmetic","exclusive":false},{"key":"cosmetic:aura-moon","name":"Mond und Sterne","type":"cosmetic","exclusive":false},{"key":"emote:wave","name":"Winken","type":"emote","exclusive":false},{"key":"emote:clap","name":"Klatschen","type":"emote","exclusive":false},{"key":"emote:point","name":"Zeigen","type":"emote","exclusive":false},{"key":"emote:salute","name":"Salutieren","type":"emote","exclusive":false},{"key":"emote:tpose","name":"T-Pose","type":"emote","exclusive":false},{"key":"emote:facepalm","name":"Facepalm","type":"emote","exclusive":false},{"key":"emote:dab","name":"Dab","type":"emote","exclusive":false},{"key":"emote:floss","name":"Floss","type":"emote","exclusive":false},{"key":"emote:disco","name":"Disco","type":"emote","exclusive":false},{"key":"emote:headbang","name":"Headbang","type":"emote","exclusive":false},{"key":"emote:zombie","name":"Zombie","type":"emote","exclusive":false},{"key":"emote:sit","name":"Hinsetzen","type":"emote","exclusive":false},{"key":"emote:bow","name":"Verbeugen","type":"emote","exclusive":false},{"key":"emote:cheer","name":"Jubeln","type":"emote","exclusive":false},{"key":"emote:shrug","name":"Schulterzucken","type":"emote","exclusive":false},{"key":"emote:robot","name":"Roboter","type":"emote","exclusive":false},{"key":"emote:hype","name":"Hype","type":"emote","exclusive":false},{"key":"emote:running-man","name":"Running Man","type":"emote","exclusive":false},{"key":"emote:victory","name":"Siegerpose","type":"emote","exclusive":false},{"key":"emote:penguin","name":"Pinguin-Tanz","type":"emote","exclusive":false},{"key":"emote:ymca","name":"Arme hoch","type":"emote","exclusive":false},{"key":"emote:kung-fu","name":"Kampfkunst","type":"emote","exclusive":false},{"key":"emote:xmas-samba","name":"Weihnachts-Samba","type":"emote","exclusive":false},{"key":"emote:scuba","name":"Tauchgang","type":"emote","exclusive":false},{"key":"emote:shuffle","name":"Party-Shuffle","type":"emote","exclusive":false},{"key":"emote:hand-dance","name":"Handtanz","type":"emote","exclusive":false},{"key":"emote:aura-flow","name":"Aura","type":"emote","exclusive":false},{"key":"emote:arm-wave","name":"Welle","type":"emote","exclusive":false},{"key":"emote:turbo","name":"Turbo-Tanz","type":"emote","exclusive":false},{"key":"emote:six-seven","name":"Sechs-Sieben","type":"emote","exclusive":false},{"key":"emote:criss-cross","name":"Rattentanz","type":"emote","exclusive":false},{"key":"emote:samba-whisk","name":"Samba-Whisk","type":"emote","exclusive":false},{"key":"emote:jumpstyle","name":"Jumpstyle","type":"emote","exclusive":false},{"key":"emote:hip-groove","name":"Hüft-Groove","type":"emote","exclusive":false},{"key":"emote:beach-party","name":"Strandparty","type":"emote","exclusive":false},{"key":"emote:shush","name":"Pssst!","type":"emote","exclusive":false},{"key":"emote:zen","name":"Zen-Jubel","type":"emote","exclusive":false},{"key":"emote:ghost-glide","name":"Geister-Gleiten","type":"emote","exclusive":false},{"key":"emote:smooth-flow","name":"Smooth Flow","type":"emote","exclusive":false},{"key":"emote:head-nod","name":"Kopfnicker","type":"emote","exclusive":false},{"key":"emote:lone-penguin","name":"Einsamer Pinguin","type":"emote","exclusive":false},{"key":"emote:catwalk","name":"Laufsteg","type":"emote","exclusive":false},{"key":"emote:headspin","name":"Headspin","type":"emote","exclusive":false},{"key":"emote:salto","name":"Salto","type":"emote","exclusive":false}],"bundles":[{"id":"set-qeeker","name":"qeeker Set"},{"id":"set-himmel","name":"Himmel Set"},{"id":"set-inferno","name":"Inferno Set"},{"id":"set-froststurm","name":"Froststurm Set"},{"id":"set-void","name":"Void Set"},{"id":"set-winterzauber","name":"Winterzauber Set"},{"id":"set-galaxie","name":"Galaxie Set"},{"id":"set-wolkenreich","name":"Wolkenreich Set"},{"id":"set-weihnachten","name":"Weihnachten Set"},{"id":"set-samurai","name":"Samurai Set"},{"id":"set-party","name":"Party Set"}]};   // Namen der Capes/Cosmetics/Sets für das Owner-Menü
const PANEL = "<!doctype html>\n<html lang=\"de\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n<title>Qeekers Owner-Menü</title>\n<style>\n  :root { color-scheme: dark; --gold:#ffd228; --bg:#0d0d10; --panel:#17171d; --line:rgba(255,255,255,.1); --muted:#9a9aa6; --red:#e0304a; --green:#3ad06b; }\n  * { box-sizing: border-box; }\n  body { margin:0; background:radial-gradient(130% 90% at 50% -10%,#1b1430,#0d0d10); color:#eee; font:15px/1.5 system-ui,\"Segoe UI\",sans-serif; min-height:100vh; }\n  h1,h2,h3 { margin:0; }\n  .wrap { max-width:860px; margin:0 auto; padding:20px 16px 60px; }\n  .q { font-weight:800; background:linear-gradient(90deg,var(--gold),#ff8a3d); -webkit-background-clip:text; background-clip:text; color:transparent; }\n  .card { background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:18px; margin-bottom:16px; }\n  .hint { color:var(--muted); font-size:13px; margin:4px 0 12px; }\n  .step { display:inline-block; width:22px; height:22px; line-height:22px; text-align:center; border-radius:50%; background:var(--gold); color:#111; font-weight:700; font-size:13px; margin-right:7px; }\n  input, select, textarea { width:100%; background:#0f0f14; border:1px solid var(--line); color:#fff; border-radius:10px; padding:11px 12px; font:inherit; outline:none; }\n  input:focus, select:focus, textarea:focus { border-color:var(--gold); }\n  textarea { resize:vertical; min-height:72px; }\n  label { display:block; font-size:13px; color:var(--muted); margin:10px 0 5px; }\n  button { cursor:pointer; border:0; border-radius:10px; padding:11px 15px; font:inherit; font-weight:600; background:#26262e; color:#fff; transition:filter .15s, transform .05s; }\n  button:hover { filter:brightness(1.15); }\n  button:active { transform:translateY(1px); }\n  button:disabled { opacity:.5; cursor:not-allowed; }\n  .primary { background:var(--gold); color:#111; }\n  .danger { background:var(--red); }\n  .ghost { background:transparent; border:1px solid var(--line); }\n  .row { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }\n  .row > * { flex:0 0 auto; }\n  .grow { flex:1 1 140px; min-width:120px; }\n  .tabs { display:flex; gap:6px; margin-bottom:16px; flex-wrap:wrap; }\n  .tabs button { flex:1 1 auto; }\n  .tabs button.on { background:var(--gold); color:#111; }\n  .hidden { display:none !important; }\n  .toast { position:fixed; left:50%; bottom:22px; transform:translateX(-50%); background:#23232b; border:1px solid var(--line); padding:11px 18px; border-radius:12px; box-shadow:0 10px 30px rgba(0,0,0,.4); opacity:0; transition:opacity .2s, transform .2s; pointer-events:none; z-index:50; max-width:90vw; text-align:center; }\n  .toast.show { opacity:1; transform:translateX(-50%) translateY(-4px); }\n  .toast.err { border-color:var(--red); }\n  .toast.ok { border-color:var(--green); }\n  .pcard { display:flex; align-items:center; gap:14px; flex-wrap:wrap; }\n  .avatar { width:52px; height:52px; border-radius:12px; background:#2a2a33; display:grid; place-items:center; font-weight:800; font-size:24px; }\n  .coins { margin-left:auto; text-align:right; }\n  .coins b { font-size:24px; color:var(--gold); }\n  .badge-ban { font-size:12px; font-weight:700; color:#ff8a98; background:rgba(224,48,74,.18); padding:2px 9px; border-radius:999px; }\n  .chips { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }\n  .chip { display:inline-flex; align-items:center; gap:6px; background:#0f0f14; border:1px solid var(--line); padding:4px 6px 4px 11px; border-radius:999px; font-size:13px; }\n  .chip button { padding:0; width:20px; height:20px; border-radius:50%; background:#2a2a33; font-size:12px; }\n  .chip button:hover { background:var(--red); }\n  .user { display:grid; grid-template-columns:26px 1fr auto auto; align-items:center; gap:10px; padding:8px 10px; border-radius:10px; background:#0f0f14; margin-bottom:6px; }\n  .user.banned { background:rgba(224,48,74,.12); }\n  .u-meta { color:var(--muted); font-size:12px; }\n  .small { padding:7px 11px; font-size:13px; }\n  .logline { font-size:13px; color:var(--muted); padding:5px 0; border-bottom:1px solid var(--line); }\n  .ok-text { color:var(--green); } .muted { color:var(--muted); }\n  a { color:var(--gold); }\n</style>\n</head>\n<body>\n<div class=\"wrap\">\n  <h1 style=\"text-align:center; margin-bottom:4px\"><span class=\"q\">Qeekers</span> Owner-Menü</h1>\n  <p class=\"hint\" style=\"text-align:center\">Hier steuerst du deinen Client selbst – ohne Hilfe. Alles live, kein Neustart nötig.</p>\n\n  <!-- LOGIN -->\n  <div id=\"login\" class=\"card\">\n    <h2>Anmelden</h2>\n    <p class=\"hint\"><span class=\"step\">1</span>Gib deinen <b>Admin-Schlüssel</b> ein. Das ist der geheime Schlüssel (<code>ADMIN_KEY</code>), den nur du kennst. <span class=\"step\">2</span>Auf „Anmelden“ klicken. Der Schlüssel bleibt auf diesem Gerät gespeichert.</p>\n    <label>Admin-Schlüssel</label>\n    <div class=\"row\">\n      <input id=\"key\" class=\"grow\" type=\"password\" placeholder=\"dein geheimer Schlüssel\" autocomplete=\"off\">\n      <button class=\"primary\" id=\"login-btn\">Anmelden</button>\n    </div>\n    <p class=\"hint\" id=\"login-msg\"></p>\n  </div>\n\n  <!-- APP -->\n  <div id=\"app\" class=\"hidden\">\n    <div class=\"tabs\">\n      <button data-tab=\"players\" class=\"on\">👤 Spieler</button>\n      <button data-tab=\"users\">📋 Wer nutzt es</button>\n      <button data-tab=\"client\">✏️ Client-Text</button>\n      <button data-tab=\"log\">🕑 Protokoll</button>\n    </div>\n    <div style=\"text-align:right; margin-top:-8px; margin-bottom:10px\"><button class=\"ghost small\" id=\"logout\">Abmelden</button></div>\n\n    <!-- SPIELER -->\n    <section id=\"tab-players\">\n      <div class=\"card\">\n        <h2>Spieler verwalten</h2>\n        <p class=\"hint\"><span class=\"step\">1</span>Minecraft-Namen eingeben und „Suchen“. <span class=\"step\">2</span>Dann unten Coins geben, etwas schenken oder bannen.</p>\n        <div class=\"row\">\n          <input id=\"q\" class=\"grow\" placeholder=\"z. B. PurpleBlud\" autocomplete=\"off\">\n          <button class=\"primary\" id=\"search\">Suchen</button>\n        </div>\n      </div>\n      <div id=\"player\"></div>\n    </section>\n\n    <!-- NUTZER -->\n    <section id=\"tab-users\" class=\"hidden\">\n      <div class=\"card\">\n        <div class=\"row\" style=\"justify-content:space-between\">\n          <h2>Wer nutzt den Client <span class=\"muted\" id=\"ucount\"></span></h2>\n          <button class=\"ghost small\" id=\"users-refresh\">Aktualisieren</button>\n        </div>\n        <p class=\"hint\">Jeder, der den Client öffnet, taucht hier auf: mit Land (Flagge) und wann zuletzt. Bei Ärger einfach „Bannen“ – dann kommt er nicht mehr an Coins, Capes oder Cosmetics. <b>Passwörter oder E-Mails gibt es hier nicht</b> – die bekommt niemand zu sehen, auch du nicht (Microsoft-Login).</p>\n        <div id=\"users\">Lädt …</div>\n      </div>\n    </section>\n\n    <!-- CLIENT-TEXT -->\n    <section id=\"tab-client\" class=\"hidden\">\n      <div class=\"card\">\n        <h2>Text & Links im Client ändern</h2>\n        <p class=\"hint\">Das hier sehen alle Spieler sofort im Launcher – ohne Update. Gut für Ankündigungen.</p>\n        <label>News-Text auf der Startseite</label>\n        <textarea id=\"c-news\" maxlength=\"500\" placeholder=\"z. B. Neue Winter-Capes sind da! 🎄\"></textarea>\n        <label>Discord-Einladung (Knopf „Bug / Idee melden“)</label>\n        <input id=\"c-discord\" placeholder=\"https://discord.gg/…\">\n        <label>Coins-kaufen-Link (dein Tebex-Store)</label>\n        <input id=\"c-shop\" placeholder=\"https://…tebex.io\">\n        <div class=\"row\" style=\"margin-top:12px\"><button class=\"primary\" id=\"c-save\">Speichern</button></div>\n        <p class=\"hint\">Was du <b>nicht</b> hier ändern kannst: neue Capes/Cosmetics, das Aussehen der App oder die Mod. Dafür muss der Client neu gebaut werden – sag mir einfach Bescheid, was du willst.</p>\n      </div>\n    </section>\n\n    <!-- LOG -->\n    <section id=\"tab-log\" class=\"hidden\">\n      <div class=\"card\">\n        <div class=\"row\" style=\"justify-content:space-between\"><h2>Letzte Aktionen</h2><button class=\"ghost small\" id=\"log-refresh\">Aktualisieren</button></div>\n        <p class=\"hint\">Jede Coins-Gabe, jedes Geschenk und jeder Bann wird hier festgehalten.</p>\n        <div id=\"log\">Lädt …</div>\n      </div>\n    </section>\n  </div>\n</div>\n\n<div class=\"toast\" id=\"toast\"></div>\n\n<script>\nconst $ = (id) => document.getElementById(id);\nlet KEY = localStorage.getItem('qk_admin_key') || '';\nlet CATALOG = { items: [], bundles: [] };\nlet PLAYER = null;\n\nfunction toast(msg, kind) {\n  const t = $('toast'); t.textContent = msg; t.className = 'toast show ' + (kind || '');\n  clearTimeout(t._t); t._t = setTimeout(() => t.className = 'toast', 2600);\n}\nasync function api(method, path, body) {\n  const res = await fetch(path, {\n    method,\n    headers: { 'X-Admin-Key': KEY, ...(body ? { 'Content-Type': 'application/json' } : {}) },\n    body: body ? JSON.stringify(body) : undefined,\n  });\n  let data = null; try { data = await res.json(); } catch {}\n  if (!res.ok) throw new Error((data && data.error) || ('Fehler ' + res.status));\n  return data;\n}\nconst flag = (c) => (c && /^[A-Za-z]{2}$/.test(c) ? c.toUpperCase().replace(/./g, (ch) => String.fromCodePoint(127397 + ch.charCodeAt(0))) : '🌐');\nconst num = (n) => Number(n).toLocaleString('de-DE');\nfunction ago(ms) {\n  if (!ms) return '';\n  const s = Math.max(0, Math.round((Date.now() - ms) / 1000));\n  if (s < 60) return 'gerade eben';\n  if (s < 3600) return 'vor ' + Math.floor(s / 60) + ' Min.';\n  if (s < 86400) return 'vor ' + Math.floor(s / 3600) + ' Std.';\n  return 'vor ' + Math.floor(s / 86400) + ' Tag(en)';\n}\nconst esc = (s) => String(s).replace(/[&<>\"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '\"': '&quot;' }[c]));\n\n// ---- Login ----\nasync function tryLogin(key) {\n  const res = await fetch('/admin/me', { headers: { 'X-Admin-Key': key } });\n  const data = await res.json().catch(() => ({}));\n  return !!data.admin;\n}\n$('login-btn').addEventListener('click', async () => {\n  const key = $('key').value.trim();\n  if (!key) return;\n  $('login-msg').textContent = 'Prüfe …';\n  try {\n    if (await tryLogin(key)) { KEY = key; localStorage.setItem('qk_admin_key', key); start(); }\n    else $('login-msg').innerHTML = '<span style=\"color:var(--red)\">Falscher Schlüssel.</span>';\n  } catch { $('login-msg').innerHTML = '<span style=\"color:var(--red)\">Server nicht erreichbar.</span>'; }\n});\n$('key').addEventListener('keydown', (e) => { if (e.key === 'Enter') $('login-btn').click(); });\n$('logout').addEventListener('click', () => { localStorage.removeItem('qk_admin_key'); location.reload(); });\n\nasync function start() {\n  $('login').classList.add('hidden');\n  $('app').classList.remove('hidden');\n  try { CATALOG = await api('GET', '/admin/catalog'); } catch {}\n  loadUsers(); loadClientCfg();\n}\n\n// ---- Tabs ----\ndocument.querySelectorAll('.tabs button').forEach((b) => b.addEventListener('click', () => {\n  document.querySelectorAll('.tabs button').forEach((x) => x.classList.toggle('on', x === b));\n  ['players', 'users', 'client', 'log'].forEach((t) => $('tab-' + t).classList.toggle('hidden', t !== b.dataset.tab));\n  if (b.dataset.tab === 'log') loadLog();\n  if (b.dataset.tab === 'users') loadUsers();\n}));\n\n// ---- Spieler ----\n$('search').addEventListener('click', searchPlayer);\n$('q').addEventListener('keydown', (e) => { if (e.key === 'Enter') searchPlayer(); });\nasync function searchPlayer() {\n  const q = $('q').value.trim(); if (!q) return;\n  $('search').disabled = true;\n  try { PLAYER = await api('GET', '/admin/player?q=' + encodeURIComponent(q)); renderPlayer(); }\n  catch (e) { toast(e.message, 'err'); }\n  $('search').disabled = false;\n}\nfunction optList() {\n  const g = (type) => CATALOG.items.filter((i) => i.type === type)\n    .map((i) => `<option value=\"${esc(i.key)}\" ${PLAYER.owned.includes(i.key) ? 'disabled' : ''}>${esc(i.name)}${i.exclusive ? ' (exklusiv)' : ''}${PLAYER.owned.includes(i.key) ? ' ✓' : ''}</option>`).join('');\n  const b = CATALOG.bundles.map((x) => `<option value=\"bundle:${esc(x.id)}\">${esc(x.name)} (ganzes Set)</option>`).join('');\n  return `<optgroup label=\"Sets\">${b}</optgroup><optgroup label=\"Capes\">${g('cape')}</optgroup><optgroup label=\"Cosmetics\">${g('cosmetic')}</optgroup>`;\n}\nfunction renderPlayer() {\n  const p = PLAYER;\n  const name = (CATALOG.items.reduce((m, i) => (m[i.key] = i.name, m), {}));\n  const owned = p.owned.map((k) => `<span class=\"chip\">${esc(name[k] || k)}<button data-remove=\"${esc(k)}\" title=\"Wegnehmen\">×</button></span>`).join('') || '<span class=\"muted\">Noch nichts – kostenlose Capes hat jeder.</span>';\n  $('player').innerHTML = `\n    <div class=\"card\">\n      <div class=\"pcard\">\n        <div class=\"avatar\">${esc((p.name || '?')[0].toUpperCase())}</div>\n        <div><h2>${esc(p.name)} ${p.banned ? '<span class=\"badge-ban\">gebannt</span>' : ''}</h2><div class=\"muted\" style=\"font-size:12px\">${esc(p.uuid)}</div></div>\n        <div class=\"coins\"><b>${num(p.coins)}</b><div class=\"muted\">Q-Coins</div></div>\n      </div>\n      <h3 style=\"margin-top:16px\">Coins geben</h3>\n      <p class=\"hint\">Knopf drücken = sofort gutgeschrieben. Eigene Menge bis 1 Milliarde.</p>\n      <div class=\"row\">\n        ${[1000, 10000, 100000, 1000000, 100000000].map((n) => `<button data-coins=\"${n}\">+${n >= 1e6 ? n / 1e6 + ' Mio' : num(n)}</button>`).join('')}\n      </div>\n      <div class=\"row\" style=\"margin-top:8px\">\n        <input id=\"amount\" class=\"grow\" type=\"number\" placeholder=\"Eigene Menge\">\n        <button class=\"primary\" data-coins=\"custom\">Geben</button>\n        <button class=\"danger\" data-coins=\"-custom\">Abziehen</button>\n      </div>\n      <h3 style=\"margin-top:16px\">Cape / Cosmetic / Set schenken</h3>\n      <p class=\"hint\">Perfekt für Giveaways: Spieler suchen, hier auswählen, „Schenken“.</p>\n      <div class=\"row\">\n        <select id=\"gift\" class=\"grow\"><option value=\"\">Auswählen …</option>${optList()}</select>\n        <button class=\"primary\" id=\"gift-btn\">Schenken</button>\n      </div>\n      <h3 style=\"margin-top:16px\">Besitzt <span class=\"muted\">(${p.owned.length})</span></h3>\n      <div class=\"chips\">${owned}</div>\n      <div class=\"row\" style=\"margin-top:16px\">\n        <button class=\"${p.banned ? 'ghost' : 'danger'}\" id=\"ban-btn\">${p.banned ? 'Entbannen' : 'Spieler bannen'}</button>\n      </div>\n    </div>`;\n  $('player').querySelectorAll('[data-coins]').forEach((btn) => btn.addEventListener('click', () => {\n    let n = btn.dataset.coins;\n    if (n.endsWith('custom')) {\n      const v = Math.trunc(Number($('amount').value) || 0);\n      if (!v) return toast('Gib eine Menge ein.', 'err');\n      n = n.startsWith('-') ? -Math.abs(v) : Math.abs(v);\n    }\n    grant({ coins: Number(n) }, (Number(n) > 0 ? '+' : '') + num(Number(n)) + ' Coins');\n  }));\n  $('gift-btn').addEventListener('click', () => {\n    const v = $('gift').value; if (!v) return toast('Wähl erst etwas aus.', 'err');\n    if (v.startsWith('bundle:')) grant({ bundles: [v.slice(7)] }, 'Set verschenkt');\n    else grant({ items: [v] }, 'Verschenkt');\n  });\n  $('player').querySelectorAll('[data-remove]').forEach((btn) => btn.addEventListener('click', () => grant({ removeItems: [btn.dataset.remove] }, 'Weggenommen')));\n  $('ban-btn').addEventListener('click', () => toggleBan(p.name, p.banned));\n}\nasync function grant(change, okMsg) {\n  const wasBanned = PLAYER.banned;\n  try { PLAYER = await api('POST', '/admin/grant', { name: PLAYER.uuid, ...change }); PLAYER.banned = wasBanned; renderPlayer(); toast(okMsg + ' ✓', 'ok'); }\n  catch (e) { toast(e.message, 'err'); }\n}\nasync function toggleBan(name, isBanned) {\n  if (!isBanned) {\n    const reason = prompt('Warum wird ' + name + ' gebannt? (optional)');\n    if (reason === null) return;\n    try { await api('POST', '/admin/ban', { name, reason }); toast(name + ' gebannt', 'ok'); } catch (e) { return toast(e.message, 'err'); }\n  } else {\n    try { await api('POST', '/admin/unban', { name }); toast(name + ' entbannt', 'ok'); } catch (e) { return toast(e.message, 'err'); }\n  }\n  if (PLAYER && PLAYER.name.toLowerCase() === name.toLowerCase()) { PLAYER.banned = !isBanned; renderPlayer(); }\n  loadUsers();\n}\n\n// ---- Nutzer ----\n$('users-refresh').addEventListener('click', loadUsers);\nasync function loadUsers() {\n  try {\n    const res = await api('GET', '/admin/users');\n    $('ucount').textContent = '(' + (res.count || 0) + ')';\n    $('users').innerHTML = (res.users || []).length ? res.users.map((u) => `\n      <div class=\"user ${u.banned ? 'banned' : ''}\">\n        <span title=\"${esc(u.country || '')}\">${flag(u.country)}</span>\n        <span><b>${esc(u.name)}</b> ${u.banned ? '<span class=\"badge-ban\">gebannt</span>' : ''}</span>\n        <span class=\"u-meta\">${ago(u.last)}${u.visits ? ' · ' + u.visits + '×' : ''}</span>\n        <button class=\"small ${u.banned ? 'ghost' : 'danger'}\" data-ban=\"${esc(u.name)}\" data-on=\"${u.banned ? 1 : 0}\">${u.banned ? 'Entbannen' : 'Bannen'}</button>\n      </div>`).join('') : '<span class=\"muted\">Noch niemand hat den Client benutzt.</span>';\n    $('users').querySelectorAll('[data-ban]').forEach((b) => b.addEventListener('click', () => toggleBan(b.dataset.ban, b.dataset.on === '1')));\n  } catch (e) { $('users').textContent = e.message; }\n}\n\n// ---- Client-Text ----\nasync function loadClientCfg() {\n  try {\n    const c = await api('GET', '/admin/config');\n    $('c-news').value = c.news || ''; $('c-discord').value = c.discordUrl || ''; $('c-shop').value = c.shopUrl || '';\n  } catch {}\n}\n$('c-save').addEventListener('click', async () => {\n  try {\n    await api('POST', '/admin/config', { news: $('c-news').value, discordUrl: $('c-discord').value.trim(), shopUrl: $('c-shop').value.trim() });\n    toast('Gespeichert – alle sehen es beim nächsten Start ✓', 'ok');\n  } catch (e) { toast(e.message, 'err'); }\n});\n\n// ---- Log ----\n$('log-refresh').addEventListener('click', loadLog);\nasync function loadLog() {\n  try {\n    const log = await api('GET', '/admin/log');\n    $('log').innerHTML = log.length ? log.map((e) => {\n      const when = new Date(e.t).toLocaleString('de-DE');\n      let what;\n      if (e.action === 'ban') what = `hat <b>${esc(e.to)}</b> gebannt${e.reason ? ' (' + esc(e.reason) + ')' : ''}`;\n      else if (e.action === 'unban') what = `hat <b>${esc(e.to)}</b> entbannt`;\n      else { const parts = []; if (e.coins) parts.push((e.coins > 0 ? '+' : '') + num(e.coins) + ' Coins'); if (e.add && e.add.length) parts.push(e.add.length + ' Item(s) geschenkt'); if (e.remove && e.remove.length) parts.push(e.remove.length + ' entfernt'); what = `→ <b>${esc(e.to)}</b>: ${parts.join(', ') || '–'}`; }\n      return `<div class=\"logline\"><span class=\"muted\">${when}</span> · ${esc(e.by)} ${what}</div>`;\n    }).join('') : '<span class=\"muted\">Noch nichts passiert.</span>';\n  } catch (e) { $('log').textContent = e.message; }\n}\n\n// Auto-Login wenn Schlüssel gespeichert\nif (KEY) tryLogin(KEY).then((ok) => { if (ok) start(); }).catch(() => {});\n</script>\n</body>\n</html>\n";       // Owner-Menü (HTML-Seite unter /admin)

const MAX_BYTES = 3 * 1024 * 1024;
const DAY_MS = 7 * 24 * 60 * 60 * 1000; // Belohnung: einmal pro Woche
const PROFILE_URL = 'https://api.minecraftservices.com/minecraft/profile';
const CORS = { 'Access-Control-Allow-Origin': '*' };
const tokenCache = new Map();

// ---------- Hilfen ----------
const send = (status, body, headers = {}) => new Response(body, { status, headers: { ...CORS, ...headers } });
const json = (status, obj) => send(status, JSON.stringify(obj), { 'Content-Type': 'application/json' });
const normUuid = (raw) => {
  const id = String(raw || '').replace(/-/g, '').toLowerCase();
  return /^[0-9a-f]{32}$/.test(id) ? id : null;
};
const itemOf = (key) => SHOP.items.find((i) => i.key === key);
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');

// ---------- Tages-Shop (gleich wie launcher/src/shopdaily.js) ----------
function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const dayKey = (d = new Date()) => d.getUTCFullYear() * 10000 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate();
function dailyPicks(date = new Date()) {
  const pool = SHOP.items.filter((i) => i.price && !i.exclusive).sort((a, b) => (a.key < b.key ? -1 : 1));
  const rand = rng(dayKey(date));
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  const { count, discounted, discount } = SHOP.daily;
  return pool.slice(0, count).map((it, idx) => ({
    key: it.key,
    price: idx < discounted ? Math.round((it.price * (1 - discount)) / 10) * 10 : it.price,
  }));
}
function priceOf(key) {
  const d = dailyPicks().find((x) => x.key === key);
  if (d) return d.price;
  const it = itemOf(key);
  return it ? it.price : null;
}

// ---------- Konten ----------
async function loadAccount(env, uuid) {
  const acc = await env.QK.get(`acc:${uuid}`, 'json');
  return acc || { coins: SHOP.currency.start || 0, owned: [], lastDaily: 0 };
}
const saveAccount = (env, uuid, acc) => env.QK.put(`acc:${uuid}`, JSON.stringify(acc));
function owns(acc, key) {
  const it = itemOf(key);
  if (!it) return false;
  if (it.price === 0 && !it.exclusive) return true;
  return acc.owned.includes(key);
}
const accountView = (acc) => ({
  coins: acc.coins, owned: acc.owned,
  dailyReady: Date.now() - (acc.lastDaily || 0) >= DAY_MS,
  nextDaily: (acc.lastDaily || 0) + DAY_MS,
});

// ---------- Minecraft-Login prüfen ----------
// Mojang blockt Anfragen von Cloudflare-Servern (HTTP 403). Deshalb prüft der Worker den Login ohne Mojang:
// Der Launcher holt sich bei Mojang sein Spieler-Zertifikat (Schlüsselpaar, von Mojang signiert) und schickt
//   Header  Authorization: QK1 <base64(JSON {u, n, e, k, s, t, m, p, x})>
//   u = UUID, n = Name, e = Ablauf (ms), k = öffentlicher Schlüssel (DER, base64), s = Mojang-Signatur (V2),
//   t = Zeit (ms), m/p = Methode/Pfad, x = Signatur von "t|m|p" mit dem privaten Schlüssel (SHA256withRSA).
// Geprüft wird: Mojang hat Schlüssel + UUID signiert (SHA1withRSA, wie in Minecraft) und der Absender besitzt den Schlüssel.
const MOJANG_CERT_KEYS = [
  'MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEAylB4B6m5lz7jwrcFz6Fd/fnfUhcvlxsTSn5kIK/2aGG1C3kMy4VjhwlxF6BFUSnfxhNswPjh3ZitkBxEAFY25uzkJFRwHwVA9mdwjashXILtR6OqdLXXFVyUPIURLOSWqGNBtb08EN5fMnG8iFLgEJIBMxs9BvF3s3/FhuHyPKiVTZmXY0WY4ZyYqvoKR+XjaTRPPvBsDa4WI2u1zxXMeHlodT3lnCzVvyOYBLXL6CJgByuOxccJ8hnXfF9yY4F0aeL080Jz/3+EBNG8RO4ByhtBf4Ny8NQ6stWsjfeUIvH7bU/4zCYcYOq4WrInXHqS8qruDmIl7P5XXGcabuzQstPf/h2CRAUpP/PlHXcMlvewjmGU6MfDK+lifScNYwjPxRo4nKTGFZf/0aqHCh/EAsQyLKrOIYRE0lDG3bzBh8ogIMLAugsAfBb6M3mqCqKaTMAf/VAjh5FFJnjS+7bE+bZEV0qwax1CEoPPJL1fIQjOS8zj086gjpGRCtSy9+bTPTfTR/SJ+VUB5G2IeCItkNHpJX2ygojFZ9n5Fnj7R9ZnOM+L8nyIjPu3aePvtcrXlyLhH/hvOfIOjPxOlqW+O5QwSFP4OEcyLAUgDdUgyW36Z5mB285uKW/ighzZsOTevVUG2QwDItObIV6i8RCxFbN2oDHyPaO5j1tTaBNyVt8CAwEAAQ==',
  'MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEAt4t9NPuu7cktclnaH7eZj0omkLcJHeLz5MKsyJEntHZ0INtuBjSSul3Pp3pBeJN8k3ADdcdBLUN90bcAi7WsQqTx3Ft363q3W7TbM8j2iTEdp/0uVspoRt/DP1tkaWFs/w2WwUv9jbVoBUzfUc4pSTIxRwdjmqjZQfvjwKNDbOx3IhP2H0WXodbISejPi1wBZqNW4m1rnZAXp/EpUguxA8mobCa4vUCBkyFDyXdl69/wUSJHyCPmgcMJ364OlAhIqtwVPShBZObvrK/f0BYk6ShJD3N7TFDatSYsIIdcTKRknaIm91s+EsMrdB9U4Yw+ZJ/pyCB4S3vk8zfDCnb0DWIxYH3/EMzaxl77djmTmMzi/JDITup5z3jfWtRZmrAhU2/+W5IO5hEpo3/bCS9PXIY5xb41Lmp2ZO8dXKtyD66Chchy0W129n8vPl2GIruOdrxsjZAHnneyAb9jm0uaGaphwnEnuecX/qgHY6ZMtayvLLsPst8PO6R1vufMy8WqjK+j7LnC1krL7CPDg0NEhyQTmw5l+NCNjSlvB1juM9V4PARg0bYCOkGXm7ydRCjSSH8CJXZpwnd5cBB5WKAX3KPzutRgMi/LFwNSMZzFuUyXaYOZPpD259yqph1LmGqegEdDriACVU+dVEONFMm8eIuBofe7ljmsAFKW9BINwK0CAwEAAQ==',
];
const b64bytes = (b) => Uint8Array.from(atob(b), (c) => c.charCodeAt(0));
let mojangKeys = null;
async function mojangCertKeys() {
  if (!mojangKeys) mojangKeys = await Promise.all(MOJANG_CERT_KEYS.map((k) => crypto.subtle.importKey('spki', b64bytes(k), { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-1' }, false, ['verify'])));
  return mojangKeys;
}
const certOk = new Map(); // bereits geprüfte Zertifikate

async function authenticate(req) {
  const header = req.headers.get('Authorization') || '';
  if (header.startsWith('QK1 ')) {
    let d;
    try { d = JSON.parse(new TextDecoder().decode(b64bytes(header.slice(4).trim()))); } catch { return null; }
    const uuid = normUuid(d.u);
    const url = new URL(req.url);
    if (!uuid || typeof d.k !== 'string' || typeof d.s !== 'string' || typeof d.x !== 'string') return null;
    if (!(d.e > Date.now()) || Math.abs(Date.now() - Number(d.t)) > 5 * 60 * 1000) return null;
    if (d.m !== req.method || d.p !== url.pathname) return null;
    let keyDer;
    try { keyDer = b64bytes(d.k); } catch { return null; }
    const ck = `${uuid}|${d.e}|${d.s}`;
    if (!certOk.has(ck)) {
      // Mojang-Signatur über UUID (16 Byte) + Ablauf (8 Byte, ms) + Schlüssel (DER)
      const payload = new Uint8Array(24 + keyDer.length);
      const dv = new DataView(payload.buffer);
      dv.setBigUint64(0, BigInt('0x' + uuid.slice(0, 16)));
      dv.setBigUint64(8, BigInt('0x' + uuid.slice(16)));
      dv.setBigUint64(16, BigInt(Math.floor(d.e)));
      payload.set(keyDer, 24);
      let sig;
      try { sig = b64bytes(d.s); } catch { return null; }
      let valid = false;
      for (const k of await mojangCertKeys()) if (await crypto.subtle.verify('RSASSA-PKCS1-v1_5', k, sig, payload)) { valid = true; break; }
      if (!valid) return null;
      if (certOk.size > 2000) certOk.clear();
      certOk.set(ck, true);
    }
    // Besitz des privaten Schlüssels
    try {
      const pk = await crypto.subtle.importKey('spki', keyDer, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
      const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', pk, b64bytes(d.x), new TextEncoder().encode(`${d.t}|${d.m}|${d.p}`));
      if (!ok) return null;
    } catch { return null; }
    const name = typeof d.n === 'string' && /^[A-Za-z0-9_]{1,16}$/.test(d.n) ? d.n : uuid;
    return { uuid, name };
  }
  // alter Weg (nur, falls Mojang den Worker durchlässt)
  const token = header.startsWith('Bearer ') ? header.slice(7).trim() : '';
  if (!token) return null;
  const key = hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token)));
  const cached = tokenCache.get(key);
  if (cached && cached.expires > Date.now()) return cached;
  const r = await fetch(PROFILE_URL, { headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) return null;
  const profile = await r.json();
  const uuid = normUuid(profile.id);
  if (!uuid) return null;
  const entry = { uuid, name: profile.name, expires: Date.now() + 10 * 60 * 1000 };
  tokenCache.set(key, entry);
  return entry;
}

// ---------- PNG prüfen ----------
function pngSize(bytes) {
  const sig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (bytes.length < 24 || sig.some((b, i) => bytes[i] !== b)) return null;
  if (String.fromCharCode(...bytes.slice(12, 16)) !== 'IHDR') return null;
  const dv = new DataView(bytes.buffer, bytes.byteOffset);
  return { width: dv.getUint32(16), height: dv.getUint32(20) };
}
function validCapeSize({ width, height }) {
  if (width > 4096 || width < 22) return false;
  const fh = width / 2;
  if (width % 64 === 0 && height % fh === 0 && height / fh <= 64 && height <= 16384) return true;
  if (height % 22 === 0 && width === (height / 22) * 46) return true;
  return false;
}
async function readBody(req) {
  const len = Number(req.headers.get('Content-Length') || 0);
  if (len > MAX_BYTES) throw new Error('too_large');
  const buf = new Uint8Array(await req.arrayBuffer());
  if (buf.length > MAX_BYTES) throw new Error('too_large');
  return buf;
}
const readJson = async (req) => JSON.parse(new TextDecoder().decode(await readBody(req)) || '{}');

// ---------- Tebex ----------
async function tebexSignatureOk(env, raw, signature) {
  if (!env.TEBEX_SECRET || !signature) return false;
  const bodyHash = hex(await crypto.subtle.digest('SHA-256', raw));
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(env.TEBEX_SECRET), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const expected = hex(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(bodyHash)));
  if (expected.length !== signature.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= expected.charCodeAt(i) ^ signature.charCodeAt(i);
  return diff === 0;
}
async function tebexCredit(env, subject, sign) {
  const txn = String(subject.transaction_id || '');
  if (!txn) return [];
  const mark = `tebex:${txn}:${sign > 0 ? 'paid' : 'refund'}`;
  if (await env.QK.get(mark)) return [];
  const done = [];
  for (const p of subject.products || []) {
    const pkg = TEBEX_PACKAGES[String(p.id)];
    if (!pkg) continue;
    const uuid = normUuid((p.username && p.username.id) || (subject.customer && subject.customer.username && subject.customer.username.id));
    if (!uuid) continue;
    const qty = Math.max(1, Number(p.quantity) || 1);
    const acc = await loadAccount(env, uuid);
    acc.coins = Math.max(0, acc.coins + sign * (pkg.coins || 0) * qty);
    if (sign > 0) acc.owned = [...new Set([...acc.owned, ...(pkg.items || []).filter((k) => itemOf(k))])];
    else acc.owned = acc.owned.filter((k) => !(pkg.items || []).includes(k));
    await saveAccount(env, uuid, acc);
    done.push(`${uuid}: ${sign > 0 ? '+' : '-'}${(pkg.coins || 0) * qty} Coins`);
  }
  await env.QK.put(mark, '1');
  return done;
}

// ---------- Nutzer-Verzeichnis & Bans (für Moderation) ----------
// Alles in einem KV-Schlüssel "users" (uuid -> {name, first, last, country, ip, n, banned, reason}),
// damit es wenig Nutzungsvolumen kostet: pro Login nur 1 Lesezugriff, geschrieben wird höchstens alle 6 Std.
const USER_TTL = 6 * 3600 * 1000;
const loadUsers = async (env) => (await env.QK.get('users', 'json')) || {};
const saveUsers = (env, u) => env.QK.put('users', JSON.stringify(u));

// Datensatz des Spielers zurückgeben und (sparsam) aktualisieren. Gibt null zurück, wenn gebannt.
async function touchUser(env, req, user) {
  const users = await loadUsers(env);
  let e = users[user.uuid];
  const country = (req.cf && req.cf.country) || req.headers.get('cf-ipcountry') || '??';
  const ip = req.headers.get('cf-connecting-ip') || '';
  if (e && e.banned) return { banned: true, reason: e.reason || '' };
  const now = Date.now();
  if (!e) { e = users[user.uuid] = { name: user.name, first: now, last: now, country, ip, n: 1 }; await trimAndSave(env, users); }
  else if (now - (e.last || 0) > USER_TTL || e.ip !== ip || e.name !== user.name) {
    e.last = now; e.name = user.name; e.country = country; e.ip = ip; e.n = (e.n || 0) + 1;
    await trimAndSave(env, users);
  }
  return { banned: false };
}
async function trimAndSave(env, users) {
  const ids = Object.keys(users);
  if (ids.length > 1000) { // nur die zuletzt aktiven behalten
    ids.sort((a, b) => (users[b].last || 0) - (users[a].last || 0));
    for (const id of ids.slice(1000)) if (!users[id].banned) delete users[id];
  }
  await saveUsers(env, users);
}
async function bannedReason(env, uuid) {
  const u = (await loadUsers(env))[uuid];
  return u && u.banned ? (u.reason || '') : false;
}
async function isBannedIp(env, req) {
  const ip = req.headers.get('cf-connecting-ip') || '';
  if (!ip) return false;
  const users = await loadUsers(env);
  return Object.values(users).some((e) => e.banned && e.ip && e.ip === ip);
}

// ---------- Admin ----------
function isAdmin(env, uuid) {
  const extra = String(env.ADMIN_UUIDS || '').split(',').map(normUuid).filter(Boolean);
  return ADMINS.includes(uuid) || extra.includes(uuid);
}
async function adminAuth(req, env) {
  if (env.ADMIN_KEY && req.headers.get('X-Admin-Key') === env.ADMIN_KEY) return { uuid: null, name: 'Admin-Schlüssel' };
  const user = await authenticate(req);
  return user && isAdmin(env, user.uuid) ? user : null;
}
// Spieler per Name oder UUID finden (über playerdb.co – Mojang selbst blockt Cloudflare)
async function resolvePlayer(q) {
  q = String(q || '').trim();
  if (!q) return null;
  const asUuid = normUuid(q);
  if (!asUuid && !/^[A-Za-z0-9_]{2,16}$/.test(q)) return null;
  try {
    const r = await fetch(`https://playerdb.co/api/player/minecraft/${encodeURIComponent(asUuid || q)}`, { headers: { 'User-Agent': 'QeekersClient/1.0 (thunder-smp@gmx.de)' } });
    const j = r.ok ? await r.json() : null;
    const p = j && j.success && j.data && j.data.player;
    if (p) { const uuid = normUuid(p.raw_id || p.id); if (uuid) return { uuid, name: p.username || uuid }; }
  } catch { /* nicht erreichbar */ }
  return asUuid ? { uuid: asUuid, name: asUuid } : null;
}

// ---------- Anfragen ----------
async function handle(req, env) {
  const url = new URL(req.url);
  const path = url.pathname;
  const method = req.method;

  if (method === 'OPTIONS') {
    return send(204, null, {
      'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
      'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-Admin-Key',
    });
  }
  if (method === 'GET' && path === '/health') return send(200, 'ok');
  // Owner-Menü (geschützt durch den Admin-Schlüssel, den man auf der Seite eingibt)
  if (method === 'GET' && path === '/admin') return send(200, PANEL, { 'Content-Type': 'text/html; charset=utf-8' });
  // Live-Einstellungen des Clients (News-Text, Links) – der Launcher liest das beim Start
  if (method === 'GET' && path === '/config') {
    const cfg = (await env.QK.get('clientconfig')) || '{}';
    return send(200, cfg, { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=30' });
  }
  if (method === 'GET' && path === '/') return send(200, `<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Qeekers Client API</title><style>:root{color-scheme:dark}body{margin:0;min-height:100vh;display:grid;place-items:center;background:radial-gradient(120% 90% at 50% -10%,#1a1327,#0b0b0e);color:#eee;font:16px/1.5 system-ui,Segoe UI,sans-serif;text-align:center}.c{padding:40px}h1{margin:.2em 0;font-size:28px}.q{font-size:52px;font-weight:800;background:linear-gradient(90deg,#ffd228,#ff8a3d);-webkit-background-clip:text;background-clip:text;color:transparent}.ok{display:inline-block;margin-top:10px;padding:6px 14px;border-radius:999px;background:rgba(58,208,107,.15);color:#3ad06b;font-weight:600}.m{color:#9a9aa6;font-size:14px;margin-top:18px}</style></head><body><div class="c"><div class="q">Qeekers</div><h1>Client-Server läuft</h1><span class="ok">● Online</span><p class="m">Das ist der Server für Capes, Cosmetics und Q-Coins.<br>Hier gibt es nichts zu sehen – öffne den <b>Qeekers Client</b>.</p></div></body></html>`, { 'Content-Type': 'text/html; charset=utf-8' });
  // Prüft, ob die Mojang-Server vom Worker aus erreichbar sind (ohne echte Zugangsdaten)
  if (method === 'GET' && path === '/health/mojang') {
    const probe = async (url, opts) => { try { const r = await fetch(url, opts); return `${r.status} ${(await r.text()).slice(0, 80)}`; } catch (e) { return 'ERR ' + e.message; } };
    return json(200, {
      profile: await probe(PROFILE_URL, { headers: { Authorization: 'Bearer x' } }),
      session: await probe('https://sessionserver.mojang.com/session/minecraft/hasJoined?username=qeeker&serverId=test'),
      lookup: await probe('https://api.mojang.com/users/profiles/minecraft/qeeker'),
      playerdb: await probe('https://playerdb.co/api/player/minecraft/qeeker', { headers: { 'User-Agent': 'QeekersClient/1.0' } }),
    });
  }

  // Cape eines Spielers
  const m = path.match(/^\/capes\/([0-9a-fA-F-]{32,36})\.png$/);
  if (method === 'GET' && m) {
    const uuid = normUuid(m[1]);
    if (!uuid) return send(404, 'no cape');
    const { value, metadata } = await env.QK.getWithMetadata(`cape:${uuid}`, 'arrayBuffer');
    if (metadata && metadata.preset) {
      if (!env.PRESET_BASE) return send(404, 'no preset base');
      return send(302, null, { Location: `${env.PRESET_BASE.replace(/\/$/, '')}/${metadata.preset}.png`, 'Cache-Control': 'public, max-age=60' });
    }
    if (!value) return send(404, 'no cape');
    return send(200, value, { 'Content-Type': 'image/png', 'Cache-Control': 'public, max-age=60' });
  }

  // Vom Owner erstellte Capes (öffentlich sichtbar, von allen tragbar)
  if (method === 'GET' && path === '/capes/customlist') return json(200, (await env.QK.get('customcapes', 'json')) || []);
  const ccm = path.match(/^\/capes\/custom\/([a-z0-9]{1,16})\.png$/);
  if (method === 'GET' && ccm) {
    const v = await env.QK.get(`customcape:${ccm[1]}`, 'arrayBuffer');
    if (!v) return send(404, 'no cape');
    return send(200, v, { 'Content-Type': 'image/png', 'Cache-Control': 'public, max-age=300' });
  }
  const cem = path.match(/^\/capes\/custom\/([a-z0-9]{1,16})$/);
  if (method === 'PUT' && cem) { // Owner-Cape anziehen (kopiert es als eigenes Cape)
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    if (await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
    const { value, metadata } = await env.QK.getWithMetadata(`customcape:${cem[1]}`, 'arrayBuffer');
    if (!value) return json(404, { error: 'Cape nicht gefunden' });
    await env.QK.put(`cape:${user.uuid}`, value, { metadata: { w: metadata && metadata.w, h: metadata && metadata.h } });
    return json(200, { ok: true });
  }

  // Tebex-Webhook
  if (method === 'POST' && path === '/tebex/webhook') {
    let raw;
    try { raw = await readBody(req); } catch { return send(413, 'too large'); }
    if (!(await tebexSignatureOk(env, raw, req.headers.get('X-Signature') || ''))) return json(403, { error: 'Ungültige Signatur' });
    let hook;
    try { hook = JSON.parse(new TextDecoder().decode(raw)); } catch { return json(400, { error: 'Ungültige Daten' }); }
    if (hook.type === 'validation.webhook') return json(200, { id: hook.id });
    if (hook.type === 'payment.completed') await tebexCredit(env, hook.subject || {}, 1);
    if (hook.type === 'payment.refunded' || hook.type === 'payment.dispute.opened') await tebexCredit(env, hook.subject || {}, -1);
    return json(200, { ok: true });
  }

  // Shop
  if (path.startsWith('/shop/')) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    const mod = await touchUser(env, req, user); // Nutzer merken + Bann prüfen
    if (mod.banned) return json(403, { error: 'Du bist gebannt.' + (mod.reason ? ' Grund: ' + mod.reason : ''), banned: true });
    const acc = await loadAccount(env, user.uuid);

    if (method === 'GET' && path === '/shop/me') return json(200, accountView(acc));

    if (method === 'POST' && path === '/shop/daily') {
      if (Date.now() - (acc.lastDaily || 0) < DAY_MS) return json(400, { error: 'Die wöchentliche Belohnung ist noch nicht bereit.' });
      const reward = SHOP.currency.daily || 50;
      acc.coins += reward;
      acc.lastDaily = Date.now();
      await saveAccount(env, user.uuid, acc);
      return json(200, { ...accountView(acc), reward });
    }

    if (method === 'POST' && path === '/shop/buy') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      let keys, price;
      if (body.bundle) {
        const b = SHOP.bundles.find((x) => x.id === body.bundle);
        if (!b) return json(404, { error: 'Bundle nicht gefunden' });
        keys = b.items.filter((k) => !acc.owned.includes(k));
        if (!keys.length) return json(400, { error: 'Du besitzt schon alles aus diesem Set.' });
        const ownedValue = b.items.filter((k) => acc.owned.includes(k)).reduce((s, k) => s + ((itemOf(k) || {}).price || 0), 0);
        price = Math.max(0, Math.round((b.price * (1 - ownedValue / b.fullPrice)) / 10) * 10);
      } else {
        const it = itemOf(String(body.key || ''));
        if (!it) return json(404, { error: 'Item nicht gefunden' });
        if (it.exclusive) return json(403, { error: 'Dieses Item ist exklusiv und nicht käuflich.' });
        if (owns(acc, it.key)) return json(400, { error: 'Du besitzt dieses Item schon.' });
        keys = [it.key];
        price = priceOf(it.key);
      }
      if (acc.coins < price) return json(402, { error: `Nicht genug Q-Coins (${acc.coins}/${price}).` });
      acc.coins -= price;
      acc.owned = [...new Set([...acc.owned, ...keys])];
      await saveAccount(env, user.uuid, acc);
      return json(200, { ...accountView(acc), bought: keys, price });
    }
    return send(404, 'not found');
  }

  // ---------- Admin ----------
  if (path.startsWith('/admin/')) {
    const admin = await adminAuth(req, env);
    if (method === 'GET' && path === '/admin/me') return json(200, { admin: !!admin });
    if (!admin) return json(403, { error: 'Kein Admin-Zugriff' });

    if (method === 'GET' && path === '/admin/player') {
      const player = await resolvePlayer(url.searchParams.get('q'));
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      const banned = await bannedReason(env, player.uuid) !== false;
      return json(200, { ...player, ...accountView(await loadAccount(env, player.uuid)), banned });
    }
    if (method === 'POST' && path === '/admin/grant') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const player = await resolvePlayer(body.uuid || body.name || body.q);
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      const acc = await loadAccount(env, player.uuid);
      const delta = Math.trunc(Number(body.coins) || 0);
      if (Math.abs(delta) > 1000000000) return json(400, { error: 'Höchstens 1 Milliarde Coins auf einmal' });
      acc.coins = Math.max(0, acc.coins + delta);
      const add = (Array.isArray(body.items) ? body.items : []).filter((k) => itemOf(k));
      for (const id of Array.isArray(body.bundles) ? body.bundles : []) {
        const b = SHOP.bundles.find((x) => x.id === id);
        if (b) add.push(...b.items);
      }
      const remove = Array.isArray(body.removeItems) ? body.removeItems : [];
      acc.owned = [...new Set([...acc.owned, ...add])].filter((k) => !remove.includes(k));
      await saveAccount(env, player.uuid, acc);
      const log = (await env.QK.get('adminlog', 'json')) || [];
      log.push({ t: Date.now(), by: admin.name, to: player.name, coins: delta, add, remove });
      await env.QK.put('adminlog', JSON.stringify(log.slice(-200)));
      return json(200, { ...player, ...accountView(acc) });
    }
    if (method === 'GET' && path === '/admin/log') return json(200, ((await env.QK.get('adminlog', 'json')) || []).slice(-50).reverse());
    if (method === 'GET' && path === '/admin/catalog') return json(200, CATALOG); // Capes/Cosmetics/Sets fürs Verschenken
    // Live-Client-Einstellungen lesen/speichern (News-Text, Discord-/Shop-Link)
    if (method === 'GET' && path === '/admin/config') return json(200, (await env.QK.get('clientconfig', 'json')) || {});
    if (method === 'POST' && path === '/admin/config') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const clean = {
        news: String(body.news || '').slice(0, 500),
        discordUrl: /^https:\/\//.test(body.discordUrl || '') ? String(body.discordUrl).slice(0, 200) : '',
        shopUrl: /^https:\/\//.test(body.shopUrl || '') ? String(body.shopUrl).slice(0, 200) : '',
      };
      const old = (await env.QK.get('clientconfig', 'json')) || {};
      if (old.release) clean.release = old.release; // Freischaltung bleibt beim Speichern der Texte erhalten
      await env.QK.put('clientconfig', JSON.stringify(clean));
      return json(200, clean);
    }
    // Update für alle Spieler freischalten: Launcher laden nur Versionen bis zu dieser Nummer
    if (method === 'POST' && path === '/admin/release') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const version = String(body.version || '').replace(/^v/, '');
      if (!/^\d{1,4}\.\d{1,4}\.\d{1,4}(-[a-z]{1,10}\.\d{1,4})?$/.test(version)) return json(400, { error: 'Ungültige Version' });
      const cfg = (await env.QK.get('clientconfig', 'json')) || {};
      cfg.release = { version, at: Date.now() };
      await env.QK.put('clientconfig', JSON.stringify(cfg));
      const log = (await env.QK.get('adminlog', 'json')) || [];
      log.push({ t: Date.now(), by: admin.name, to: `Update ${version} für alle`, coins: 0, add: [], remove: [] });
      await env.QK.put('adminlog', JSON.stringify(log.slice(-200)));
      return json(200, cfg.release);
    }
    // Eigenes Cape erstellen (Bild hochladen) / löschen
    if (method === 'POST' && path === '/admin/cape') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const b64 = String(body.png || '').replace(/^data:image\/png;base64,/, '');
      let bytes;
      try { bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)); } catch { return json(400, { error: 'Bild konnte nicht gelesen werden' }); }
      const size = pngSize(bytes);
      if (!size) return json(400, { error: 'Keine gültige PNG-Datei' });
      if (!validCapeSize(size)) return json(400, { error: `Ungültige Größe ${size.width}x${size.height} – ein Minecraft-Cape ist 64x32 (oder ein Vielfaches davon).` });
      if (bytes.length > 500000) return json(400, { error: 'Bild zu groß (max. 500 KB)' });
      const name = String(body.name || 'Cape').slice(0, 40);
      const id = 'c' + Math.random().toString(36).slice(2, 8);
      const list = (await env.QK.get('customcapes', 'json')) || [];
      list.push({ id, name });
      await env.QK.put(`customcape:${id}`, bytes, { metadata: { w: size.width, h: size.height, name } });
      await env.QK.put('customcapes', JSON.stringify(list.slice(-60)));
      return json(200, { id, name, list });
    }
    if (method === 'DELETE' && path.startsWith('/admin/cape/')) {
      const id = path.slice('/admin/cape/'.length);
      const list = ((await env.QK.get('customcapes', 'json')) || []).filter((c) => c.id !== id);
      await env.QK.delete(`customcape:${id}`);
      await env.QK.put('customcapes', JSON.stringify(list));
      return json(200, { ok: true, list });
    }

    // Wer nutzt den Client? (Name, Land, zuletzt gesehen, Bann-Status) – IP nur hier für Moderation
    if (method === 'GET' && path === '/admin/users') {
      const users = await loadUsers(env);
      const list = Object.entries(users).map(([uuid, e]) => ({ uuid, name: e.name, country: e.country, last: e.last, first: e.first, visits: e.n, banned: !!e.banned, reason: e.reason || '', ip: e.ip || '' }))
        .sort((a, b) => (b.last || 0) - (a.last || 0)).slice(0, 500);
      return json(200, { count: Object.keys(users).length, users: list });
    }
    // Spieler bannen / entbannen (sperrt Coins, Shop, Capes & Cosmetics; IP wird mitgesperrt)
    if (method === 'POST' && (path === '/admin/ban' || path === '/admin/unban')) {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const player = await resolvePlayer(body.uuid || body.name || body.q);
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      const users = await loadUsers(env);
      const e = users[player.uuid] || (users[player.uuid] = { name: player.name, first: Date.now(), last: Date.now(), country: '??', ip: '', n: 0 });
      if (path === '/admin/ban') { e.banned = true; e.reason = String(body.reason || '').slice(0, 200); e.bannedAt = Date.now(); e.bannedBy = admin.name; }
      else { e.banned = false; delete e.reason; }
      await saveUsers(env, users);
      const log = (await env.QK.get('adminlog', 'json')) || [];
      log.push({ t: Date.now(), by: admin.name, to: player.name, action: path === '/admin/ban' ? 'ban' : 'unban', reason: e.reason || '' });
      await env.QK.put('adminlog', JSON.stringify(log.slice(-200)));
      return json(200, { ok: true, uuid: player.uuid, name: player.name, banned: !!e.banned });
    }
    return send(404, 'not found');
  }

  // Shop-Cape anlegen (nur wenn kostenlos oder gekauft)
  const pm = path.match(/^\/capes\/preset\/([a-z0-9-]{1,40})$/);
  if (method === 'PUT' && pm) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    if (await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
    const key = `cape:${pm[1]}`;
    if (!itemOf(key)) return json(404, { error: 'Cape nicht gefunden' });
    if (!owns(await loadAccount(env, user.uuid), key)) return json(402, { error: 'Dieses Cape musst du erst im Shop kaufen.' });
    await env.QK.put(`cape:${user.uuid}`, '', { metadata: { preset: pm[1] } });
    return json(200, { ok: true });
  }

  // Cosmetics
  const cm = path.match(/^\/cosmetics\/([0-9a-fA-F-]{32,36})\.json$/);
  if (method === 'GET' && cm) {
    const uuid = normUuid(cm[1]);
    const data = uuid && (await env.QK.get(`cos:${uuid}`));
    if (!data) return send(404, 'none');
    return send(200, data, { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=60' });
  }
  if (path === '/cosmetics' && method === 'PUT') {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    let body;
    try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
    if (await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
    const list = Array.isArray(body.equipped) ? body.equipped : null;
    if (!list || list.length > 8 || !list.every((id) => typeof id === 'string' && /^[a-z0-9-]{1,32}$/.test(id))) {
      return json(400, { error: 'Ungültige Cosmetics-Liste' });
    }
    const acc = await loadAccount(env, user.uuid);
    const locked = list.filter((id) => itemOf(`cosmetic:${id}`) && !owns(acc, `cosmetic:${id}`));
    if (locked.length) return json(402, { error: `Noch nicht gekauft: ${locked.join(', ')}` });
    // Höhe je Cosmetic (z. B. Brille), -4 bis 4 Pixel in halben Schritten
    const adjust = {};
    if (body.adjust && typeof body.adjust === 'object') {
      for (const [id, v] of Object.entries(body.adjust)) {
        if (!list.includes(id) || typeof v !== 'number' || !isFinite(v)) continue;
        const y = Math.round(Math.max(-4, Math.min(4, v)) * 2) / 2;
        if (y) adjust[id] = y;
      }
    }
    if (list.length) await env.QK.put(`cos:${user.uuid}`, JSON.stringify(Object.keys(adjust).length ? { equipped: list, adjust } : { equipped: list }));
    else await env.QK.delete(`cos:${user.uuid}`);
    return json(200, { ok: true, equipped: list, adjust });
  }

  // Eigenes Cape hochladen / entfernen
  if (path === '/capes' && (method === 'PUT' || method === 'DELETE')) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    if (method === 'PUT' && await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
    if (method === 'DELETE') {
      await env.QK.delete(`cape:${user.uuid}`);
      return json(200, { ok: true });
    }
    let body;
    try { body = await readBody(req); } catch { return json(413, { error: 'Datei zu groß (max. 3 MB)' }); }
    const size = pngSize(body);
    if (!size) return json(400, { error: 'Keine gültige PNG-Datei' });
    if (!validCapeSize(size)) return json(400, { error: `Ungültige Größe ${size.width}x${size.height} – erlaubt sind 64x32 (oder Vielfache), animiert oder 46x22` });
    await env.QK.put(`cape:${user.uuid}`, body, { metadata: { w: size.width, h: size.height } });
    return json(200, { ok: true, uuid: user.uuid });
  }

  return send(404, 'not found');
}

export default {
  async fetch(req, env) {
    try {
      if (!env.QK) return json(500, { error: 'KV-Binding QK fehlt (Worker -> Settings -> Bindings)' });
      return await handle(req, env);
    } catch (err) {
      console.error(err);
      return json(500, { error: 'Serverfehler' });
    }
  },
};
