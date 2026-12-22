"""Sample South Indian traditional & bridal jewellery catalogue and quiz data."""

CATEGORIES = [
    {
        "name": "Bridal Jewellery",
        "slug": "Bridal Jewellery",
        "subtitle": "Heirloom muhurtham adornments crafted for sacred vows",
        "image": "hero_jewellery.jpg",
    },
    {
        "name": "Temple Jewellery",
        "slug": "Temple Jewellery",
        "subtitle": "Sacred Lakshmi, peacock, and Nakshi sculpted treasures",
        "image": "temple_haram.jpg",
    },
    {
        "name": "Gold Jewellery",
        "slug": "Gold Jewellery",
        "subtitle": "22K BIS hallmarked South Indian classics",
        "image": "gold_necklace_classic.jpg",
    },
    {
        "name": "Antique Jewellery",
        "slug": "Antique Jewellery",
        "subtitle": "Rich heirloom matte patina with timeless regal depth",
        "image": "mango_mala.jpg",
    },
    {
        "name": "Necklace Sets",
        "slug": "Necklace Sets",
        "subtitle": "Chokers, kasu malas & layered statement suites",
        "image": "choker_necklace.jpg",
    },
    {
        "name": "Bangles",
        "slug": "Bangles",
        "subtitle": "Carved kadas, Kemp bangles & bridal stacks",
        "image": "antique_bangles.jpg",
    },
    {
        "name": "Earrings",
        "slug": "Earrings",
        "subtitle": "Temple jhumkas, chandbalis & mattel drops",
        "image": "jhumka_earrings.jpg",
    },
    {
        "name": "Mangalsutra",
        "slug": "Mangalsutra",
        "subtitle": "Auspicious thali chains honoring eternal union",
        "image": "mangalsutra_thali.jpg",
    },
    {
        "name": "Bridal Sets",
        "slug": "Bridal Sets",
        "subtitle": "Complete coordinated wedding ensembles",
        "image": "bridal_set.jpg",
    },
]

SAMPLE_PRODUCTS = [
    {
        "product_id": "GG-TH-101",
        "name": "Lakshmi Nakshi Temple Haram",
        "category": "Temple Jewellery",
        "price": 248500,
        "description": (
            "Hand-sculpted in deep-relief Nakshi technique, this grand 22K antique gold haram "
            "features Goddess Lakshmi seated on a blooming lotus flanked by royal elephants, "
            "accented with genuine Kemp rubies, emerald cabochons, and hand-strung pearl drops."
        ),
        "stock": 6,
        "image": "temple_haram.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 54.2,
        "finish": "Antique Temple Matte",
        "is_featured": True,
        "is_new_arrival": False,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-BS-102",
        "name": "Kanchipuram Royal Bridal Suite",
        "category": "Bridal Sets",
        "price": 685000,
        "description": (
            "Our signature five-piece South Indian wedding ensemble pairing a scalloped choker, "
            "long Lakshmi haram, carved peacock oddiyanam waist belt, temple jhumkas, and "
            "traditional maang tikka — finished in unified antique champagne gold."
        ),
        "stock": 3,
        "image": "bridal_set.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 148.0,
        "finish": "Heirloom Antique Gold",
        "is_featured": True,
        "is_new_arrival": True,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-GJ-103",
        "name": "Thanjavur Heritage Kasu Mala",
        "category": "Gold Jewellery",
        "price": 196000,
        "description": (
            "An iconic coin necklace crafted from 68 overlapping embossed Lakshmi gold coins "
            "threaded seamlessly for fluid collarbone drape. Inspired by Chola-era treasury "
            "ornaments cherished across Tamil Nadu and Andhra bridal trousseaus."
        ),
        "stock": 8,
        "image": "kasu_mala.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 42.6,
        "finish": "Lustrous Traditional Yellow Gold",
        "is_featured": True,
        "is_new_arrival": False,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-AJ-104",
        "name": "Madurai Kemp Manga Mala",
        "category": "Antique Jewellery",
        "price": 274000,
        "description": (
            "Classical mango-motif necklace symbolizing prosperity and grace, densely set with "
            "pigeon-blood Kemp rubies and emerald drops along sculpted paisley links. Finished "
            "with an adjustable silk dori tassel for effortless ceremonial layering."
        ),
        "stock": 5,
        "image": "mango_mala.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 60.4,
        "finish": "Deep Antique Red-Gold",
        "is_featured": True,
        "is_new_arrival": True,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-BG-105",
        "name": "Mayura Kemp Temple Kadas (Pair)",
        "category": "Bangles",
        "price": 142500,
        "description": (
            "A commanding pair of screw-clasp bridal kadas embossed with dancing peacocks and "
            "floret arches, lined with hand-cut crimson Kemp stones. Weighted for heirloom "
            "presence yet contoured smoothly inside for all-day wedding comfort."
        ),
        "stock": 10,
        "image": "antique_bangles.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 31.8,
        "finish": "Matte Antique Gold",
        "is_featured": True,
        "is_new_arrival": False,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-ER-106",
        "name": "Meenakshi Bell Jhumka Earrings",
        "category": "Earrings",
        "price": 68900,
        "description": (
            "Classic South Indian bell-domed jhumkas suspended from sculpted Lakshmi studs, "
            "encircled by delicate South Sea seed pearl clusters and ruby cabochons. Balanced "
            "with wide cushion backings for graceful festive wear."
        ),
        "stock": 14,
        "image": "jhumka_earrings.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 15.2,
        "finish": "Antique Temple Gold",
        "is_featured": True,
        "is_new_arrival": True,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-MS-107",
        "name": "Sumangali Lakshmi Thali Chain",
        "category": "Mangalsutra",
        "price": 118000,
        "description": (
            "A sacred 24-inch South Indian mangalsutra pairing an intricately carved Lakshmi "
            "thali pendant with classic gold beads, auspicious black beads, and warm coral "
            "accents. Crafted for timeless daily devotion and ceremonial pride."
        ),
        "stock": 11,
        "image": "mangalsutra_thali.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 26.5,
        "finish": "Radiant Yellow Gold",
        "is_featured": False,
        "is_new_arrival": True,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-NS-108",
        "name": "Nizam Kundan & Kemp Choker Set",
        "category": "Necklace Sets",
        "price": 184500,
        "description": (
            "A regal collar choker blending uncut Kundan brilliance with deep South Indian Kemp "
            "rubies and delicate pearl fringes. Comes complete with coordinating temple studs "
            "to frame Kanjeevaram and Gadwal silk weaves effortlessly."
        ),
        "stock": 7,
        "image": "choker_necklace.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 40.2,
        "finish": "Antique Champagne Gold",
        "is_featured": True,
        "is_new_arrival": True,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-BJ-109",
        "name": "Rajeshwari Peacock Oddiyanam",
        "category": "Bridal Jewellery",
        "price": 312000,
        "description": (
            "An heirloom bridal waist belt (vaddanam) intricately sculpted with twin royal "
            "peacocks framing a central temple arch, bordered with ruby flowers and swaying "
            "gold ghungroo pearls. Engineered with an extendable traditional clasp."
        ),
        "stock": 4,
        "image": "oddiyanam_belt.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 68.5,
        "finish": "Rich Antique Gold",
        "is_featured": True,
        "is_new_arrival": True,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-GJ-110",
        "name": "Padma Filigree Layered Necklace",
        "category": "Gold Jewellery",
        "price": 134000,
        "description": (
            "Feather-light yet luminous, this double-strand 22K yellow gold necklace unites "
            "openwork lotus medallions with tiny gold bead drops. Designed for intimate "
            "ceremonies, receptions, and timeless heirloom layering."
        ),
        "stock": 9,
        "image": "gold_necklace_classic.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 29.4,
        "finish": "High-Polish 22K Yellow Gold",
        "is_featured": False,
        "is_new_arrival": True,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-TH-111",
        "name": "Tirumala Ashtalakshmi Short Haram",
        "category": "Temple Jewellery",
        "price": 176500,
        "description": (
            "Celebrating the eight auspicious forms of Goddess Lakshmi, this sculpted short "
            "temple necklace adds sacred splendor to engagement and muhurtham attire. Crafted "
            "with hand-burnished recessed detailing and tiny emerald buds."
        ),
        "stock": 5,
        "image": "temple_haram.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 38.7,
        "finish": "Heritage Temple Patina",
        "is_featured": False,
        "is_new_arrival": False,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-BJ-112",
        "name": "Mysore Mahalakshmi Bridal Mala",
        "category": "Bridal Jewellery",
        "price": 228000,
        "description": (
            "Inspired by Mysore royal palace artistry, this stately bridal mala pairs overlapping "
            "coin links with sculpted lotus rosettes and ruby teardrops. Ideal for pairing "
            "between a tight Kemp choker and a waist-length temple haram."
        ),
        "stock": 4,
        "image": "kasu_mala.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 49.8,
        "finish": "Satin Antique Gold",
        "is_featured": False,
        "is_new_arrival": False,
        "is_best_seller": True,
        "is_visible": True,
    },
    {
        "product_id": "GG-AJ-113",
        "name": "Chettinad Gutta Pusalu Choker",
        "category": "Antique Jewellery",
        "price": 162000,
        "description": (
            "A beloved coastal Andhra and Chettinad classic crowned with cascading clusters of "
            "luminous pearl drops beneath antique Kemp medallions. Sits gracefully along the "
            "collarbone to illuminate ivory, crimson, and gold silk sarees."
        ),
        "stock": 6,
        "image": "choker_necklace.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 35.1,
        "finish": "Aged Antique Gold",
        "is_featured": False,
        "is_new_arrival": False,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-BG-114",
        "name": "Nakshatra Bridal Bangle Stack (Set of 4)",
        "category": "Bangles",
        "price": 212000,
        "description": (
            "A harmonized quartet pairing two slender ruby-studded Kemp bangles with two broad "
            "filigree nakshi kadas. Hand-calibrated sizing makes it effortless to wear alone or "
            "interleave with heirloom glass wedding bangles."
        ),
        "stock": 6,
        "image": "antique_bangles.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 46.2,
        "finish": "Warm Antique Matte",
        "is_featured": False,
        "is_new_arrival": True,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-ER-115",
        "name": "Kaveri Pearl-Drop Jhumkas",
        "category": "Earrings",
        "price": 56400,
        "description": (
            "Refined everyday-to-festive temple jhumkas crowned with blooming ruby florets and "
            "triple-tiered freshwater pearls. Thoughtfully proportioned for effortless wear "
            "across sangeet, muhurtham, and temple festival celebrations."
        ),
        "stock": 12,
        "image": "jhumka_earrings.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 12.6,
        "finish": "Soft Antique Gold",
        "is_featured": False,
        "is_new_arrival": False,
        "is_best_seller": False,
        "is_visible": True,
    },
    {
        "product_id": "GG-MS-116",
        "name": "Annapurna Coral & Gold Thali",
        "category": "Mangalsutra",
        "price": 94500,
        "description": (
            "Graceful short-to-mid length South Indian mangalsutra pairing traditional matte "
            "coral beads with a delicately embossed coin thali charm. Created to blend seamlessly "
            "with contemporary wardrobes and cherished bridal sarees alike."
        ),
        "stock": 10,
        "image": "mangalsutra_thali.jpg",
        "purity": "22K BIS Hallmarked (916)",
        "weight_grams": 21.0,
        "finish": "Luminous 22K Yellow Gold",
        "is_featured": False,
        "is_new_arrival": False,
        "is_best_seller": False,
        "is_visible": True,
    },
]

QUIZ_QUESTIONS = [
    {
        "id": "occasion",
        "number": 1,
        "question": "Which sacred celebration are you styling your heirloom jewellery for?",
        "options": [
            {"value": "muhurtham", "label": "Grand Muhurtham Wedding", "tag": "Bridal Sets"},
            {"value": "engagement", "label": "Engagement or Reception", "tag": "Necklace Sets"},
            {"value": "festival", "label": "Festive & Temple Rituals", "tag": "Temple Jewellery"},
            {"value": "everyday", "label": "Timeless Family Gatherings", "tag": "Gold Jewellery"},
        ],
    },
    {
        "id": "craft",
        "number": 2,
        "question": "Which traditional South Indian motif speaks most deeply to your heart?",
        "options": [
            {"value": "lakshmi", "label": "Goddess Lakshmi & Nakshi Temple Relief", "tag": "Temple Jewellery"},
            {"value": "mango", "label": "Manga Mala Paisley & Kemp Rubies", "tag": "Antique Jewellery"},
            {"value": "kasu", "label": "Classic Overlapping Gold Coins (Kasu)", "tag": "Gold Jewellery"},
            {"value": "peacock", "label": "Royal Peacock & Pearl Clusters", "tag": "Bridal Jewellery"},
        ],
    },
    {
        "id": "finish",
        "number": 3,
        "question": "Which gold finish complements your Kanjeevaram or silk wardrobe best?",
        "options": [
            {"value": "antique", "label": "Deep Heirloom Antique Matte Gold", "tag": "Antique Jewellery"},
            {"value": "yellow", "label": "Radiant High-Polish 22K Yellow Gold", "tag": "Gold Jewellery"},
            {"value": "kemp", "label": "Antique Gold with Crimson Kemp Stones", "tag": "Temple Jewellery"},
            {"value": "pearl", "label": "Champagne Gold with Soft Seed Pearls", "tag": "Necklace Sets"},
        ],
    },
    {
        "id": "silhouette",
        "number": 4,
        "question": "Which signature silhouette would complete your dream look first?",
        "options": [
            {"value": "haram", "label": "Layered Bridal Haram & Choker Suite", "tag": "Bridal Sets"},
            {"value": "bangles", "label": "Carved Temple Kadas & Bangle Stack", "tag": "Bangles"},
            {"value": "jhumkas", "label": "Bell-Domed Jhumkas with Pearl Drops", "tag": "Earrings"},
            {"value": "thali", "label": "Auspicious Gold Thali / Mangalsutra", "tag": "Mangalsutra"},
        ],
    },
    {
        "id": "heritage",
        "number": 5,
        "question": "How do you envision passing your GLOW GEMS piece down through generations?",
        "options": [
            {"value": "heirloom", "label": "As a grand bridal centrepiece treasure", "tag": "Bridal Jewellery"},
            {"value": "ritual", "label": "Worn for every festival & temple visit", "tag": "Temple Jewellery"},
            {"value": "layered", "label": "Styled effortlessly across modern & classic looks", "tag": "Necklace Sets"},
            {"value": "sacred", "label": "Cherished daily as a blessing of prosperity", "tag": "Mangalsutra"},
        ],
    },
]
