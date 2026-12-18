"""Scenario assumptions. Each price is INR/kg or INR/litre, quantities in g or mL."""

# Per category: base inputs (name, amount, price) and one signature ingredient per variant.
MENU = {
    "Pulao": (
        "Basmati:90:125 Ghee:8:640 Cumin:2:450 Onion:35:42 Bay_leaf:1:350",
        "Peas:65:120 Mushroom:80:220 Paneer:75:360 Corn:60:115 Chicken:100:260 "
        "Mutton:90:780 Soya:40:145 Cashew:30:820",
    ),
    "Curry": (
        "Tomato:80:40 Cream:20:250 Ginger:6:145 Garlic:5:160 Garam_masala:3:510",
        "Rajma:65:155 Chickpea:70:120 Kofta:95:235 Spinach:140:55 Baby_corn:100:165 "
        "Prawn:100:610 Tofu:95:285 Fish:115:410",
    ),
    "Paratha": (
        "Wheat:90:48 Butter:12:550 Chilli:3:85 Coriander:6:120 Ajwain:1:340",
        "Potato:80:32 Radish:85:45 Fenugreek:60:85 Cabbage:65:35 Cheese:45:480 "
        "Cauliflower:80:70 Lentil:45:145 Beetroot:60:62",
    ),
    "Wrap": (
        "Tortilla:75:155 Yogurt:20:90 Lettuce:22:140 Mint:6:110 Lime:7:90",
        "Falafel:95:230 Chicken_tikka:105:385 Halloumi:80:660 Bell_pepper:85:170 "
        "Seekh:90:420 Jackfruit:85:90 Sweet_potato:90:80 Broccoli:80:195",
    ),
    "Pasta": (
        "Penne:90:160 Olive_oil:9:850 Parmesan:10:1150 Oregano:1:960 Passata:80:165",
        "Basil:15:440 Zucchini:75:130 Tuna:75:590 Ricotta:55:520 Eggplant:90:60 "
        "Artichoke:60:510 Sausage:70:410 Sundried_tomato:28:850",
    ),
    "Salad": (
        "Cucumber:60:45 Carrot:40:58 Rocket:25:320 Vinaigrette:15:350 Sesame:3:240",
        "Avocado:80:380 Quinoa:45:275 Apple:80:165 Sprouts:85:90 Feta:55:660 "
        "Walnut:30:950 Kidney_bean:55:165 Couscous:55:230",
    ),
    "Shake": (
        "Milk:180:67 Ice_cream:55:230 Sugar:8:47 Vanilla:2:1200 Ice:35:12",
        "Mango:85:165 Banana:100:58 Strawberry:80:355 Cocoa:15:690 Dates:35:325 "
        "Almond:25:810 Chikoo:90:78 Blueberry:55:970",
    ),
    "Kulfi": (
        "Milk_powder:25:410 Condensed_milk:30:270 Cardamom:1:2100 Malai:30:280 Jaggery:12:85",
        "Pistachio:15:1250 Saffron_milk:40:370 Rose_syrup:15:220 "
        "Coconut:25:195 Lychee:45:215 Fig:22:750 Guava:50:98 Custard_apple:55:220",
    ),
}
LIQUIDS = {"Milk", "Olive_oil", "Rose_syrup", "Saffron_milk", "Vanilla", "Vinaigrette", "Cream"}


def catalogue():
    materials = {}
    dishes = {}
    for category, (family, (base, choices)) in enumerate(MENU.items(), 1):
        for choice in choices.split():
            parts = {}
            cost = 0
            for token in [*base.split(), choice]:
                name, qty, price = token.split(":")
                material = materials.setdefault(
                    name, (len(materials) + 1, 2 if name in LIQUIDS else 1, int(price) * 100)
                )
                parts[material[0]] = int(qty)
                cost += int(qty) * material[2]
            price = max(5500, ((cost + 160000) // 160000) * 500)
            title = choice.split(":")[0].replace("_", " ") + " " + family
            dishes[len(dishes) + 1] = (title, category, price, parts)
    return materials, dishes


MATERIALS, DISHES = catalogue()
