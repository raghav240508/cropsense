(function () {
  'use strict';

  const TRAIN_BOUNDS = {
    N: [0, 140],
    P: [5, 145],
    K: [5, 205],
    ph: [3.5, 9.94],
    temperature: [8.83, 43.68],
    humidity: [14.26, 99.98],
    rainfall: [20.21, 298.56]
  };

  const INPUT_CAPS = {
    N: [0, 250],
    P: [0, 250],
    K: [0, 300],
    ph: [0, 14],
    temperature: [0, 60],
    humidity: [0, 100],
    rainfall: [0, 500]
  };

  // Option B practical agronomic input caps paired with dataset range hints
  const FIELDS = [
    ['N', 'Nitrogen', 'kg/ha', 0, 250, 1, 90, 'Trained range: 0–140 kg/ha', 250],
    ['P', 'Phosphorus', 'kg/ha', 0, 250, 1, 42, 'Trained range: 5–145 kg/ha', 250],
    ['K', 'Potassium', 'kg/ha', 0, 300, 1, 43, 'Trained range: 5–205 kg/ha', 300],
    ['ph', 'Soil pH', 'pH', 0, 14, 0.01, 6.5, 'Trained range: 3.5–9.9 pH', 14],
    ['temperature', 'Temperature', '°C', 0, 60, 0.01, 20.88, 'Trained range: 8.8–43.7 °C', 60],
    ['humidity', 'Humidity', '%', 0, 100, 0.01, 82, 'Trained range: 14.3–100%', 100],
    ['rainfall', 'Rainfall', 'mm', 0, 500, 0.01, 202.94, 'Trained range: 20.2–298.6 mm', 500]
  ];

  const PRESETS = {
    'Rice (High Rain)': [90, 42, 43, 6.5, 20.88, 82, 202.94],
    'Maize': [77.8, 48.4, 19.8, 6.25, 22.4, 65.1, 84.8],
    'Chickpea': [40.1, 67.8, 79.9, 7.34, 18.9, 16.9, 80.1],
    'Kidneybeans': [20.8, 67.5, 20.1, 5.75, 20.1, 21.6, 105.9],
    'Pigeonpeas': [20.7, 67.7, 20.3, 5.79, 27.7, 48.1, 149.5],
    'Mothbeans': [21.4, 48, 20.2, 6.83, 28.2, 53.2, 51.2],
    'Mungbean': [20.9, 47.3, 19.9, 6.72, 28.5, 85.5, 48.4],
    'Blackgram': [40, 67.5, 19.2, 7.13, 29.9, 65.1, 67.9],
    'Lentil': [18.8, 68.4, 19.4, 6.93, 24.5, 64.8, 45.7],
    'Pomegranate': [18.9, 18.8, 40.2, 6.43, 21.8, 90.1, 107.4],
    'Banana': [100.2, 82, 50.1, 5.98, 27.4, 80.4, 104.6],
    'Mango': [20.1, 27.2, 29.9, 5.77, 31.2, 50.2, 94.7],
    'Grapes': [23.2, 132.5, 200.1, 6, 23.8, 81.9, 69.6],
    'Watermelon': [99.4, 17, 50.8, 6.5, 25.6, 85.2, 50.8],
    'Muskmelon': [100.3, 17.7, 50.1, 6.36, 28.7, 92.3, 24.7],
    'Apple': [20.8, 134.2, 199.9, 5.93, 22.6, 92.3, 112.7],
    'Orange': [20.8, 16.9, 10, 7.02, 22.8, 92.2, 110.5],
    'Papaya': [49.9, 59, 50, 6.74, 33.7, 92.4, 142.6],
    'Coconut': [22, 16.9, 30.6, 5.98, 27.4, 94.8, 175.7],
    'Cotton': [117.8, 46.2, 19.6, 6.91, 24, 79.8, 80.4],
    'Jute': [78.4, 46.9, 40, 6.7, 25, 79.6, 174.8],
    'Coffee': [101.2, 28.7, 29.9, 6.79, 25.5, 58.9, 158.1]
  };

  const SP = {
    rice: [2.4, 0x8fb94a, 'l', 7, 1.1, 0x6fb83e, 'r', 16, 1, 0xe6c15a, 'top'],
    maize: [3, 0x5c9e3a, 'l', 6, 1.3, 0x4f9a35, 'c', 2, 1, 0xf2c230, 'ring'],
    chickpea: [1.5, 0x6fa64a, 'f', 10, .7, 0x7cc055, 'o', 8, .45, 0xcfa85a, 'ring'],
    kidneybeans: [1.7, 0x6fa64a, 'f', 8, .9, 0x6bbd4f, 'p', 7, 1, 0x8b2a2a, 'ring'],
    pigeonpeas: [2.2, 0x7a9e4a, 'f', 10, .6, 0x6bbd4f, 'p', 8, .9, 0x86b04c, 'ring'],
    mothbeans: [1.1, 0x6fa64a, 'f', 8, .6, 0x7cc055, 'p', 6, .6, 0xb08a4a, 'ring'],
    mungbean: [1.5, 0x6fa64a, 'f', 8, .8, 0x6bbd4f, 'p', 8, .8, 0x6b8e3a, 'ring'],
    blackgram: [1.6, 0x6a9a45, 'f', 8, .8, 0x5aab45, 'p', 8, .8, 0x2f2a28, 'ring'],
    lentil: [1.2, 0x7aa84e, 'f', 12, .5, 0x7cc055, 'p', 8, .5, 0xd0a35a, 'ring'],
    pomegranate: [2.3, 0x6b4a2f, 'b', 5, .7, 0x4fa24a, 'o', 4, 1.1, 0xb3202e, 'ring'],
    banana: [2.6, 0x7cb342, 'W', 6, 1.6, 0x5fb04a, 'b', 9, 1, 0xf4d03f, 'hang'],
    mango: [2.6, 0x6b4a2f, 'b', 6, .85, 0x2f7d3a, 'e', 5, 1, 0xf2a43a, 'ring'],
    grapes: [2, 0x7a5a3a, 'f', 8, 1.1, 0x5aa845, 'o', 18, .35, 0x6b2c91, 'hang'],
    watermelon: [.5, 0x6faa4a, 'f', 10, 1.1, 0x4f9a3a, 'm', 1, 1, 0x2f7a3a, 'base'],
    muskmelon: [.5, 0x6faa4a, 'f', 10, 1.1, 0x5aab45, 'm', 1, .75, 0xe8c77a, 'base'],
    apple: [2.2, 0x6b4a2f, 'b', 5, .75, 0x4fa24a, 'o', 6, .9, 0xd62d2d, 'ring'],
    orange: [2.2, 0x6b4a2f, 'b', 5, .75, 0x3f8f3a, 'o', 6, .9, 0xff8a1f, 'ring'],
    papaya: [2.8, 0x9c8a5a, 'W', 6, 1.5, 0x5fb04a, 'e', 4, 1.1, 0xf0a030, 'ring'],
    coconut: [3.2, 0x8a6a45, 'T', 8, 1.8, 0x3f9a3a, 'o', 4, .8, 0x7a5230, 'hang'],
    cotton: [1.4, 0x5a9e45, 'f', 8, .8, 0x5a9e45, 'w', 10, 1, 0xffffff, 'ring'],
    jute: [3, 0x7fb04a, 'l', 6, 1, 0x6aa83e, 'o', 6, .3, 0x9db35a, 'ring'],
    coffee: [1.8, 0x5b4a30, 'f', 12, .7, 0x2f7a3a, 'o', 14, .3, 0xc0282e, 'ring']
  };

  const hx = n => '#' + n.toString(16).padStart(6, '0');

  function sym(k, z = 56) {
    const q = SP[k] || SP.rice;
    const c = hx(q[9]);
    const f = q[6];
    const lf = '<path d="M32 14c4-9 14-10 20-6-4 9-13 11-20 6z" fill="#4f9a35"/>';
    const hl = '<ellipse cx="24" cy="30" rx="4" ry="8" fill="#fff" opacity=".3"/>';
    let b;
    if (k === 'grapes') b = [[24, 26], [40, 26], [32, 34], [20, 38], [44, 38], [26, 48], [38, 48], [32, 58]].map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="9" fill="${c}" stroke="#4a1d66"/>`).join('') + '<path d="M32 18V6" stroke="#6b4a2f" stroke-width="3"/>' + lf;
    else if (k === 'coffee') b = `<path d="M20 30C24 14 34 10 46 12" stroke="#2f7a3a" stroke-width="3" fill="none"/><circle cx="22" cy="42" r="12" fill="${c}"/><circle cx="44" cy="38" r="12" fill="${c}"/><circle cx="18" cy="38" r="3" fill="#fff" opacity=".4"/>`;
    else if (k === 'coconut') b = `<circle cx="32" cy="34" r="24" fill="${c}"/><circle cx="25" cy="30" r="3.5" fill="#2a1a0e"/><circle cx="39" cy="30" r="3.5" fill="#2a1a0e"/><circle cx="32" cy="40" r="3.5" fill="#2a1a0e"/>`;
    else if (f === 'r') b = `<path d="M16 58C18 30 30 14 50 10" stroke="#9aba4a" stroke-width="3" fill="none"/>` + [0, 1, 2, 3, 4, 5].map(i => `<ellipse cx="${22 + i * 5.5}" cy="${42 - i * 6}" rx="3.4" ry="7" fill="${c}" transform="rotate(35 ${22 + i * 5.5} ${42 - i * 6})"/>`).join('');
    else if (f === 'c') b = `<ellipse cx="32" cy="34" rx="11" ry="25" fill="${c}"/><path d="M32 60C14 46 14 20 28 8 22 24 24 44 32 60zM32 60C50 46 50 20 36 8 42 24 40 44 32 60z" fill="#6cb04a"/>`;
    else if (f === 'p') b = `<path d="M8 46C12 20 40 8 56 14 52 42 26 56 8 46z" fill="${c}"/><circle cx="24" cy="34" r="4" fill="#fff" opacity=".35"/><circle cx="36" cy="28" r="4" fill="#fff" opacity=".35"/>`;
    else if (f === 'w') b = '<g fill="#fff" stroke="#b9c7b4" stroke-width="2"><circle cx="24" cy="30" r="12"/><circle cx="40" cy="30" r="12"/><circle cx="32" cy="20" r="12"/><circle cx="32" cy="38" r="11"/></g><path d="M20 46l12 12 12-12z" fill="#5b3a29"/>';
    else if (f === 'b') b = `<path d="M12 16C8 46 34 64 58 40 42 50 26 44 22 12z" fill="${c}" stroke="#b8941f" stroke-width="2"/><path d="M12 16l6-8 6 6" stroke="#6b8e23" stroke-width="3" fill="none"/>`;
    else if (f === 'm') b = `<circle cx="32" cy="34" r="24" fill="${c}"/><path d="M32 10v48M18 14c-8 14-8 28 0 40M46 14c8 14 8 28 0 40" stroke="#000" opacity=".22" stroke-width="3" fill="none"/>`;
    else if (f === 'e') b = `<ellipse cx="32" cy="36" rx="16" ry="24" fill="${c}" transform="rotate(-25 32 36)"/>` + hl + lf;
    else b = `<circle cx="32" cy="36" r="22" fill="${c}"/>` + hl + lf + (k === 'pomegranate' ? `<path d="M25 16l3 6 4-6 4 6 3-6v10H25z" fill="${c}"/>` : '');
    return `<svg viewBox="0 0 64 64" width="${z}" height="${z}">${b}</svg>`;
  }

  function profile(crop) {
    const key = Object.keys(PRESETS).find(k => k.split(' ')[0].toLowerCase() === String(crop || '').toLowerCase());
    return key ? PRESETS[key] : null;
  }

  const CROP_GUIDE = {
    rice:        { season:'Kharif / Wet', dur:'115–135 days', seed:'25–30 kg/ha (SRI / Direct-Seeded)', space:'20 × 15 cm', irr:'Alternate Wetting & Drying (AWD)', pest:'Stem borer & blast — pheromone traps + neem oil', harv:'85% golden panicles, 20–22% grain moisture', techKey:'paddy' },
    maize:       { season:'Kharif / Rabi', dur:'95–110 days', seed:'20 kg/ha hybrid certified seed', space:'60 × 20 cm', irr:'Furrow or inline drip at tasseling & grain fill', pest:'Fall armyworm — pheromone traps & targeted bio-spray', harv:'Husk dries papery brown; black layer at kernel base', techKey:'row' },
    chickpea:    { season:'Rabi (Cool/Dry)', dur:'100–120 days', seed:'75–80 kg/ha (Rhizobium treated)', space:'30 × 10 cm', irr:'1–2 light life-saving irrigations (pre-flowering & pod fill)', pest:'Pod borer (Helicoverpa) — bird perches + NPV bio-spray', harv:'Leaves turn yellow-brown and pods rattle', techKey:'dryland' },
    kidneybeans: { season:'Rabi / Hill Kharif', dur:'90–110 days', seed:'75–90 kg/ha inoculated seed', space:'45 × 10 cm', irr:'Light frequent drip; avoid waterlogging', pest:'Aphids & anthracnose — yellow sticky traps + copper bio-spray', harv:'Pods turn straw-yellow and dry crisp', techKey:'dryland' },
    pigeonpeas:  { season:'Kharif', dur:'140–170 days', seed:'15–18 kg/ha on ridges', space:'75 × 25 cm', irr:'Rainfed with supplemental drip during pod formation', pest:'Pod borer & wilt — intercrop with sorghum + neem kernel extract', harv:'80% of pods turn brown and dry', techKey:'dryland' },
    mothbeans:   { season:'Arid Kharif', dur:'75–90 days', seed:'12–15 kg/ha drought-hardy seed', space:'45 × 15 cm', irr:'Mostly rainfed; 1 protective sprinkler irrigation if dry', pest:'Yellow mosaic virus — manage whitefly with sticky traps', harv:'Pods mature dark brown before shattering', techKey:'dryland' },
    mungbean:    { season:'Kharif / Summer', dur:'60–70 days', seed:'15–20 kg/ha Rhizobium-coated', space:'30 × 10 cm', irr:'2–3 light sprinkler irrigations; stop before maturity', pest:'Thrips & whitefly — neem oil spray at bud stage', harv:'Pick in 2 flushes when 80% pods turn black', techKey:'dryland' },
    blackgram:   { season:'Kharif / Rabi', dur:'70–85 days', seed:'15–18 kg/ha treated seed', space:'30 × 10 cm', irr:'Light moisture at flowering & pod set; good drainage', pest:'Leaf crinkle & powdery mildew — sulfur dust + sticky traps', harv:'75–80% pods turn black-brown', techKey:'dryland' },
    lentil:      { season:'Rabi', dur:'105–125 days', seed:'40–45 kg/ha inoculated seed', space:'25 × 5 cm', irr:'1–2 light irrigations at branching & pod fill', pest:'Rust & aphids — resistant variety + early sowing', harv:'Lower pods turn golden-brown before shattering', techKey:'dryland' },
    pomegranate: { season:'Perennial Orchard', dur:'150–180 days/cycle', seed:'Tissue-cultured Bhagwa saplings (740/ha)', space:'4.5 × 3.0 m', irr:'Precision drip fertigation (20–35 L/tree/day)', pest:'Bacterial blight & fruit borer — bagging + copper spray', harv:'Metallic ring when tapped; deep glossy red arils', techKey:'orchard' },
    banana:      { season:'Year-round Tropical', dur:'11–13 months', seed:'Tissue-cultured Grand Naine plantlets (3,086/ha)', space:'1.8 × 1.8 m', irr:'Daily drip fertigation + plastic mulching', pest:'Sigatoka & weevil — clean suckers + bio-fungicide', harv:'Fingers plump & angular edges round out (75–80% maturity)', techKey:'orchard' },
    mango:       { season:'Perennial Orchard', dur:'120–150 days post-bloom', seed:'Grafted high-density saplings (400/ha)', space:'5 × 5 m', irr:'Drip irrigation during fruit set; withhold before flowering', pest:'Mango hopper & fruit fly — methyl eugenol traps', harv:'Shoulders rise above stem & tapka drop begins', techKey:'orchard' },
    grapes:      { season:'Perennial Trellis', dur:'130–150 days post-pruning', seed:'Dogridge rootstock grafted vines (1,850/ha)', space:'3.0 × 1.8 m', irr:'Sub-surface / inline drip with moisture sensors', pest:'Downy & powdery mildew — canopy aeration + weather-timed sprays', harv:'Brix sugar reaches 18–20° with uniform berry color', techKey:'orchard' },
    watermelon:  { season:'Summer / Zaid', dur:'80–95 days', seed:'2.5–3.0 kg/ha hybrid seed on mulch', space:'2.5 × 0.6 m', irr:'Drip under silver-black plastic mulch', pest:'Fruit fly & red pumpkin beetle — cue-lure traps', harv:'Tendril near fruit dries; creamy-yellow ground spot; dull thump', techKey:'vine' },
    muskmelon:   { season:'Summer / Zaid', dur:'75–90 days', seed:'2.0–2.5 kg/ha hybrid seed', space:'2.0 × 0.6 m', irr:'Drip irrigation; reduce water 7 days before harvest for sweetness', pest:'Downy mildew & fruit fly — pheromone traps + neem', harv:'Full-slip stage with sweet aroma & netted rind', techKey:'vine' },
    apple:       { season:'Temperate Perennial', dur:'140–170 days post-bloom', seed:'High-density M9 clonal rootstock (2,200/ha)', space:'3.0 × 1.5 m', irr:'Micro-drip + anti-hail net trellis', pest:'Scab & codling moth — pheromone dispensers + forecast spraying', harv:'Crisp starch-iodine score & vibrant skin blush', techKey:'orchard' },
    orange:      { season:'Perennial Citrus', dur:'210–240 days post-bloom', seed:'Disease-free budded saplings (277/ha)', space:'6 × 6 m', irr:'Double-lateral drip fertigation', pest:'Citrus psylla & leaf miner — yellow sticky traps + neem', harv:'Balanced Brix-acid ratio & uniform bright orange rind', techKey:'orchard' },
    papaya:      { season:'Tropical Perennial', dur:'9–10 months to first pick', seed:'250–300 g/ha Red Lady F1 nursery seedlings', space:'2.0 × 2.0 m', irr:'Raised-bed drip irrigation (strictly avoid root waterlogging)', pest:'Ring spot virus & mealybug — insect-proof net nursery', harv:'Yellow streaks appear on blossom end of fruit', techKey:'orchard' },
    coconut:     { season:'Perennial Coastal', dur:'11–12 months/bunch', seed:'Dwarf × Tall hybrid seedlings (175/ha)', space:'7.5 × 7.5 m', irr:'Basin drip + husk burial for moisture conservation', pest:'Rhinoceros beetle — pheromone traps + Metarhizium bio-control', harv:'7 months for tender water; 11–12 months for dry copra', techKey:'orchard' },
    cotton:      { season:'Kharif', dur:'150–180 days', seed:'2.0–2.5 kg/ha certified hybrid seed', space:'90 × 45 cm', irr:'Drip fertigation boosts boll retention by 25–35%', pest:'Pink bollworm & whitefly — pheromone traps + drone spot-spray', harv:'Pick dry, fully burst fluffy bolls in morning hours', techKey:'row' },
    jute:        { season:'Pre-Kharif / Warm Humid', dur:'100–120 days', seed:'5–6 kg/ha line-sown seed', space:'25 × 5 cm', irr:'1–2 pre-monsoon irrigations; thrives in humid rain', pest:'Semilooper & stem weevil — neem formulation', harv:'Harvest at small-pod stage for finest silky fiber; microbial retting', techKey:'paddy' },
    coffee:      { season:'Shade-Grown Perennial', dur:'8–9 months post-blossom', seed:'Rust-tolerant Arabica/Robusta seedlings (2,500/ha)', space:'2.0 × 2.0 m', irr:'Blossom & backing micro-sprinklers under silver-oak shade', pest:'White stem borer & berry borer — broca traps + shade pruning', harv:'Selective hand-picking of deep crimson ripe cherries', techKey:'orchard' }
  };

  const TECH_LIBRARY = {
    paddy: [
      { icon:'📐', roi:'Saves 25% Water', title:'Laser Land Leveling + AWD Sensors', desc:'Laser-guided leveling creates a uniform field slope, while simple water-tube / IoT level sensors automate Alternate Wetting & Drying instead of continuous flooding.', benefit:'Benefit: Cuts water & diesel pumping costs by 25–30% and boosts grain yield 10–15%.' },
      { icon:'🚁', roi:'10× Faster Spraying', title:'Agri-Drones for Precision Spraying', desc:'Autonomous GPS drones spray nano-urea and micronutrients evenly across wet paddy fields in 8 minutes per acre without trampling crops.', benefit:'Benefit: Saves 80% spray water, eliminates manual chemical exposure, and cuts labor cost.' },
      { icon:'🛰️', roi:'+14% Yield Stability', title:'Satellite NDVI & Mobile Weather Alerts', desc:'Weekly satellite canopy health maps flag nitrogen stress or pest patches days before they become visible to the naked eye.', benefit:'Benefit: Apply fertilizer only where needed instead of wasting costly inputs across the whole plot.' },
      { icon:'🌾', roi:'Zero Grain Shatter', title:'Drum Seeder & Combine Harvester', desc:'Direct line-sowing eliminates back-breaking nursery transplanting, while mini combine harvesters cut and thresh cleanly in one pass.', benefit:'Benefit: Slashes peak-season labor bottlenecks and protects harvest from unseasonal rain.' }
    ],
    row: [
      { icon:'💧', roi:'Saves 45% Water', title:'Inline Drip Fertigation System', desc:'Delivers water and dissolved N-P-K nutrients directly to the root zone on a timed schedule instead of flood irrigation.', benefit:'Benefit: 25–35% higher yield, cleaner weed-free rows, and 40% lower fertilizer waste.' },
      { icon:'🚁', roi:'Early Pest Control', title:'AI Pest-Trap Camera & Drone Spray', desc:'Smart pheromone traps count moth/armyworm arrivals and trigger targeted drone bio-sprays only when thresholds cross.', benefit:'Benefit: Cuts pesticide spend by up to 50% while protecting beneficial pollinators.' },
      { icon:'📡', roi:'24/7 Field Pulse', title:'IoT Soil Moisture & pH Probes', desc:'Solar-powered ground probes send live root-zone moisture and salinity readings straight to the farmer’s phone.', benefit:'Benefit: Removes guesswork so every irrigation cycle hits exact crop demand.' },
      { icon:'🚜', roi:'Precision Spacing', title:'Pneumatic Planter & Inter-Cultivator', desc:'Tractor-mounted precision planters place seeds at exact depth and spacing for uniform germination and airflow.', benefit:'Benefit: Saves 20% seed cost and makes weeding and harvesting far faster.' }
    ],
    dryland: [
      { icon:'🌧️', roi:'Saves 50% Water', title:'Micro-Sprinkler & Solar Pump Kit', desc:'Solar-powered portable micro-sprinklers provide gentle life-saving irrigation during dry spells without grid electricity bills.', benefit:'Benefit: Prevents total drought failure and doubles pod/grain filling in dryland farms.' },
      { icon:'🧬', roi:'+18% Natural N', title:'Bio-Inoculant Seed Coating & Nano-DAP', desc:'Coating pulse seeds with Rhizobium + PSB bio-fertilizers unlocks atmospheric nitrogen naturally alongside low-dose Nano-DAP.', benefit:'Benefit: Cuts synthetic fertilizer bills while enriching soil organic health for the next crop.' },
      { icon:'📡', roi:'Smart Timing', title:'Hyper-Local Rain & Humidity Forecast', desc:'Automated SMS/app alerts warn 72 hours ahead of unseasonal showers or fungal humidity spikes.', benefit:'Benefit: Protects mature pods from rain damage and avoids wasted spray days.' },
      { icon:'☀️', roi:'Better Market Price', title:'Solar Crop Dryer & Hermetic Storage', desc:'Hygienic solar tunnel dryers bring moisture to safe storage levels fast, and hermetic bags stop storage weevils without chemicals.', benefit:'Benefit: Lets farmers hold produce past harvest gluts to sell at 20–30% higher prices.' }
    ],
    orchard: [
      { icon:'💧', roi:'+30% Fruit Grade', title:'Automated Drip Fertigation & Mulch', desc:'Venturi/automated drip delivers exact daily water + water-soluble NPK under silver-black mulch film that suppresses weeds.', benefit:'Benefit: Produces uniform export-grade fruit size, higher Brix sweetness, and 50% water savings.' },
      { icon:'📡', roi:'Zero Stress', title:'IoT Tensiometer & Canopy Microclimate', desc:'Smart sensors track root moisture, humidity, and leaf wetness to predict fungal outbreaks before lesions form.', benefit:'Benefit: Prevents costly fruit drop and saves 3–4 unnecessary fungicide sprays per season.' },
      { icon:'🚁', roi:'Even Canopy Reach', title:'Air-Blast Electrostatic & Drone Sprayer', desc:'Fine charged droplets coat both upper and lower leaf surfaces of tall orchard canopies with minimal drift.', benefit:'Benefit: Cuts chemical volume by 35% and reduces operator fatigue dramatically.' },
      { icon:'📱', roi:'Higher Farmgate Price', title:'Digital Grading & Direct Mandi/Export Link', desc:'AI phone-camera size/color grading sorts A-grade fruits cleanly for direct buyer or FPO procurement.', benefit:'Benefit: Captures 15–25% better realized price per kg with less post-harvest spoilage.' }
    ],
    vine: [
      { icon:'🖤', roi:'Saves 55% Water', title:'Silver-Black Mulch + Inline Drip', desc:'Reflective mulch keeps soil cool, blocks weeds, repels aphids/thrips, and locks drip moisture right under the vine.', benefit:'Benefit: Earlier harvest by 10–12 days and spotless, cleaner fruit rinds that fetch top prices.' },
      { icon:'🛡️', roi:'Higher Fruit Set', title:'Crop Cover / Low-Tunnel Fleece', desc:'Breathable non-woven crop covers shield young vines from scorching heat, sudden rain, and sap-sucking vectors.', benefit:'Benefit: Boosts early survival and cuts viral disease incidence dramatically.' },
      { icon:'📡', roi:'Sweeter Fruit', title:'Soil Moisture Sensor for Pre-Harvest Cutback', desc:'Tracks root moisture so you can precisely taper water 7 days before picking to concentrate natural fruit sugars.', benefit:'Benefit: Higher Brix sweetness and longer shelf life during transport.' },
      { icon:'🐝', roi:'+22% Pollination', title:'Smart Pollination & Pheromone Lure Traps', desc:'Cue-lure fruit-fly traps paired with morning bee-friendly practices ensure uniform, well-shaped melons.', benefit:'Benefit: Dramatically lowers misshapen rejects and maximizes marketable tonnage.' }
    ]
  };

  const RF_IMPORTANCES = [
    { label: 'Rainfall', pct: 22 },
    { label: 'Humidity', pct: 22 },
    { label: 'Potassium (K)', pct: 18 },
    { label: 'Phosphorus (P)', pct: 15 },
    { label: 'Nitrogen (N)', pct: 10 },
    { label: 'Temperature', pct: 8 },
    { label: 'Soil pH', pct: 5 }
  ];

  function demoPredict(P) {
    const sc = Object.entries(PRESETS).map(([k, c]) => {
      let d = 0;
      FIELDS.forEach((f, i) => {
        const [lo, hi] = TRAIN_BOUNDS[f[0]] || [0, 100];
        const span = Math.max(1e-6, hi - lo);
        d += ((P[f[0]] - c[i]) / span) ** 2;
      });
      return [k.split(' ')[0].toLowerCase(), Math.exp(-d * 4.5)];
    });
    const t = sc.reduce((a, b) => a + b[1], 0) || 1;
    sc.sort((a, b) => b[1] - a[1]);
    const [a, b, c] = sc.map(s => s[1] / t);
    const top_3 = sc.slice(0, 3).map((s, idx) => ({ rank: idx + 1, crop: s[0], confidence: s[1] / t }));
    return {
      crop: sc[0][0],
      confidence: a,
      top_3,
      alternatives: [{ crop: sc[1][0], confidence: b }, { crop: sc[2][0], confidence: c }],
      demo: true
    };
  }

  async function predictApi(P, opts = {}) {
    try {
      const auth = window.CropSenseShared ? window.CropSenseShared.getAuth() : null;
      const headers = { 'Content-Type': 'application/json' };
      if (auth && auth.token && !String(auth.token).startsWith('local-')) {
        headers['Authorization'] = 'Bearer ' + auth.token;
      }
      const body = {
        N: Number(P.N) || 0,
        P: Number(P.P) || 0,
        K: Number(P.K) || 0,
        temperature: Number(P.temperature) || 0,
        humidity: Number(P.humidity) || 0,
        ph: Number(P.ph) || 0,
        rainfall: Number(P.rainfall) || 0,
        input_source: opts.source || 'manual',
        user_email: (auth && auth.user && auth.user.email) || null,
        log_to_db: opts.log !== false
      };
      const r = await fetch('/predict', { method: 'POST', headers, body: JSON.stringify(body) });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return await r.json();
    } catch (e) {
      return demoPredict(P);
    }
  }

  const RAW_CROPS = {};
  let _liveSyncPromise = null;

  function applyLiveCrops(rows) {
    if (!Array.isArray(rows)) return 0;
    let count = 0;
    rows.forEach(row => {
      const key = String(row && row.crop_name || '').trim().toLowerCase();
      if (!key) return;
      RAW_CROPS[key] = row;
      const curGuide = CROP_GUIDE[key] || {};
      CROP_GUIDE[key] = {
        season: row.season || curGuide.season || 'Kharif / Rabi',
        dur: row.duration || curGuide.dur || '90–120 days',
        seed: row.seed_rate || curGuide.seed || 'Recommended seed rate',
        space: row.spacing || curGuide.space || 'Recommended row spacing',
        irr: row.irrigation_method || curGuide.irr || 'Precision drip / scheduled irrigation',
        pest: row.pest_management || curGuide.pest || 'Integrated pest management',
        harv: row.harvest_cue || curGuide.harv || 'Harvest at physiological maturity',
        techKey: row.tech_category || curGuide.techKey || 'row'
      };
      const presetKey = Object.keys(PRESETS).find(k => k.split(' ')[0].toLowerCase() === key) || (key.charAt(0).toUpperCase() + key.slice(1));
      const base = PRESETS[presetKey] || [50, 50, 40, 6.5, 25, 70, 100];
      PRESETS[presetKey] = [
        row.ideal_n != null ? Number(row.ideal_n) : base[0],
        row.ideal_p != null ? Number(row.ideal_p) : base[1],
        row.ideal_k != null ? Number(row.ideal_k) : base[2],
        row.ideal_ph != null ? Number(row.ideal_ph) : base[3],
        row.ideal_temperature != null ? Number(row.ideal_temperature) : base[4],
        row.ideal_humidity != null ? Number(row.ideal_humidity) : base[5],
        row.ideal_rainfall != null ? Number(row.ideal_rainfall) : base[6]
      ];
      count++;
    });
    return count;
  }

  async function syncLiveCrops(force = false) {
    if (_liveSyncPromise && !force) return _liveSyncPromise;
    _liveSyncPromise = (async () => {
      try {
        const resp = await fetch('/api/crops?_=' + Date.now(), { cache: 'no-store' });
        if (!resp.ok) return { synced: false, count: 0, source: 'static' };
        const data = await resp.json();
        const count = applyLiveCrops(data.crops || []);
        return { synced: count > 0, count, source: data.source || 'mysql', crops: data.crops || [] };
      } catch (e) {
        return { synced: false, count: 0, source: 'static' };
      }
    })();
    return _liveSyncPromise;
  }

  syncLiveCrops().catch(() => {});

  window.CropSenseData = {
    TRAIN_BOUNDS,
    INPUT_CAPS,
    FIELDS,
    PRESETS,
    SP,
    sym,
    profile,
    CROP_GUIDE,
    RAW_CROPS,
    TECH_LIBRARY,
    RF_IMPORTANCES,
    demoPredict,
    predictApi,
    syncLiveCrops,
    applyLiveCrops
  };
})();
