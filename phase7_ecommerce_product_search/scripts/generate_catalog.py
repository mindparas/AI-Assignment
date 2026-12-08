"""Generate a realistic 520-product e-commerce catalog, delta feed, and relevance set."""

from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# 26 distinct product families x 20 variants = 520 products
FAMILIES = [
    {
        "prefix": "ANC Wireless Headphones",
        "category": "Electronics",
        "brands": ["SoundWave", "AudioCraft", "SonicPure", "QuietPeak"],
        "base_price": 179.0,
        "desc": "Over-ear Bluetooth headphones with adaptive active noise cancellation, plush memory foam earcups, and long battery life built for flights and travel.",
        "tags": ["wireless", "anc", "headphones", "bluetooth", "travel", "flights"],
        "models": ["AeroQuiet Pro", "FlightSilence X1", "CloudANC 500", "QuietTour Max", "AirCalm Studio"],
    },
    {
        "prefix": "True Wireless ANC Earbuds",
        "category": "Electronics",
        "brands": ["SoundWave", "PulseAudio", "BeatCore", "AudioCraft"],
        "base_price": 99.0,
        "desc": "Compact in-ear Bluetooth earbuds with hybrid active noise cancelling, transparency mode, and sweat-resistant charging case.",
        "tags": ["earbuds", "anc", "wireless", "bluetooth", "commute"],
        "models": ["PulsePods", "AirBuds Lite", "CommuteANC", "FitPods S2", "MicroQuiet"],
    },
    {
        "prefix": "GaN USB-C Fast Charger",
        "category": "Electronics",
        "brands": ["VoltCore", "ChargeHub", "PowerGrid", "AmpFlow"],
        "base_price": 34.0,
        "desc": "Compact Gallium Nitride USB-C Power Delivery wall charger for fast charging laptops, tablets, and smartphones.",
        "tags": ["charger", "usb-c", "gan", "fast-charging", "adapter", "laptop"],
        "models": ["65W Dual-Port", "100W 4-Port", "45W Slim", "140W GaN Pro", "67W Travel"],
    },
    {
        "prefix": "USB-C Portable Power Bank",
        "category": "Electronics",
        "brands": ["VoltCore", "JuicePack", "PowerGrid", "NomadCell"],
        "base_price": 49.0,
        "desc": "High-capacity portable battery pack with USB-C PD fast output for charging phones and laptops on the go.",
        "tags": ["power-bank", "portable", "battery", "usb-c", "travel"],
        "models": ["20000mAh PD", "10000mAh Slim", "27000mAh Airline", "15000mAh Mag", "30000mAh Pro"],
    },
    {
        "prefix": "Smart WiFi LED Bulb",
        "category": "Electronics",
        "brands": ["Lumina", "BrightHome", "GlowSync", "AuraTech"],
        "base_price": 24.0,
        "desc": "Dimmable RGBWW smart LED light bulb compatible with Alexa and Google Home voice control and scheduling without a hub.",
        "tags": ["smart-home", "wifi", "led", "bulb", "alexa", "dimmable"],
        "models": ["A19 4-Pack", "BR30 Flood 2-Pack", "E26 Warm White", "ColorSync Duo", "Candle E12"],
    },
    {
        "prefix": "4K IPS USB-C Monitor",
        "category": "Electronics",
        "brands": ["ViewCrisp", "PixelPro", "ClearFrame", "OptiView"],
        "base_price": 329.0,
        "desc": "Ultra-sharp 4K UHD IPS computer monitor with 99% sRGB color accuracy, 90W USB-C single-cable display, and height-adjustable stand.",
        "tags": ["monitor", "4k", "ips", "usb-c", "display"],
        "models": ["27-inch Creator", "32-inch Studio", "27-inch Office", "28-inch Ergo", "32-inch Pro"],
    },
    {
        "prefix": "NVMe External SSD",
        "category": "Electronics",
        "brands": ["FlashVault", "DataBolt", "SwiftDrive", "CoreDisk"],
        "base_price": 89.0,
        "desc": "Rugged portable NVMe solid state drive with USB 3.2 Gen 2 1050MB/s read speeds for 4K video editing and backups.",
        "tags": ["ssd", "storage", "nvme", "external", "usb-c"],
        "models": ["1TB Rugged", "2TB Pro", "500GB Pocket", "4TB Studio", "1TB Armor"],
    },
    {
        "prefix": "Ergonomic Mesh Office Chair",
        "category": "Office",
        "brands": ["PosturePro", "ErgoFlex", "SpineCare", "WorkEase"],
        "base_price": 299.0,
        "desc": "Breathable mesh ergonomic desk chair with dynamic lower back lumbar support, adjustable armrests, and recline lock for posture comfort.",
        "tags": ["ergonomic", "chair", "lumbar", "office", "posture", "back-pain"],
        "models": ["TaskPro Mesh", "LumbarMax", "Executive High-Back", "PostureLite", "SpineAlign"],
    },
    {
        "prefix": "Dual-Motor Standing Desk",
        "category": "Office",
        "brands": ["PosturePro", "ApexRise", "StandWell", "DeskCraft"],
        "base_price": 399.0,
        "desc": "Electric height-adjustable sit-stand desk with quiet dual motors, 4 memory presets, and anti-collision sensor.",
        "tags": ["standing-desk", "ergonomic", "electric", "office", "sit-stand"],
        "models": ["48x24 Frame", "60x30 Bamboo", "55x28 Walnut", "48x30 Pro", "63x30 Executive"],
    },
    {
        "prefix": "Aluminum Laptop Riser Stand",
        "category": "Office",
        "brands": ["DeskMate", "ErgoFlex", "FoldTech", "WorkEase"],
        "base_price": 29.0,
        "desc": "Foldable anodized aluminum laptop stand elevating screens to eye level to reduce neck strain and improve cooling airflow.",
        "tags": ["laptop", "stand", "ergonomic", "riser", "aluminum"],
        "models": ["Foldable Pro", "Swivel 360", "Fixed Arch", "Ventilated Slim", "Dual-Slot"],
    },
    {
        "prefix": "Wireless Mechanical Keyboard",
        "category": "Office",
        "brands": ["KeyChronos", "TypeMaster", "SwitchCraft", "TactileLab"],
        "base_price": 119.0,
        "desc": "Hot-swappable wireless mechanical keyboard with tactile switches, aluminum frame, and multi-device Bluetooth pairing.",
        "tags": ["keyboard", "mechanical", "wireless", "bluetooth", "tactile"],
        "models": ["75% Compact", "TKL 87-Key", "Split Ergonomic", "Full-Size 104", "Low-Profile 65%"],
    },
    {
        "prefix": "Ergonomic Vertical Mouse",
        "category": "Office",
        "brands": ["PosturePro", "GripEase", "DeskMate", "WorkEase"],
        "base_price": 45.0,
        "desc": "Contoured wireless vertical mouse designed for neutral handshake wrist posture to prevent carpal tunnel strain.",
        "tags": ["mouse", "ergonomic", "vertical", "wireless", "wrist"],
        "models": ["Handshake Pro", "Silent Click", "Left-Handed", "Trackball Hybrid", "Compact Travel"],
    },
    {
        "prefix": "Conical Burr Coffee Grinder",
        "category": "Home & Kitchen",
        "brands": ["BrewCraft", "RoastMaster", "BeanWorks", "BaristaPro"],
        "base_price": 109.0,
        "desc": "Stainless steel conical burr coffee bean grinder with 40 precision grind settings from fine espresso to coarse French press.",
        "tags": ["coffee", "grinder", "espresso", "burr", "barista"],
        "models": ["Precision 40", "Dosing Cup Pro", "Silent Mill", "Compact Hopper", "Digital Timer"],
    },
    {
        "prefix": "Gooseneck Pour-Over Kettle",
        "category": "Home & Kitchen",
        "brands": ["BrewCraft", "TeaFlow", "KettleWorks", "BaristaPro"],
        "base_price": 69.0,
        "desc": "Variable temperature stainless steel electric gooseneck kettle with precision spout for pour-over coffee and loose-leaf tea.",
        "tags": ["kettle", "pour-over", "coffee", "tea", "gooseneck"],
        "models": ["0.9L Variable", "1.0L Matte Black", "0.8L Brushed", "1.2L Hold-Temp", "0.6L Travel"],
    },
    {
        "prefix": "Digital Air Fryer",
        "category": "Home & Kitchen",
        "brands": ["ChefEase", "CrispAir", "KitchenPro", "AeroCook"],
        "base_price": 89.0,
        "desc": "Nonstick digital air fryer with one-touch cooking presets, rapid 360-degree hot air circulation, and dishwasher-safe basket.",
        "tags": ["air-fryer", "cooking", "kitchen", "nonstick"],
        "models": ["6-Quart Family", "4-Quart Compact", "8-Quart Dual-Zone", "5-Quart Glass", "10-Quart Oven"],
    },
    {
        "prefix": "Seasoned Cast Iron Skillet",
        "category": "Home & Kitchen",
        "brands": ["ChefEase", "HeritageIron", "ForgePan", "KitchenPro"],
        "base_price": 34.0,
        "desc": "Pre-seasoned heavy-duty cast iron frying pan suitable for induction stovetops, oven baking, and campfire searing.",
        "tags": ["cast-iron", "skillet", "pan", "cooking", "kitchen"],
        "models": ["12-Inch Classic", "10-Inch Everyday", "8-Inch Solo", "12-Inch Deep", "10.5-Inch Grill"],
    },
    {
        "prefix": "Cooling Memory Foam Pillow",
        "category": "Home & Kitchen",
        "brands": ["SleepWell", "CloudRest", "DreamFoam", "OrthoSleep"],
        "base_price": 49.0,
        "desc": "Contour cervical memory foam bed pillow with breathable bamboo cover for side and back sleepers with neck stiffness.",
        "tags": ["pillow", "memory-foam", "sleep", "neck-support", "cooling"],
        "models": ["Queen Contour", "King Loft", "Standard Firm", "Gel-Infused", "Cervical Wave"],
    },
    {
        "prefix": "Stainless Chef Knife",
        "category": "Home & Kitchen",
        "brands": ["ForgePan", "BladeCraft", "ChefEase", "KansoSteel"],
        "base_price": 64.0,
        "desc": "Full-tang high-carbon German stainless steel chef knife with ergonomic pakkawood handle for effortless slicing and dicing.",
        "tags": ["knife", "chef", "kitchen", "cooking", "stainless"],
        "models": ["8-Inch Chef", "7-Inch Santoku", "6-Inch Utility", "10-Inch Carving", "3.5-Inch Paring"],
    },
    {
        "prefix": "Waterproof Trail Running Shoes",
        "category": "Sports & Outdoors",
        "brands": ["StridePeak", "TrailBlaze", "TerraRun", "GripFoot"],
        "base_price": 129.0,
        "desc": "Cushioned trail running sneakers with lugged rubber grip outsole and breathable waterproof membrane for wet rocky terrain.",
        "tags": ["running", "shoes", "trail", "waterproof", "sneakers"],
        "models": ["RidgeGrip V3", "MudGuard GTX", "AlpineRunner", "CreekShield", "SummitStride"],
    },
    {
        "prefix": "Marathon Road Running Sneakers",
        "category": "Sports & Outdoors",
        "brands": ["StridePeak", "VelocityRun", "AeroPace", "SwiftSole"],
        "base_price": 139.0,
        "desc": "Lightweight nitrogen-infused foam road running shoes engineered for tempo runs and marathon distance cushioning.",
        "tags": ["running", "marathon", "sneakers", "cushion", "jogging"],
        "models": ["TempoNitro", "CarbonPace", "CloudGlide", "DistancePro", "TrackLite"],
    },
    {
        "prefix": "Insulated Stainless Water Bottle",
        "category": "Sports & Outdoors",
        "brands": ["HydroTrek", "GlacierKeep", "PeakFlask", "TrailSip"],
        "base_price": 28.0,
        "desc": "Double-wall vacuum insulated stainless steel flask keeping drinks ice-cold for 24 hours or piping hot for 12 hours on hikes.",
        "tags": ["water-bottle", "insulated", "stainless", "hiking", "flask", "hydration"],
        "models": ["32oz Wide-Mouth", "24oz Straw Lid", "40oz Expedition", "18oz Everyday", "64oz Growler"],
    },
    {
        "prefix": "Non-Slip TPE Yoga Mat",
        "category": "Sports & Outdoors",
        "brands": ["FlexFlow", "ZenGrip", "CoreBalance", "MatCraft"],
        "base_price": 38.0,
        "desc": "High-density eco-friendly TPE exercise and yoga mat with alignment markers, sweat grip, and carrying strap.",
        "tags": ["yoga", "mat", "fitness", "workout", "exercise"],
        "models": ["6mm Alignment", "8mm Extra-Thick", "4mm Travel", "5mm Cork-Top", "7mm Studio"],
    },
    {
        "prefix": "3-Layer Waterproof Rain Jacket",
        "category": "Sports & Outdoors",
        "brands": ["PeakWear", "AlpineShield", "StormTrek", "RidgeLine"],
        "base_price": 159.0,
        "desc": "Packable seam-sealed breathable hardshell rain jacket with adjustable storm hood for alpine hiking and heavy downpours.",
        "tags": ["jacket", "rain", "waterproof", "hiking", "hardshell", "outerwear"],
        "models": ["StormShell 20K", "SummitHood", "TrailLite Rain", "AlpineAnorak", "VentPro Parka"],
    },
    {
        "prefix": "Ventilated Hiking Daypack",
        "category": "Sports & Outdoors",
        "brands": ["HydroTrek", "SummitTrail", "PackNorth", "RidgeLine"],
        "base_price": 84.0,
        "desc": "Lightweight ventilated hiking backpack with hydration bladder sleeve, integrated rain cover, and trekking pole loops.",
        "tags": ["backpack", "hiking", "daypack", "outdoor", "trail"],
        "models": ["28L Trail", "20L Summit", "35L Overnight", "18L Ultralight", "40L Trek"],
    },
    {
        "prefix": "Adjustable Cast Iron Dumbbells",
        "category": "Sports & Outdoors",
        "brands": ["IronCore", "FlexFlow", "LiftPro", "GymCraft"],
        "base_price": 149.0,
        "desc": "Space-saving dial-adjustable dumbbell weight set with knurled steel grip for home strength training workouts.",
        "tags": ["dumbbell", "weights", "fitness", "gym", "workout", "strength"],
        "models": ["5-52.5lb Pair", "5-25lb Compact", "10-90lb Pro", "5-40lb Hex", "15-50lb QuickLock"],
    },
    {
        "prefix": "HEPA True Air Purifier",
        "category": "Home & Kitchen",
        "brands": ["PureBreeze", "AeroClean", "FreshAir", "Lumina"],
        "base_price": 139.0,
        "desc": "H13 True HEPA bedroom air purifier with activated carbon filter capturing 99.97% of dust, pollen, pet dander, and smoke.",
        "tags": ["air-purifier", "hepa", "allergies", "bedroom", "filter"],
        "models": ["300 SqFt Quiet", "500 SqFt Smart", "800 SqFt Living", "200 SqFt Desk", "450 SqFt Pet"],
    },
    {
        "prefix": "Adjustable Cotton Cap",
        "category": "Apparel",
        "brands": ["PeakWear", "UrbanThread", "StridePeak", "SunShade"],
        "base_price": 22.0,
        "desc": "Breathable cotton twill baseball cap and lightweight running cap with curved brim and adjustable strap.",
        "tags": ["cap", "hat", "baseball-cap", "running-cap", "apparel"],
        "models": ["Classic Baseball", "Mesh Trucker", "DryFit Running", "Washed Dad Hat", "Snapback Flat"],
    },
    {
        "prefix": "Oxford Button-Down Shirt",
        "category": "Apparel",
        "brands": ["UrbanThread", "LoomCraft", "TailorFit", "NorthWeave"],
        "base_price": 48.0,
        "desc": "Crisp breathable cotton Oxford button-down casual and formal shirt with tailored fit and wrinkle-resistant finish.",
        "tags": ["shirt", "button-down", "oxford", "formal", "casual", "apparel"],
        "models": ["Slim Oxford", "Linen Breeze", "Stretch Poplin", "Flannel Plaid", "Chambray Work"],
    },
    {
        "prefix": "Combed Cotton T-Shirt",
        "category": "Apparel",
        "brands": ["UrbanThread", "PureTee", "BasicCraft", "NorthWeave"],
        "base_price": 19.0,
        "desc": "Soft 100% combed ring-spun cotton crewneck t-shirt with pre-shrunk jersey knit for everyday casual wear.",
        "tags": ["t-shirt", "tshirt", "tee", "cotton", "crewneck", "apparel"],
        "models": ["Crewneck Classic", "V-Neck Slim", "Heavyweight Tee", "Moisture-Wick", "Long-Sleeve Tee"],
    },
    {
        "prefix": "Men's Stretch Denim Jeans",
        "category": "Apparel",
        "brands": ["DenimForge", "UrbanThread", "RuggedWear", "TailorFit"],
        "base_price": 59.0,
        "desc": "Durable men's stretch cotton denim jeans with 5-pocket styling, reinforced stitching, and all-day comfort.",
        "tags": ["jeans", "denim", "men", "pants", "trousers", "apparel"],
        "models": ["Slim-Fit Indigo", "Straight-Leg Dark", "Athletic Taper", "Relaxed Vintage", "Black Selvedge"],
    },
]


def build_catalog() -> list[dict]:
    products: list[dict] = []
    sku_num = 1001
    for fam in FAMILIES:
        for idx in range(20):
            brand = fam["brands"][idx % len(fam["brands"])]
            model = fam["models"][idx % len(fam["models"])]
            edition = f"V{(idx // 5) + 1}"
            price = round(fam["base_price"] + (idx % 5) * 12.50 + (idx // 5) * 5.0, 2)
            products.append(
                {
                    "product_id": f"SKU-{sku_num}",
                    "title": f"{brand} {model} {fam['prefix']} ({edition})",
                    "description": f"{brand} {model} {edition}: {fam['desc']}",
                    "category": fam["category"],
                    "brand": brand,
                    "price": price,
                    "in_stock": (idx % 10) != 9,
                    "tags": fam["tags"],
                    "attributes": {"model": model, "edition": edition, "variant": idx + 1},
                }
            )
            sku_num += 1
    return products


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    v1 = build_catalog()
    assert len(v1) == 600, f"Expected 600, got {len(v1)}"

    (DATA_DIR / "catalog_v1.json").write_text(json.dumps(v1, indent=2), encoding="utf-8")

    # Build delta v2: remove 10, update 10, add 10 new (520 total)
    v2 = [dict(p) for p in v1[10:]]  # removes first 10
    for i in range(10):
        v2[i]["price"] = round(v2[i]["price"] + 10.0, 2)
        v2[i]["title"] = v2[i]["title"] + " - Updated"
    for j in range(10):
        v2.append(
            {
                "product_id": f"SKU-{2000 + j}",
                "title": f"VoltCore New Arrival {j+1} GaN USB-C Charger",
                "description": "Newly launched compact GaN USB-C fast charger for laptops and phones.",
                "category": "Electronics",
                "brand": "VoltCore",
                "price": 44.99 + j,
                "in_stock": True,
                "tags": ["charger", "usb-c", "gan", "fast-charging"],
                "attributes": {"variant": j + 1, "new_arrival": True},
            }
        )
    (DATA_DIR / "catalog_v2_delta.json").write_text(json.dumps(v2, indent=2), encoding="utf-8")

    # Build 12-query relevance set grounded in the 520-product catalog
    def ids_for(family_idx: int, limit: int = 10) -> list[str]:
        start = family_idx * 20
        return [v1[start + i]["product_id"] for i in range(limit)]

    relevance_cases = [
        {"query_id": "Q01", "query": "noise blocking headphones for flights", "intent_type": "semantic", "relevant_ids": ids_for(0, 20)},
        {"query_id": "Q02", "query": "VoltCore GaN USB-C Fast Charger", "intent_type": "keyword", "relevant_ids": [p["product_id"] for p in v1[40:60] if p["brand"] == "VoltCore"]},
        {"query_id": "Q03", "query": "ergonomic mesh office chair lumbar back pain", "intent_type": "semantic", "relevant_ids": ids_for(7, 20)},
        {"query_id": "Q04", "query": "seasoned cast iron skillet pan", "intent_type": "keyword", "relevant_ids": ids_for(15, 20)},
        {"query_id": "Q05", "query": "conical burr coffee espresso grinder", "intent_type": "mixed", "relevant_ids": ids_for(12, 20)},
        {"query_id": "Q06", "query": "marathon road running sneakers cushion", "intent_type": "semantic", "relevant_ids": ids_for(19, 20)},
        {"query_id": "Q07", "query": "insulated stainless water bottle hiking flask", "intent_type": "semantic", "relevant_ids": ids_for(20, 20)},
        {"query_id": "Q08", "query": "Alexa dimmable smart WiFi LED bulb", "intent_type": "keyword", "relevant_ids": ids_for(4, 20)},
        {"query_id": "Q09", "query": "cooling memory foam pillow neck support", "intent_type": "mixed", "relevant_ids": ids_for(16, 20)},
        {"query_id": "Q10", "query": "waterproof hardshell rain jacket hiking", "intent_type": "mixed", "relevant_ids": ids_for(22, 20)},
        {"query_id": "Q11", "query": "HEPA bedroom air purifier allergies", "intent_type": "mixed", "relevant_ids": ids_for(25, 20)},
        {"query_id": "Q12", "query": "nonstick digital air fryer kitchen", "intent_type": "keyword", "relevant_ids": ids_for(14, 20)},
    ]
    with (DATA_DIR / "relevance_set.jsonl").open("w", encoding="utf-8") as f:
        for case in relevance_cases:
            f.write(json.dumps(case) + "\n")

    print(f"Generated {len(v1)} v1 products, {len(v2)} v2 products, and {len(relevance_cases)} relevance cases.")


if __name__ == "__main__":
    main()
