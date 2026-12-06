(function () {
  'use strict';

  const CROP_NAMES = {
    rice: { te: 'వరి', hi: 'धान' },
    maize: { te: 'మొక్కజొన్న', hi: 'मक्का' },
    chickpea: { te: 'శనగలు', hi: 'चना' },
    kidneybeans: { te: 'రాజ్మా', hi: 'राजमा' },
    'kidney beans': { te: 'రాజ్మా', hi: 'राजमा' },
    pigeonpeas: { te: 'కందులు', hi: 'अरहर (तूर)' },
    'pigeon peas': { te: 'కందులు', hi: 'अरहर' },
    mothbeans: { te: 'మట్కీ బీన్స్', hi: 'मोठ' },
    'moth beans': { te: 'మట్కీ బీన్స్', hi: 'मोठ' },
    mungbean: { te: 'పెసలు', hi: 'मूंग' },
    'mung bean': { te: 'పెసలు', hi: 'मूंग' },
    blackgram: { te: 'మినుములు', hi: 'उड़द' },
    'black gram': { te: 'మినుములు', hi: 'उड़द' },
    lentil: { te: 'మసూర్ పప్పు', hi: 'मसूर' },
    pomegranate: { te: 'దానిమ్మ', hi: 'अनार' },
    banana: { te: 'అరటి', hi: 'केला' },
    mango: { te: 'మామిడి', hi: 'आम' },
    grapes: { te: 'ద్రాక్ష', hi: 'अंगूर' },
    watermelon: { te: 'పుచ్చకాయ', hi: 'तरबूज' },
    muskmelon: { te: 'కర్బూజ', hi: 'खरबूजा' },
    apple: { te: 'యాపిల్', hi: 'सेब' },
    orange: { te: 'నారింజ', hi: 'संतरा' },
    papaya: { te: 'బొప్పాయి', hi: 'पपीता' },
    coconut: { te: 'కొబ్బరి', hi: 'नारियल' },
    cotton: { te: 'పత్తి', hi: 'कपास' },
    jute: { te: 'జనపనార', hi: 'जूट' },
    coffee: { te: 'కాఫీ', hi: 'कॉफ़ी' }
  };

  // Exact string translation table across all pages (keyed by trimmed English text)
  const PHRASES = {
    // Shared Navigation & Brand
    'CropSense': { te: 'క్రాప్‌సెన్స్', hi: 'क्रॉपसेंस' },
    'Home': { te: 'హోమ్', hi: 'होम' },
    'Crop Recommendation': { te: 'పంట సిఫార్సు', hi: 'फ़सल सिफ़ारिश' },
    'AI Crop Search': { te: 'AI పంట శోధన', hi: 'AI फ़सल खोज' },
    'Login': { te: 'లాగిన్', hi: 'लॉगिन' },
    'Dashboard': { te: 'డ్యాష్‌బోర్డ్', hi: 'डैशबोर्ड' },
    'Select Website Language': { te: 'వెబ్‌సైట్ భాష ఎంచుకోండి', hi: 'वेबसाइट की भाषा चुनें' },

    // Landing Page (index.html) HUD & Info Cards
    'Ambience': { te: 'ప్రకృతి శబ్దం', hi: 'प्रकृति ध्वनि' },
    'Auto Tour': { te: 'ఆటో టూర్', hi: 'ऑटो टूर' },
    'Pause': { te: 'ఆపు', hi: 'रोकें' },
    'Moisture': { te: 'తేమ', hi: 'नमी' },
    'Sunlight': { te: 'సూర్యరశ్మి', hi: 'धूप' },
    'Canopy': { te: 'చెట్టు ఎత్తు', hi: 'ऊँचाई' },
    'N · Nitrogen': { te: 'N · నత్రజని', hi: 'N · नाइट्रोजन' },
    'P · Phosphorus': { te: 'P · భాస్వరం', hi: 'P · फ़ॉस्फ़ोरस' },
    'K · Potassium': { te: 'K · పొటాషియం', hi: 'K · पोटैशियम' },
    'pH · Soil pH': { te: 'pH · నేల pH', hi: 'pH · मिट्टी pH' },
    'Temp': { te: 'ఉష్ణోగ్రత', hi: 'तापमान' },
    'Humidity': { te: 'తేమ శాతం', hi: 'आर्द्रता' },
    'Rainfall': { te: 'వర్షపాతం', hi: 'वर्षा' },
    'Voice (EN / తె / हि)': { te: 'వాయిస్ (EN / తె / हि)', hi: 'आवाज़ (EN / తె / हि)' },
    'GPS Weather Autofill': { te: 'GPS వాతావరణం', hi: 'GPS मौसम ऑटोफ़िल' },
    '22 Sample Profiles': { te: '22 నమూనా ప్రొఫైళ్లు', hi: '22 नमूना प्रोफ़ाइल' },
    '7 Inputs': { te: '7 ఇన్పుట్లు', hi: '7 इनपुट' },
    'Top 3 + %': { te: 'టాప్ 3 + %', hi: 'शीर्ष 3 + %' },
    'Trained ML Classifier': { te: 'శిక్షణ పొందిన ML మోడల్', hi: 'प्रशिक्षित ML मॉडल' },
    'Nearest-Profile Fallback': { te: 'ఆఫ్‌లైన్ ఫాల్‌బ్యాక్', hi: 'ऑफ़लाइन फ़ॉलबैक' },
    'Out-of-Range Check': { te: 'పరిధి తనిఖీ', hi: 'सीमा जाँच' },
    'Flags any value outside the model’s trained soil & weather bounds.': { te: 'శిక్షణ పొందిన నేల & వాతావరణ పరిధి దాటిన విలువలను సూచిస్తుంది.', hi: 'मॉडल की प्रशिक्षित मिट्टी व मौसम सीमा से बाहर के मानों को दिखाता है।' },
    '< 60% Confidence Guard': { te: '< 60% నమ్మకం రక్షణ', hi: '< 60% विश्वास सुरक्षा' },
    'Triggers a second advisory alert when prediction certainty drops below 60%.': { te: 'అంచనా నమ్మకం 60% కంటే తక్కువగా ఉంటే రెండో సలహా చూపుతుంది.', hi: 'विश्वास स्कोर 60% से कम होने पर अतिरिक्त चेतावनी दिखाता है।' },
    '±5% Stability Test': { te: '±5% స్థిరత్వ పరీక్ష', hi: '±5% स्थिरता जाँच' },
    'Verifies if recommendation holds across ±5% shifts.': { te: '±5% మార్పులలో సిఫార్సు మారుతుందో లేదో చూస్తుంది.', hi: '±5% बदलावों में सिफ़ारिश स्थिर है या नहीं, जाँचता है।' },
    'N-P-K Fertilizer Plan': { te: 'N-P-K ఎరువుల ప్రణాళిక', hi: 'N-P-K उर्वरक योजना' },
    'Compares your soil vs. ideal crop range.': { te: 'మీ నేల విలువలను ఆదర్శ పంట పరిధితో పోల్చుతుంది.', hi: 'आपकी मिट्टी की आदर्श फ़सल सीमा से तुलना करता है।' },
    'Field–Crop Fit Score': { te: 'పొలం–పంట ఫిట్ స్కోర్', hi: 'खेत–फ़सल फ़िट स्कोर' },
    'Clear 0–100 compatibility score.': { te: 'స్పష్టమైన 0–100 అనుకూలత స్కోర్.', hi: 'स्पष्ट 0–100 अनुकूलता स्कोर।' },
    'What-If Rainfall Slider': { te: 'What-If వర్షపాత స్లైడర్', hi: 'What-If वर्षा स्लाइडर' },
    'See the exact rainfall where the best crop changes.': { te: 'ఉత్తమ పంట మారే ఖచ్చితమైన వర్షపాతాన్ని చూడండి.', hi: 'वह सटीक वर्षा देखें जहाँ सर्वोत्तम फ़सल बदलती है।' },
    'Download PDF': { te: 'PDF డౌన్‌లోడ్', hi: 'PDF डाउनलोड' },
    'Share on WhatsApp': { te: 'WhatsApp లో షేర్ చేయండి', hi: 'WhatsApp पर शेयर करें' },
    'Read Aloud': { te: 'చదివి వినిపించండి', hi: 'पढ़कर सुनें' },
    'User & Admin Logins': { te: 'యూజర్ & అడ్మిన్ లాగిన్', hi: 'यूज़र व एडमिन लॉगिन' },
    'Separate farmer & admin portals where admins manage live crop status and team information.': { te: 'రైతు మరియు అడ్మిన్ కోసం వేర్వేరు పోర్టల్స్, పంట సలహాలు & జట్ల నిర్వహణ.', hi: 'किसान व एडमिन के लिए अलग पोर्टल जहाँ एडमिन फ़सल सलाह व टीम प्रबंधन करते हैं।' },
    'Crop AI Agent': { te: 'క్రాప్ AI ఏజెంట్', hi: 'फ़सल AI एजेंट' },
    'Reasons over field data to list the exact seeds, fertilizers, and items needed to grow the crop.': { te: 'పొలం వివరాలను బట్టి కావాల్సిన విత్తనాలు, ఎరువులు మరియు సామగ్రిని సూచిస్తుంది.', hi: 'खेत डेटा के आधार पर ज़रूरी बीज, उर्वरक व सामग्री बताता है।' },
    'Smart Farming AI Ready': { te: 'స్మార్ట్ ఫార్మింగ్ AI సిద్ధంగా ఉంది', hi: 'स्मार्ट फ़ार्मिंग AI तैयार है' },
    'Field Intelligence Activated': { te: 'పొలం మేధస్సు ప్రారంభమైంది', hi: 'खेत इंटेलिजेंस सक्रिय है' },
    'Your soil moisture profile, towering canopy light capture, and deep-root nutrient absorption signals are synchronized for precision crop planning.': { te: 'ఖచ్చితమైన పంట ప్రణాళిక కోసం మీ నేల తేమ, కాంతి మరియు వేర్ల పోషక సంకేతాలు సమకాలీకరించబడ్డాయి.', hi: 'सटीक फ़सल योजना के लिए आपकी मिट्टी की नमी, धूप और जड़ों के पोषण संकेत सिंक हो गए हैं।' },
    'Soil Health': { te: 'నేల ఆరోగ్యం', hi: 'मिट्टी की सेहत' },
    'Canopy Reach': { te: 'చెట్టు ఎత్తు', hi: 'पौधे की ऊँचाई' },
    'Root Depth': { te: 'వేర్ల లోతు', hi: 'जड़ की गहराई' },
    'Replay Journey': { te: 'మళ్ళీ చూడండి', hi: 'फिर से देखें' },
    'Continue Exploring': { te: 'కొనసాగించండి', hi: 'आगे देखें' },

    // Login Page (login.html)
    'NAMASKARAM // TELANGANA': { te: 'నమస్కారం // తెలంగాణ', hi: 'नमस्कार // तेलंगाना' },
    'GREET': { te: 'పలకరింపు', hi: 'अभिवादन' },
    'SIGN IN': { te: 'సైన్ ఇన్', hi: 'साइन इन' },
    'CREATE ACCOUNT': { te: 'కొత్త ఖాతా', hi: 'खाता बनाएँ' },
    'FULL NAME': { te: 'పూర్తి పేరు', hi: 'पूरा नाम' },
    'e.g., Ramesh Reddy': { te: 'ఉదా: రమేష్ రెడ్డి', hi: 'जैसे: रमेश शर्मा' },
    'DEMO CREDENTIALS': { te: 'డెమో వివరాలు', hi: 'डेमो विवरण' },
    'MYSQL 8 + 22-CROP RANDOM FOREST': { te: 'MySQL 8 + 22-పంటల రాండమ్ ఫారెస్ట్', hi: 'MySQL 8 + 22-फ़सल रैंडम फ़ॉरेस्ट' },
    'PBKDF2 SECURED': { te: 'PBKDF2 సురక్షితం', hi: 'PBKDF2 सुरक्षित' },
    'VERIFYING ACCESS...': { te: 'ప్రవేశాన్ని తనిఖీ చేస్తోంది...', hi: 'पहुँच की जाँच हो रही है...' },
    'VALIDATING CROPSENSE PROFILE': { te: 'క్రాప్‌సెన్స్ ప్రొఫైల్ తనిఖీ', hi: 'क्रॉपसेंस प्रोफ़ाइल सत्यापन' },
    'LOADING 22-CROP ML ENGINE...': { te: '22-పంటల ML ఇంజిన్ లోడ్ అవుతోంది...', hi: '22-फ़सल ML इंजन लोड हो रहा है...' },
    'INITIALIZING RANDOM FOREST MODEL': { te: 'రాండమ్ ఫారెస్ట్ మోడల్ సిద్ధం చేస్తోంది', hi: 'रैंडम फ़ॉरेस्ट मॉडल शुरू हो रहा है' },
    'SYNCING SOIL NPK & WEATHER...': { te: 'నేల NPK & వాతావరణం సింక్ అవుతోంది...', hi: 'मिट्टी NPK व मौसम सिंक हो रहा है...' },
    'BACK TO HOME': { te: 'హోమ్‌కు వెళ్ళండి', hi: 'होम पर वापस जाएँ' },
    'CROP RECOMMENDATION': { te: 'పంట సిఫార్సు', hi: 'फ़सल सिफ़ारिश' },
    'OPEN USER DASHBOARD →': { te: 'యూజర్ డ్యాష్‌బోర్డ్ తెరవండి →', hi: 'यूज़र डैशबोर्ड खोलें →' },
    'OPEN ADMIN CONSOLE →': { te: 'అడ్మిన్ కన్సోల్ తెరవండి →', hi: 'एडमिन कंसोल खोलें →' },
    'OPEN CROP RECOMMENDATION →': { te: 'పంట సిఫార్సు తెరవండి →', hi: 'फ़सल सिफ़ारिश खोलें →' },
    'OPEN AI CROP SEARCH →': { te: 'AI పంట శోధన తెరవండి →', hi: 'AI फ़सल खोज खोलें →' },
    'AUDIO: OFF': { te: 'ఆడియో: ఆఫ్', hi: 'ऑडियो: बंद' },
    'AUDIO: ON': { te: 'ఆడియో: ఆన్', hi: 'ऑडियो: चालू' },

    // Crop Recommendation Page (crop-recommendation.html)
    'Crop recommendation engine': { te: 'పంట సిఫార్సు ఇంజిన్', hi: 'फ़सल सिफ़ारिश इंजन' },
    'Choose the right crop for your field.': { te: 'మీ పొలానికి సరైన పంటను ఎంచుకోండి.', hi: 'अपने खेत के लिए सही फ़सल चुनें।' },
    'Plan your next harvest of': { te: 'మీ తదుపరి పంటను ప్రణాళిక చేయండి:', hi: 'अपनी अगली फ़सल की योजना बनाएँ:' },
    'Watch crops sprout, grow and ripen on a living 3D field. Enter your 7 soil and climate values to predict the best 3 crops, then continue to AI Crop Search for growing and planning steps.': { te: '3D పొలంలో పంటలు మొలకెత్తి పెరగడం చూడండి. మీ 7 నేల & వాతావరణ విలువలు నమోదు చేసి ఉత్తమ 3 పంటలను తెలుసుకోండి, ఆపై సాగు వివరాలకు AI పంట శోధనకు వెళ్ళండి.', hi: 'जीवंत 3D खेत पर फ़सलों को उगते और पकते देखें। अपने 7 मिट्टी व मौसम मान दर्ज कर शीर्ष 3 फ़सलें जानें, फिर खेती योजना के लिए AI फ़सल खोज पर जाएँ।' },
    'Start predicting ↓': { te: 'అంచనా మొదలుపెట్టండి ↓', hi: 'अनुमान शुरू करें ↓' },
    'Top 3 ranked crops': { te: 'టాప్ 3 పంటలు', hi: 'शीर्ष 3 फ़सलें' },
    'pH 0–14 · Temp 0–100°C': { te: 'pH 0–14 · ఉష్ణోగ్రత 0–100°C', hi: 'pH 0–14 · तापमान 0–100°C' },
    'Unlimited nutrient inputs': { te: 'పరిమితి లేని పోషక ఇన్పుట్లు', hi: 'असीमित पोषक इनपुट' },
    'Soil & climate measurements': { te: 'నేల & వాతావరణ కొలతలు', hi: 'मिट्टी और जलवायु माप' },
    'Seven parameters': { te: 'ఏడు అంశాలు', hi: 'सात पैरामीटर' },
    'Enter soil and weather values': { te: 'నేల, వాతావరణ విలువలు నమోదు చేయండి', hi: 'मिट्टी और मौसम के मान दर्ज करें' },
    'Leafy growth and chlorophyll': { te: 'ఆకుల పెరుగుదల మరియు పచ్చదనం', hi: 'पत्तों की वृद्धि और हरियाली' },
    'Roots, flowering, seed formation': { te: 'వేర్లు, పూత మరియు గింజల ఏర్పాటు', hi: 'जड़ें, फूल और बीज निर्माण' },
    'Water uptake, disease resistance': { te: 'నీటి శోషణ, తెగుళ్ళ నిరోధకత', hi: 'जल अवशोषण, रोग प्रतिरोधक क्षमता' },
    'Controls nutrient availability (0–14)': { te: 'పోషకాల లభ్యతను నియంత్రిస్తుంది (0–14)', hi: 'पोषक तत्वों की उपलब्धता तय करता है (0–14)' },
    'Matches crop thermal needs (0–100°C)': { te: 'పంట ఉష్ణోగ్రత అవసరాలకు సరిపోతుంది (0–100°C)', hi: 'फ़सल की तापमान ज़रूरत (0–100°C)' },
    'Dryland pulses vs humid tropics': { te: 'పొడి పప్పుధాన్యాలు vs తేమ పంటలు', hi: 'शुष्क दलहन बनाम आर्द्र फ़सलें' },
    'Separates arid crops from paddy': { te: 'మెట్ట పంటలను వరి నుండి వేరు చేస్తుంది', hi: 'शुष्क फ़सलों को धान से अलग करता है' },
    'Nitrogen': { te: 'నత్రజని (N)', hi: 'नाइट्रोजन (N)' },
    'Phosphorus': { te: 'భాస్వరం (P)', hi: 'फ़ॉस्फ़ोरस (P)' },
    'Potassium': { te: 'పొటాషియం (K)', hi: 'पोटैशियम (K)' },
    'Soil pH': { te: 'నేల pH', hi: 'मिट्टी का pH' },
    'Temperature': { te: 'ఉష్ణోగ్రత', hi: 'तापमान' },
    'Humidity': { te: 'తేమ శాతం', hi: 'आर्द्रता' },
    'Rainfall': { te: 'వర్షపాతం', hi: 'वर्षा' },
    'Unlimited': { te: 'పరిమితి లేదు', hi: 'असीमित' },
    'Get recommendation': { te: 'సిఫార్సు పొందండి', hi: 'सिफ़ारिश पाएँ' },
    'Analysing…': { te: 'విశ్లేషిస్తోంది…', hi: 'विश्लेषण हो रहा है…' },
    '🎤 Speak values': { te: '🎤 విలువలు చెప్పండి', hi: '🎤 मान बोलें' },
    '📊 History': { te: '📊 చరిత్ర', hi: '📊 इतिहास' },
    'Best 3 Crop Result': { te: 'టాప్ 3 పంట ఫలితం', hi: 'शीर्ष 3 फ़सल परिणाम' },
    'Ready': { te: 'సిద్ధం', hi: 'तैयार' },
    'confidence': { te: 'నమ్మకం', hi: 'विश्वास' },
    'Run analysis for top 3 crops': { te: 'టాప్ 3 పంటల కోసం విశ్లేషణ చేయండి', hi: 'शीर्ष 3 फ़सलों के लिए विश्लेषण करें' },
    'Best #1 match · See Best 3 Crops below': { te: 'ఉత్తమ #1 పంట · క్రింద టాప్ 3 పంటలు చూడండి', hi: 'सर्वोत्तम #1 विकल्प · नीचे शीर्ष 3 फ़सलें देखें' },
    'ML model · Saved to MySQL': { te: 'ML మోడల్ · MySQL లో సేవ్ అయింది', hi: 'ML मॉडल · MySQL में सहेजा गया' },
    'ML model output': { te: 'ML మోడల్ ఫలితం', hi: 'ML मॉडल परिणाम' },
    'Demo estimate': { te: 'డెమో అంచనా', hi: 'डेमो अनुमान' },
    'Best 3 Predicted Crops (click any to grow & select plan)': { te: 'టాప్ 3 అంచనా పంటలు (3D పెరుగుదలకు క్లిక్ చేయండి)', hi: 'शीर्ष 3 अनुमानित फ़सलें (उगाने व चुनने के लिए क्लिक करें)' },
    'Field vs crop profile': { te: 'మీ పొలం vs ఆదర్శ పంట', hi: 'आपका खेत बनाम आदर्श फ़सल' },
    'Your field': { te: 'మీ పొలం', hi: 'आपका खेत' },
    'Recent MySQL Crop Predictions': { te: 'ఇటీవలి MySQL పంట అంచనాలు', hi: 'हाल के MySQL फ़सल अनुमान' },
    'Close': { te: 'మూసివేయండి', hi: 'बंद करें' },
    'Soil': { te: 'నేల', hi: 'मिट्टी' },
    'Rain': { te: 'వర్షం', hi: 'बारिश' },
    'Harvest': { te: 'కోత', hi: 'कटाई' },
    '🌰 Seed': { te: '🌰 విత్తనం', hi: '🌰 बीज' },
    '🌱 Sprout': { te: '🌱 మొలక', hi: '🌱 अंकुर' },
    '🌿 Growing': { te: '🌿 ఎదుగుతోంది', hi: '🌿 बढ़ रही है' },
    '🌸 Fruiting': { te: '🌸 పూత / కాయ', hi: '🌸 फल आ रहे हैं' },
    '🍎 Ready to eat': { te: '🍎 పండినది', hi: '🍎 पककर तैयार' },
    '🧺 Harvest': { te: '🧺 కోత సమయం', hi: '🧺 कटाई' },

    // AI Crop Search (ai-crop-search.html)
    'AI Crop Search · Complete Growing & Planning Suite': { te: 'AI పంట శోధన · పూర్తి సాగు & ప్రణాళిక', hi: 'AI फ़सल खोज · संपूर्ण खेती व योजना' },
    '🔍 Search 22 crops (e.g. rice, coffee)...': { te: '🔍 22 పంటలలో వెతకండి (ఉదా: వరి, కాఫీ)...', hi: '🔍 22 फ़सलों में खोजें (जैसे: धान, कॉफ़ी)...' },
    '🔊 Voice Briefing': { te: '🔊 వాయిస్ వివరణ', hi: '🔊 आवाज़ में सुनें' },
    '📄 Export Plan': { te: '📄 ప్రణాళిక PDF', hi: '📄 योजना एक्सपोर्ट करें' },
    'RF Test Accuracy': { te: 'RF పరీక్ష ఖచ్చితత్వం', hi: 'RF टेस्ट सटीकता' },
    '2,200 rows · 22 crops': { te: '2,200 వరుసలు · 22 పంటలు', hi: '2,200 पंक्तियाँ · 22 फ़सलें' },
    '5-Fold GridSearchCV': { te: '5-ఫోల్డ్ GridSearchCV', hi: '5-फ़ोल्ड GridSearchCV' },
    '100 trees · depth 10': { te: '100 చెట్లు · లోతు 10', hi: '100 पेड़ · गहराई 10' },
    'Field N · P · K': { te: 'పొలం N · P · K', hi: 'खेत N · P · K' },
    'mg/kg live input': { te: 'mg/kg లైవ్ ఇన్పుట్', hi: 'mg/kg लाइव इनपुट' },
    'Balanced uptake': { te: 'సమతుల్య పోషణ', hi: 'संतुलित अवशोषण' },
    'Optimal uptake range': { te: 'ఆదర్శ పోషక పరిధి', hi: 'आदर्श पोषक सीमा' },
    'Acidic · Add lime': { te: 'ఆమ్లత్వం · సున్నం వేయండి', hi: 'अम्लीय · चूना डालें' },
    'Alkaline · Add gypsum': { te: 'క్షారత్వం · జిప్సం వేయండి', hi: 'क्षारीय · जिप्सम डालें' },
    'Rainfall & Season': { te: 'వర్షపాతం & సీజన్', hi: 'वर्षा और मौसम' },
    '📋 Cultivation Blueprint': { te: '📋 సాగు ప్రణాళిక', hi: '📋 खेती की रूपरेखा' },
    '🚁 Modern Tech & Benefits': { te: '🚁 ఆధునిక సాంకేతికత & లాభాలు', hi: '🚁 आधुनिक तकनीक और लाभ' },
    '🛒 Precision Input Kit': { te: '🛒 ఖచ్చితమైన సామగ్రి కిట్', hi: '🛒 सटीक इनपुट किट' },
    '📊 Field Fit & What-If': { te: '📊 పొలం సరిపోలిక & What-If', hi: '📊 खेत मिलान व What-If' },
    'Tailored Procurement Checklist': { te: 'పొలానికి కావాల్సిన సామగ్రి జాబితా', hi: 'आवश्यक सामग्री की जाँच सूची' },
    'Model Architecture': { te: 'మోడల్ నిర్మాణం', hi: 'मॉडल संरचना' },
    'Best Hyperparameters': { te: 'ఉత్తమ హైపర్‌పారామీటర్లు', hi: 'सर्वोत्तम हाइपरपैरामीटर' },
    'Validation Split': { te: 'వాలిడేషన్ విభజన', hi: 'सत्यापन विभाजन' },
    'Feature Importances (cropRF.pkl)': { te: 'అంశాల ప్రాముఖ్యత (cropRF.pkl)', hi: 'फ़ीचर महत्व (cropRF.pkl)' },
    'Live Field vs. Ideal Crop Profile': { te: 'మీ పొలం vs ఆదర్శ పంట ప్రొఫైల్', hi: 'आपका खेत बनाम आदर्श फ़सल प्रोफ़ाइल' },
    'Parameter': { te: 'అంశం', hi: 'पैरामीटर' },
    'Your Field': { te: 'మీ పొలం', hi: 'आपका खेत' },
    'Ideal Target': { te: 'ఆదర్శ లక్ష్యం', hi: 'आदर्श लक्ष्य' },
    'Status': { te: 'స్థితి', hi: 'स्थिति' },
    'Nitrogen (N)': { te: 'నత్రజని (N)', hi: 'नाइट्रोजन (N)' },
    'Phosphorus (P)': { te: 'భాస్వరం (P)', hi: 'फ़ॉस्फ़ोरस (P)' },
    'Potassium (K)': { te: 'పొటాషియం (K)', hi: 'पोटैशियम (K)' },
    'Optimal': { te: 'సరిగ్గా ఉంది', hi: 'उत्तम' },
    'Balanced': { te: 'సమతుల్యం', hi: 'संतुलित' },
    'Adjust pH': { te: 'pH సర్దుబాటు చేయండి', hi: 'pH सुधारें' },
    'Suitable': { te: 'అనుకూలం', hi: 'उपयुक्त' },
    'Use Drip': { te: 'డ్రిప్ వాడండి', hi: 'ड्रिप सिंचाई अपनाएँ' },
    'Add Drainage': { te: 'నీటి పారుదల ఏర్పరచండి', hi: 'जल निकासी बनाएँ' },
    'On target': { te: 'సరైన స్థాయిలో ఉంది', hi: 'सही स्तर पर' },
    'Your Field vs Ideal Range': { te: 'ఆదర్శ పరిధితో మీ పొలం పోలిక', hi: 'आदर्श सीमा से आपके खेत की तुलना' },
    'Field–Crop Fit & NPK Action': { te: 'పొలం–పంట అనుకూలత & NPK చర్య', hi: 'खेत–फ़सल फ़िट व NPK सलाह' },
    'What-If Rainfall Simulator': { te: 'What-If వర్షపాత సిమ్యులేటర్', hi: 'What-If वर्षा सिम्युलेटर' },
    'Move slider to test another rainfall level.': { te: 'వేరే వర్షపాతం వద్ద పంటను పరీక్షించడానికి స్లైడర్ జరపండి.', hi: 'अन्य वर्षा स्तर पर फ़सल जाँचने के लिए स्लाइडर चलाएँ।' },
    '💬 Share WhatsApp': { te: '💬 WhatsApp లో షేర్ చేయండి', hi: '💬 WhatsApp पर भेजें' },
    '🔊 Read Summary': { te: '🔊 సారాంశం వినండి', hi: '🔊 सारांश सुनें' },
    '✦ AI Agronomy Concierge': { te: '✦ AI వ్యవసాయ సహాయకుడు', hi: '✦ AI कृषि सलाहकार' },
    'CROPSENSE AI': { te: 'క్రాప్‌సెన్స్ AI', hi: 'क्रॉपसेंस AI' },
    '💧 Irrigation & drip': { te: '💧 నీటిపారుదల & డ్రిప్', hi: '💧 सिंचाई और ड्रिप' },
    '🧪 NPK & pH fix': { te: '🧪 NPK & pH సరిచేయడం', hi: '🧪 NPK और pH सुधार' },
    '🚁 High-ROI tech': { te: '🚁 లాభదాయక టెక్నాలజీ', hi: '🚁 अधिक लाभ की तकनीक' },
    '🛡️ Pest defense': { te: '🛡️ తెగుళ్ళ నివారణ', hi: '🛡️ कीट सुरक्षा' },
    '🌾 Harvest & price': { te: '🌾 కోత & మార్కెట్ ధర', hi: '🌾 कटाई और बाज़ार भाव' },
    'Ask about irrigation, NPK fertilizer, drones, seeds, harvest…': { te: 'నీరు, ఎరువులు, విత్తనాలు, తెగుళ్ళు లేదా లాభం గురించి అడగండి…', hi: 'सिंचाई, खाद, बीज, कीट या मुनाफ़े के बारे में पूछें…' },
    'Send': { te: 'పంపండి', hi: 'भेजें' },
    'Land Preparation & Soil Conditioning': { te: 'భూమి తయారీ & నేల శుద్ధి', hi: 'भूमि तैयारी और मिट्टी सुधार' },
    'Certified Seed & Precision Spacing': { te: 'సర్టిఫైడ్ విత్తనం & సరైన దూరం', hi: 'प्रमाणित बीज और सही दूरी' },
    'Smart Irrigation & Split Fertigation': { te: 'స్మార్ట్ నీటిపారుదల & ఎరువుల విభజన', hi: 'स्मार्ट सिंचाई और खाद प्रबंधन' },
    'Integrated Pest & Weed Management': { te: 'సమగ్ర తెగులు & కలుపు నియంత్రణ', hi: 'एकीकृत कीट और खरपतवार प्रबंधन' },
    'Harvest Timing & Value Capture': { te: 'కోత సమయం & మార్కెట్ రాబడి', hi: 'कटाई का समय और बेहतर लाभ' },

    // User Dashboard (dashboard.html)
    'Sign Out': { te: 'లాగ్ అవుట్', hi: 'लॉग आउट' },
    'Today': { te: 'ఈరోజు', hi: 'आज' },
    'Activity & Inputs': { te: 'కార్యకలాపాలు & ఇన్పుట్లు', hi: 'गतिविधि व इनपुट' },
    'Profile': { te: 'ప్రొఫైల్', hi: 'प्रोफ़ाइल' },
    'Your Field Values': { te: 'మీ పొలం విలువలు', hi: 'आपके खेत के मान' },
    'Edit Inputs →': { te: 'విలువలు మార్చండి →', hi: 'मान बदलें →' },
    'Soil pH ': { te: 'నేల pH ', hi: 'मिट्टी pH ' },
    'Your Latest Prediction': { te: 'మీ ఇటీవలి పంట అంచనా', hi: 'आपका नवीनतम अनुमान' },
    'No prediction yet': { te: 'ఇంకా అంచనా లేదు', hi: 'अभी कोई अनुमान नहीं' },
    'Enter soil & climate parameters to get your Best-3 recommendation.': { te: 'టాప్-3 పంటల కోసం మీ నేల & వాతావరణ విలువలు నమోదు చేయండి.', hi: 'शीर्ष 3 सिफ़ारिश के लिए मिट्टी व मौसम के मान दर्ज करें।' },
    'Open Crop Recommendation →': { te: 'పంట సిఫార్సు తెరవండి →', hi: 'फ़सल सिफ़ारिश खोलें →' },
    'Your Inputs & Recent Activity': { te: 'మీ ఇన్పుట్లు & ఇటీవలి చరిత్ర', hi: 'आपके इनपुट व हाल की गतिविधि' },
    'View Full History →': { te: 'పూర్తి చరిత్ర చూడండి →', hi: 'पूरा इतिहास देखें →' },
    'Regional Crop Advisories': { te: 'ప్రాంతీయ పంట సలహాలు', hi: 'क्षेत्रीय फ़सल सलाह' },
    '↻ Refresh': { te: '↻ రిఫ్రెష్', hi: '↻ रिफ़्रेश' },
    'Your Soil & Climate Values': { te: 'మీ నేల & వాతావరణ విలువలు', hi: 'आपकी मिट्टी व मौसम के मान' },
    'EDIT': { te: 'మార్చండి', hi: 'बदलें' },
    'No prior activity recorded for this account yet.': { te: 'ఈ ఖాతాలో ఇంకా మునుపటి కార్యకలాపాలు లేవు.', hi: 'इस खाते में अभी तक कोई पिछली गतिविधि नहीं है।' },
    'Your Activity & Input History': { te: 'మీ కార్యకలాపాలు & ఇన్పుట్ చరిత్ర', hi: 'आपकी गतिविधि और इनपुट इतिहास' },
    'All': { te: 'అన్నీ', hi: 'सभी' },
    'Predictions': { te: 'అంచనాలు', hi: 'अनुमान' },
    'Inputs': { te: 'ఇన్పుట్లు', hi: 'इनपुट' },
    'AI Q&A': { te: 'AI ప్రశ్నలు', hi: 'AI प्रश्न-उत्तर' },
    'No history yet for this account. Enter soil values, predict crops, or ask AI Crop Search.': { te: 'ఈ ఖాతాకు ఇంకా చరిత్ర లేదు. నేల విలువలు నమోదు చేసి పంటను అంచనా వేయండి.', hi: 'इस खाते के लिए अभी कोई इतिहास नहीं है। मिट्टी के मान दर्ज कर फ़सल अनुमान लगाएँ।' },
    'Account Profile': { te: 'ఖాతా ప్రొఫైల్', hi: 'खाता प्रोफ़ाइल' },
    'Region': { te: 'ప్రాంతం', hi: 'क्षेत्र' },
    'Sign Out of Account': { te: 'ఖాతా నుండి లాగ్ అవుట్ అవ్వండి', hi: 'खाते से लॉग आउट करें' },
    'Admin Operations Suite': { te: 'అడ్మిన్ ఆపరేషన్స్ సూట్', hi: 'एडमिन ऑपरेशन्स सूट' },
    '🛡️ Admin Overview': { te: '🛡️ అడ్మిన్ ఓవర్‌వ్యూ', hi: '🛡️ एडमिन अवलोकन' },
    '🧠 ML Model Console': { te: '🧠 ML మోడల్ కన్సోల్', hi: '🧠 ML मॉडल कंसोल' },
    '⚡ API & Live Health': { te: '⚡ API & లైవ్ స్థితి', hi: '⚡ API व लाइव स्थिति' },
    '🌾 Edit 22 Crop Details': { te: '🌾 22 పంటల వివరాలు మార్చండి', hi: '🌾 22 फ़सल विवरण संपादित करें' },

    // Admin Pages (admin*.html)
    'CROPSENSE ADMIN SUITE · MYSQL 8.0': { te: 'క్రాప్‌సెన్స్ అడ్మిన్ సూట్ · MYSQL 8.0', hi: 'क्रॉपसेंस एडमिन सूट · MYSQL 8.0' },
    'Admin Operations Hub': { te: 'అడ్మిన్ ఆపరేషన్స్ హబ్', hi: 'एडमिन ऑपरेशन्स हब' },
    'ML Model Details & Diagnostics': { te: 'ML మోడల్ వివరాలు & పరీక్షలు', hi: 'ML मॉडल विवरण व परीक्षण' },
    'API Details & Live Working Condition': { te: 'API వివరాలు & లైవ్ పనితీరు స్థితి', hi: 'API विवरण व लाइव कार्य स्थिति' },
    'In-Depth 22-Crop Editor': { te: 'సమగ్ర 22-పంటల ఎడిటర్', hi: 'विस्तृत 22-फ़सल संपादक' },
    'Farmer View →': { te: 'రైతు డ్యాష్‌బోర్డ్ →', hi: 'किसान दृश्य →' },
    '🛡️ Overview & Advisories': { te: '🛡️ ఓవర్‌వ్యూ & సలహాలు', hi: '🛡️ अवलोकन व सलाह' },
    '🧠 ML Model Details': { te: '🧠 ML మోడల్ వివరాలు', hi: '🧠 ML मॉडल विवरण' },
    '⚡ API & Live Condition': { te: '⚡ API & లైవ్ స్థితి', hi: '⚡ API व लाइव स्थिति' },
    '🌾 22-Crop Editor': { te: '🌾 22-పంటల ఎడిటర్', hi: '🌾 22-फ़सल संपादक' },
    'Registered Users': { te: 'నమోదైన వినియోగదారులు', hi: 'पंजीकृत उपयोगकर्ता' },
    'Farmer Crops Catalog': { te: 'రైతు పంటల జాబితా', hi: 'किसान फ़सल सूची' },
    'Saved Predictions': { te: 'సేవ్ చేసిన అంచనాలు', hi: 'सहेजे गए अनुमान' },
    'AI Q&A Consults': { te: 'AI ప్రశ్న-జవాబులు', hi: 'AI प्रश्नोत्तर लॉग' },
    'ML Engine Diagnostics': { te: 'ML ఇంజిన్ విశ్లేషణ', hi: 'ML इंजन जाँच' },
    'Open ML Model Console →': { te: 'ML మోడల్ కన్సోల్ తెరవండి →', hi: 'ML मॉडल कंसोल खोलें →' },
    'API & Working Condition': { te: 'API & పనితీరు స్థితి', hi: 'API और कार्य स्थिति' },
    'Open API & Live Condition →': { te: 'API & లైవ్ స్థితి తెరవండి →', hi: 'API व लाइव स्थिति खोलें →' },
    'Open 22-Crop Editor →': { te: '22-పంటల ఎడిటర్ తెరవండి →', hi: '22-फ़सल संपादक खोलें →' },
    'Publish Regional Crop Advisory': { te: 'ప్రాంతీయ పంట సలహా ప్రచురించండి', hi: 'क्षेत्रीय फ़सल सलाह प्रकाशित करें' },
    'Updates Farmer Dashboard': { te: 'రైతు డ్యాష్‌బోర్డ్‌లో మారుతుంది', hi: 'किसान डैशबोर्ड पर अपडेट होता है' },
    'Crop': { te: 'పంట', hi: 'फ़सल' },
    'Health Status': { te: 'ఆరోగ్య స్థితి', hi: 'स्वास्थ्य स्थिति' },
    'Advisory Message for Farmers': { te: 'రైతుల కోసం సలహా సందేశం', hi: 'किसानों के लिए सलाह संदेश' },
    'Publish Advisory': { te: 'సలహా ప్రచురించండి', hi: 'सलाह प्रकाशित करें' },
    'Agronomy Field Teams': { te: 'వ్యవసాయ క్షేత్ర జట్లు', hi: 'कृषि क्षेत्रीय टीमें' },
    'Team Name': { te: 'జట్టు పేరు', hi: 'टीम का नाम' },
    'Lead Agronomist': { te: 'ప్రధాన వ్యవసాయ అధికారి', hi: 'प्रमुख कृषि विशेषज्ञ' },
    'Active Status': { te: 'క్రియాశీల స్థితి', hi: 'सक्रिय स्थिति' },
    'Add Team': { te: 'జట్టు జోడించండి', hi: 'टीम जोड़ें' },
    'Recent Predictions (All Farmers)': { te: 'ఇటీవలి అంచనాలు (అందరు రైతులు)', hi: 'हाल के अनुमान (सभी किसान)' },
    'Recent AI Crop Search Questions': { te: 'ఇటీవలి AI పంట శోధన ప్రశ్నలు', hi: 'हाल के AI फ़सल खोज प्रश्न' },
    'User': { te: 'యూజర్', hi: 'उपयोगकर्ता' },
    'Confidence': { te: 'నమ్మకం', hi: 'विश्वास' },
    'Soil / Rain': { te: 'నేల / వర్షం', hi: 'मिट्टी / वर्षा' },
    'Time': { te: 'సమయం', hi: 'समय' },
    'Question': { te: 'ప్రశ్న', hi: 'प्रश्न' },
    'Engine': { te: 'ఇంజిన్', hi: 'इंजन' },
    'Test Accuracy': { te: 'పరీక్ష ఖచ్చితత్వం', hi: 'टेस्ट सटीकता' },
    'Crop Classes & Features': { te: 'పంట వర్గాలు & అంశాలు', hi: 'फ़सल वर्ग व फ़ीचर' },
    'Load Condition': { te: 'లోడ్ స్థితి', hi: 'लोड स्थिति' },
    'Hyperparameters & Estimator Config': { te: 'హైపర్‌పారామీటర్లు & మోడల్ సెట్టింగ్స్', hi: 'हाइपरपैरामीटर और मॉडल विन्यास' },
    'Feature Importance Weights': { te: 'అంశాల ప్రాముఖ్యత బరువులు', hi: 'फ़ीचर महत्व भार' },
    'Training Dataset Feature Bounds (2,200 Samples)': { te: 'శిక్షణ డేటా పరిధులు (2,200 నమూనాలు)', hi: 'प्रशिक्षण डेटा सीमा (2,200 नमूने)' },
    'Interactive ML Prediction Sandbox': { te: 'ఇంటరాక్టివ్ ML అంచనా పరీక్ష', hi: 'इंटरैक्टिव ML अनुमान परीक्षण' },
    'Run ML Test': { te: 'ML పరీక్ష నడపండి', hi: 'ML परीक्षण चलाएँ' },
    'All 22 Trained Crop Classes': { te: 'అన్ని 22 శిక్షణ పొందిన పంటలు', hi: 'सभी 22 प्रशिक्षित फ़सल वर्ग' },
    'System Condition': { te: 'సిస్టమ్ స్థితి', hi: 'सिस्टम स्थिति' },
    'MySQL 8.0 Engine': { te: 'MySQL 8.0 ఇంజిన్', hi: 'MySQL 8.0 इंजन' },
    'ML Model Service': { te: 'ML మోడల్ సేవ', hi: 'ML मॉडल सेवा' },
    'Runtime Environment': { te: 'రన్‌టైమ్ వాతావరణం', hi: 'रनटाइम वातावरण' },
    'MySQL 8.0 Database Schema & Row Counts': { te: 'MySQL 8.0 డేటాబేస్ & పట్టిక గణనలు', hi: 'MySQL 8.0 डेटाबेस व तालिका पंक्तियाँ' },
    'Verify Schema': { te: 'స్కీమా తనిఖీ', hi: 'स्कीमा जाँचें' },
    'Live API Endpoint Probe': { te: 'లైవ్ API ఎండ్‌పాయింట్ పరీక్ష', hi: 'लाइव API एंडपॉइंट जाँच' },
    '⚡ Ping All Endpoints': { te: '⚡ అన్ని API లను పరీక్షించండి', hi: '⚡ सभी एंडपॉइंट जाँचें' },
    'Complete CropSense REST API Reference': { te: 'పూర్తి CropSense REST API పట్టిక', hi: 'संपूर्ण CropSense REST API सूची' },
    '22 Farmer Crops': { te: '22 రైతు పంటలు', hi: '22 किसान फ़सलें' },
    '🔍 Filter rice, coffee, mango…': { te: '🔍 వరి, కాఫీ, మామిడి వెతకండి…', hi: '🔍 धान, कॉफ़ी, आम खोजें…' },
    'Editing Live Farmer Content': { te: 'లైవ్ రైతు సమాచారాన్ని సవరించండి', hi: 'लाइव किसान सामग्री संपादित करें' },
    'Open on Farmer AI Page →': { te: 'రైతు AI పేజీలో చూడండి →', hi: 'किसान AI पृष्ठ पर देखें →' },
    'Save Changes to MySQL →': { te: 'మార్పులను MySQL లో సేవ్ చేయండి →', hi: 'बदलाव MySQL में सहेजें →' },
    '1 · Agronomy Plan & Cultivation Guide (Displayed on AI Crop Search Stages & Kit)': { te: '1 · సాగు ప్రణాళిక & మార్గదర్శి (రైతు AI పేజీ దశలలో కనిపిస్తుంది)', hi: '1 · खेती योजना व मार्गदर्शिका (किसान AI पृष्ठ पर दिखती है)' },
    '2 · Ideal Soil & Weather Targets (Synced with Farmer Radar Profile & Fit Comparison)': { te: '2 · ఆదర్శ నేల & వాతావరణ లక్ష్యాలు (రైతు రాడార్ & పోలికలో మారుతుంది)', hi: '2 · आदर्श मिट्टी व मौसम लक्ष्य (किसान रडार व तुलना में अपडेट)' },
    'Cropping Season': { te: 'సాగు సీజన్', hi: 'खेती का मौसम' },
    'Duration / Cycle': { te: 'పంట కాలం / వ్యవధి', hi: 'अवधि / चक्र' },
    'Seed / Planting Rate': { te: 'విత్తన మోతాదు', hi: 'बीज / रोपण दर' },
    'Row & Plant Spacing': { te: 'మొక్కల మధ్య దూరం', hi: 'पौधे और कतार की दूरी' },
    'Modern Smart Tech Category': { te: 'ఆధునిక టెక్నాలజీ వర్గం', hi: 'आधुनिक तकनीक श्रेणी' },
    'Water & Irrigation Method': { te: 'నీటిపారుదల పద్ధతి', hi: 'सिंचाई और जल विधि' },
    'Pest & Disease Management (IPM)': { te: 'తెగులు & వ్యాధి నియంత్రణ (IPM)', hi: 'कीट व रोग प्रबंधन (IPM)' },
    'Harvest Timing & Readiness Cue': { te: 'కోత సమయం & గుర్తులు', hi: 'कटाई समय और संकेत' },
    'Live Farmer Page Preview (What Farmers See)': { te: 'రైతు పేజీలో కనిపించే ప్రత్యక్ష నమూనా', hi: 'किसान पृष्ठ का लाइव पूर्वावलोकन' },
    'Ideal N (mg/kg)': { te: 'ఆదర్శ N (mg/kg)', hi: 'आदर्श N (mg/kg)' },
    'Ideal P (mg/kg)': { te: 'ఆదర్శ P (mg/kg)', hi: 'आदर्श P (mg/kg)' },
    'Ideal K (mg/kg)': { te: 'ఆదర్శ K (mg/kg)', hi: 'आदर्श K (mg/kg)' },
    'Ideal Soil pH (0–14)': { te: 'ఆదర్శ నేల pH (0–14)', hi: 'आदर्श मिट्टी pH (0–14)' },
    'Ideal Temp (°C)': { te: 'ఆదర్శ ఉష్ణోగ్రత (°C)', hi: 'आदर्श तापमान (°C)' },
    'Ideal Humidity (%)': { te: 'ఆదర్శ తేమ (%)', hi: 'आदर्श आर्द्रता (%)' },
    'Ideal Rainfall (mm)': { te: 'ఆదర్శ వర్షపాతం (mm)', hi: 'आदर्श वर्षा (mm)' }
  };

  function translateCrop(name, lang) {
    const key = String(name || '').trim().toLowerCase();
    if (!lang || lang === 'en') return name;
    const hit = CROP_NAMES[key];
    return hit && hit[lang] ? hit[lang] : name;
  }

  function translateDynamic(rawEn, lang) {
    if (!rawEn || lang === 'en') return rawEn;
    const leading = rawEn.match(/^(\s*)/)[0];
    const trailing = rawEn.match(/(\s*)$/)[0];
    const trimmed = rawEn.slice(leading.length, rawEn.length - trailing.length);
    if (!trimmed) return rawEn;

    if (PHRASES[trimmed] && PHRASES[trimmed][lang]) {
      return leading + PHRASES[trimmed][lang] + trailing;
    }

    // Check case-insensitive crop name match or emoji + crop name (e.g. "🌾 Rice")
    const emojiCrop = /^([\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\s]+)(.+)$/u.exec(trimmed);
    if (emojiCrop && CROP_NAMES[emojiCrop[2].trim().toLowerCase()]) {
      const prefix = emojiCrop[1];
      const cn = translateCrop(emojiCrop[2].trim(), lang);
      return leading + prefix + cn + trailing;
    }
    if (CROP_NAMES[trimmed.toLowerCase()]) {
      return leading + translateCrop(trimmed, lang) + trailing;
    }

    let m;
    // Greetings: "Good Morning, Farmer"
    if ((m = /^(Good Morning|Good Afternoon|Good Evening),\s*(.+)$/i.exec(trimmed))) {
      const gMap = {
        te: { 'good morning': 'శుభోదయం', 'good afternoon': 'శుభ మధ్యాహ్నం', 'good evening': 'శుభ సాయంత్రం' },
        hi: { 'good morning': 'सुप्रभात', 'good afternoon': 'नमस्कार', 'good evening': 'शुभ संध्या' }
      };
      return leading + (gMap[lang][m[1].toLowerCase()] || m[1]) + ', ' + m[2] + trailing;
    }
    // "Executive Cultivation Plan: Rice" or trailing "Plan: "
    if ((m = /^Executive Cultivation Plan:\s*(.+)$/i.exec(trimmed))) {
      const c = translateCrop(m[1], lang);
      return leading + (lang === 'te' ? `సమగ్ర సాగు ప్రణాళిక: ${c}` : `कार्यकारी खेती योजना: ${c}`) + trailing;
    }
    if (trimmed === 'Executive Cultivation Plan:') {
      return leading + (lang === 'te' ? 'సమగ్ర సాగు ప్రణాళిక:' : 'कार्यकारी खेती योजना:') + trailing;
    }
    // "Next: Growth & Plan for Rice →"
    if ((m = /^Next:\s*Growth & Plan for\s+(.+?)\s*→$/i.exec(trimmed))) {
      const c = translateCrop(m[1], lang);
      return leading + (lang === 'te' ? `తదుపరి: ${c} పెరుగుదల & ప్రణాళిక →` : `अगला: ${c} की खेती व योजना →`) + trailing;
    }
    // "Open rice in AI Crop Search →"
    if ((m = /^Open\s+(.+?)\s+in AI Crop Search\s*→$/i.exec(trimmed))) {
      const c = translateCrop(m[1], lang);
      return leading + (lang === 'te' ? `AI పంట శోధనలో ${c} తెరవండి →` : `AI फ़सल खोज में ${c} खोलें →`) + trailing;
    }
    // "Typical rice"
    if ((m = /^Typical\s+(.+)$/i.exec(trimmed))) {
      const c = translateCrop(m[1], lang);
      return leading + (lang === 'te' ? `ఆదర్శ ${c}` : `आदर्श ${c}`) + trailing;
    }
    // "#1 Best", "#2 Match", "#3 Match"
    if (trimmed === '#1 Best') return leading + (lang === 'te' ? '#1 ఉత్తమం' : '#1 सर्वोत्तम') + trailing;
    if (trimmed === '#2 Match' || trimmed === '#3 Match') {
      const n = trimmed.charAt(1);
      return leading + (lang === 'te' ? `#${n} ప్రత్యామ్నాయం` : `#${n} विकल्प`) + trailing;
    }
    // Kit counter: "0 / 6 Ready"
    if ((m = /^(\d+)\s*\/\s*(\d+)\s*Ready$/i.exec(trimmed))) {
      return leading + `${m[1]} / ${m[2]} ` + (lang === 'te' ? 'సిద్ధం' : 'तैयार') + trailing;
    }
    // Add 35 / High (+10)
    if ((m = /^Add\s+(\d+)$/i.exec(trimmed))) {
      return leading + (lang === 'te' ? `${m[1]} వేయండి` : `${m[1]} डालें`) + trailing;
    }
    if ((m = /^High\s*\((\+\d+)\)$/i.exec(trimmed))) {
      return leading + (lang === 'te' ? `అధికం (${m[1]})` : `अधिक (${m[1]})`) + trailing;
    }
    // Prediction: coffee
    if ((m = /^Prediction:\s*(.+)$/i.exec(trimmed))) {
      const c = translateCrop(m[1], lang);
      return leading + (lang === 'te' ? `అంచనా: ${c}` : `अनुमान: ${c}`) + trailing;
    }
    // "Stage 01 · Days 1–7" ... "Stage 05 · ..."
    if ((m = /^Stage\s+(\d+)\s*·\s*(.+)$/i.exec(trimmed))) {
      const lbl = lang === 'te' ? 'దశ' : 'चरण';
      return leading + `${lbl} ${m[1]} · ${m[2]}` + trailing;
    }
    // "N recorded item(s) for your account ..."
    if ((m = /^(\d+)\s+recorded item\(s\) for your account\s*\((\d+)\s+predictions\s*·\s*(\d+)\s+inputs\s*·\s*(\d+)\s+AI Q&A\)$/i.exec(trimmed))) {
      return leading + (lang === 'te'
        ? `మీ ఖాతాలో ${m[1]} నమోదులు (${m[2]} అంచనాలు · ${m[3]} ఇన్పుట్లు · ${m[4]} AI ప్రశ్నలు)`
        : `आपके खाते के ${m[1]} रिकॉर्ड (${m[2]} अनुमान · ${m[3]} इनपुट · ${m[4]} AI प्रश्न)`) + trailing;
    }
    // "Please sign in or create an account first to open X."
    if ((m = /^Please sign in or create an account first to open\s+(.+)\.$/i.exec(trimmed))) {
      const dest = (PHRASES[m[1]] && PHRASES[m[1]][lang]) || m[1];
      return leading + (lang === 'te' ? `${dest} తెరవడానికి దయచేసి ముందుగా సైన్ ఇన్ లేదా ఖాతా సృష్టించండి.` : `कृपया ${dest} खोलने के लिए पहले साइन इन करें या नया खाता बनाएँ।`) + trailing;
    }
    return rawEn;
  }

  let _applying = false;
  let _observer = null;
  const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEXTAREA', 'CODE', 'PRE']);

  function processSubtree(root, lang) {
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const p = node.parentElement;
        if (!p || SKIP_TAGS.has(p.tagName) || p.closest('#globalLangSelect, #mobileLangSelect, [data-no-i18n="1"]')) {
          return NodeFilter.FILTER_REJECT;
        }
        return node.nodeValue && node.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
      }
    });

    const nodes = [];
    let cur;
    while ((cur = walker.nextNode())) nodes.push(cur);

    for (const n of nodes) {
      const currentVal = n.nodeValue;
      if (n._csLastApplied !== undefined && currentVal !== n._csLastApplied) {
        // Application code dynamically wrote a fresh string; refresh its English source
        n._csEn = currentVal;
      } else if (n._csEn === undefined) {
        n._csEn = currentVal;
      }
      const target = lang === 'en' ? n._csEn : translateDynamic(n._csEn, lang);
      if (currentVal !== target) {
        n.nodeValue = target;
      }
      n._csLastApplied = target;
    }

    if (root.querySelectorAll) {
      root.querySelectorAll('input[placeholder], textarea[placeholder]').forEach(el => {
        if (el.closest('[data-no-i18n="1"]')) return;
        const ph = el.getAttribute('placeholder') || '';
        if (el.dataset.csLastPh !== undefined && ph !== el.dataset.csLastPh) {
          el.dataset.csEnPh = ph;
        } else if (el.dataset.csEnPh === undefined) {
          el.dataset.csEnPh = ph;
        }
        const enPh = el.dataset.csEnPh;
        const trPh = lang === 'en' ? enPh : (PHRASES[enPh] && PHRASES[enPh][lang]) || enPh;
        if (ph !== trPh) el.setAttribute('placeholder', trPh);
        el.dataset.csLastPh = trPh;
      });
    }
  }

  function apply(langCode) {
    const lang = ['en', 'te', 'hi'].includes(langCode) ? langCode : 'en';
    if (_applying || !document.body) return;
    _applying = true;
    try {
      document.documentElement.lang = lang;
      processSubtree(document.body, lang);
    } finally {
      _applying = false;
    }
  }

  let _mutTimer = null;
  function startObserver() {
    if (_observer || !document.body || !window.MutationObserver) return;
    _observer = new MutationObserver(() => {
      if (_applying) return;
      const curLang = (window.CropSenseShared && window.CropSenseShared.getLang && window.CropSenseShared.getLang()) || 'en';
      clearTimeout(_mutTimer);
      _mutTimer = setTimeout(() => apply(curLang), 40);
    });
    _observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  }

  function t(enText, langOverride) {
    const lang = langOverride || (window.CropSenseShared && window.CropSenseShared.getLang && window.CropSenseShared.getLang()) || 'en';
    return translateDynamic(enText, lang);
  }

  window.CropSenseI18n = {
    CROP_NAMES,
    PHRASES,
    translateCrop,
    translateDynamic,
    t,
    apply,
    startObserver
  };
})();
