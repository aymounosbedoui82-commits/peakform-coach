"""Static content: answer options, intensity zones, exercise pools and meals.

Everything in this file is generic demo content for the fictional brand
PeakForm Coach. Swap it for a client's own methodology when adapting the bot.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    key: str
    label: str
    short: str = ""  # max 20 characters, used for ManyChat quick replies
    desc: str = ""

    @property
    def caption(self) -> str:
        return (self.short or self.label)[:20]


def opts(*items: tuple) -> list[Option]:
    return [Option(*item) for item in items]


# ---------------------------------------------------------------- answers
DISCIPLINES = opts(
    ("football", "⚽ Football", "Football"),
    ("futsal", "🥅 Futsal", "Futsal"),
    ("padel", "🎾 Padel", "Padel"),
    ("fitness", "💪 Fitness", "Fitness"),
)
DISCIPLINE_LABELS = {o.key: o.label for o in DISCIPLINES}

SEXES = opts(("homme", "👨 Homme", "Homme"), ("femme", "👩 Femme", "Femme"))

LATERALITES = opts(
    ("droitier", "➡️ Droitier", "Droitier"),
    ("gaucher", "⬅️ Gaucher", "Gaucher"),
    ("ambidextre", "🔄 Les deux", "Les deux"),
)

POSTES = {
    "football": opts(
        ("gardien", "🧤 Gardien", "Gardien"),
        ("defenseur", "🛡️ Défenseur", "Défenseur"),
        ("milieu", "⚙️ Milieu", "Milieu"),
        ("attaquant", "🎯 Attaquant", "Attaquant"),
    ),
    "futsal": opts(
        ("gardien", "🧤 Gardien", "Gardien"),
        ("defenseur", "🛡️ Fixo (défense)", "Fixo"),
        ("milieu", "⚙️ Ala (côté)", "Ala"),
        ("attaquant", "🎯 Pivot (attaque)", "Pivot"),
    ),
    "padel": opts(
        ("gauche", "⬅️ Côté gauche", "Gauche"),
        ("droite", "➡️ Côté droit", "Droite"),
        ("polyvalent", "🔄 Les deux côtés", "Les deux"),
    ),
}

STYLES = {
    "team": opts(
        ("explosif", "⚡ Explosif", "Explosif", "Vitesse, démarrages et détente."),
        ("endurant", "🫀 Endurant", "Endurant", "Gros volume de course, pressing."),
        ("technique", "🎨 Technique", "Technique", "Contrôle, précision, lecture du jeu."),
        ("puissant", "🦾 Puissant", "Puissant", "Duels, impact physique, jeu aérien."),
    ),
    "padel": opts(
        ("attaquant", "💥 Attaquant", "Attaquant", "Smash, volée, jeu au filet."),
        ("defenseur", "🧱 Défenseur", "Défenseur", "Fond de court, régularité, patience."),
        ("complet", "⚖️ Complet", "Complet", "Équilibre attaque / défense."),
    ),
    "fitness": opts(
        ("tonique", "✨ Silhouette tonique", "Tonique", "Affiner et raffermir."),
        ("muscle", "🏋️ Prise de muscle", "Muscle", "Gagner du volume musculaire."),
        ("force", "🦾 Force", "Force", "Soulever plus lourd."),
        ("bienetre", "🧘 Bien-être & mobilité", "Bien-être", "Bouger mieux, sans douleur."),
    ),
}

NIVEAUX = opts(
    ("debutant", "🟢 Débutant", "Débutant", "Moins d'un an de pratique régulière."),
    ("intermediaire", "🟡 Intermédiaire", "Intermédiaire", "1 à 3 ans de pratique."),
    ("avance", "🔴 Avancé", "Avancé", "Plus de 3 ans, entraînement structuré."),
)

OBJECTIFS_CYCLE = opts(
    ("performance", "🏆 Performance en match", "Performance", "Être au top le jour J."),
    ("progression", "📈 Progression athlétique", "Progression", "Développer son potentiel."),
    ("sante", "🛡️ Santé & prévention", "Santé", "Durer et éviter les blessures."),
)

RECUPERATION = opts(
    ("bonne", "😃 Bonne", "Bonne", "Plein d'énergie au réveil."),
    ("moyenne", "😐 Moyenne", "Moyenne", "Besoin d'un temps de mise en route."),
    ("mauvaise", "😴 Mauvaise", "Mauvaise", "Fatigue persistante, sommeil léger."),
)

RESSENTI = opts(
    ("frais", "🔋 Frais", "Frais", "Aucune douleur, prêt à charger."),
    ("lourd", "🪫 Un peu lourd", "Un peu lourd", "Jambes lourdes mais supportable."),
    ("epuise", "🛑 Épuisé", "Épuisé", "Courbatures fortes ou grosse fatigue."),
)

OUI_NON = opts(("oui", "✅ Oui", "Oui"), ("non", "❌ Non", "Non"))

ZONES_BLESSURE = opts(
    ("genou", "🦵 Genou", "Genou"),
    ("cheville", "🦶 Cheville", "Cheville"),
    ("cuisse", "🍗 Cuisse / ischios", "Cuisse"),
    ("dos", "🧍 Dos / lombaires", "Dos"),
    ("epaule", "💪 Épaule / coude", "Épaule"),
    ("autre", "❓ Autre", "Autre"),
)

JOURS = opts(
    ("lundi", "Lundi"), ("mardi", "Mardi"), ("mercredi", "Mercredi"), ("jeudi", "Jeudi"),
    ("vendredi", "Vendredi"), ("samedi", "Samedi"), ("dimanche", "Dimanche"),
)
JOUR_KEYS = [o.key for o in JOURS]
JOUR_LABELS = {o.key: o.label for o in JOURS}

LIEUX = opts(
    ("salle", "🏋️ Salle de musculation", "Salle", "EN SALLE"),
    ("cardio", "🏃 Cardio en salle", "Cardio salle", "CARDIO"),
    ("exterieur", "🌳 Extérieur / terrain", "Extérieur", "EN EXTÉRIEUR"),
    ("maison", "🏠 À la maison", "Maison", "À LA MAISON"),
)
LIEU_TAGS = {o.key: o.desc for o in LIEUX}

MACHINES = opts(
    ("tapis", "🏃 Tapis de course", "Tapis"),
    ("velo", "🚴 Vélo", "Vélo"),
    ("rameur", "🚣 Rameur", "Rameur"),
    ("elliptique", "🔄 Elliptique", "Elliptique"),
)
MACHINE_LABELS = {o.key: o.short for o in MACHINES}

ACTIVITES = opts(
    ("sedentaire", "🪑 Plutôt assis", "Assis", "Travail de bureau, peu de marche."),
    ("moderee", "🚶 Modérée", "Modérée", "Debout ou en mouvement une partie du jour."),
    ("active", "🏗️ Très active", "Très active", "Travail physique, beaucoup de marche."),
)

OBJECTIFS_NUTRITION = opts(
    ("perte", "🔥 Perdre du poids", "Perdre du poids"),
    ("maintien", "⚖️ Maintenir mon poids", "Maintenir"),
    ("prise", "💪 Prendre du muscle", "Prendre du muscle"),
)

REPAS = opts(("3", "3 repas", "3 repas"), ("4", "4 repas", "4 repas"), ("5", "5 repas", "5 repas"))

# ---------------------------------------------------------------- zones
ZONES = {
    "Rouge": {
        "emoji": "🔴", "color": (230, 57, 70), "focus": "Puissance & vitesse",
        "sets": 4, "reps": "3-5 reps", "rest": "2 min", "rpe": "8-9", "cardio": "90-95 % FCmax",
        "desc": "Charges lourdes ou efforts très courts, récupération complète.",
    },
    "Orange": {
        "emoji": "🟠", "color": (247, 127, 0), "focus": "Force & densité",
        "sets": 4, "reps": "8-10 reps", "rest": "90 sec", "rpe": "7-8", "cardio": "80-90 % FCmax",
        "desc": "Travail de force classique, sensation de muscle plein.",
    },
    "Jaune": {
        "emoji": "🟡", "color": (252, 191, 73), "focus": "Endurance de force",
        "sets": 3, "reps": "12-15 reps", "rest": "60 sec", "rpe": "6-7", "cardio": "75-85 % FCmax",
        "desc": "Répétition des efforts, rythme cardiaque élevé.",
    },
    "Vert": {
        "emoji": "🟢", "color": (42, 157, 143), "focus": "Fondations & technique",
        "sets": 3, "reps": "10 reps", "rest": "60 sec", "rpe": "5-6", "cardio": "65-75 % FCmax",
        "desc": "Qualité de mouvement, gainage, bases solides.",
    },
    "Bleu": {
        "emoji": "🔵", "color": (69, 123, 157), "focus": "Récupération & prévention",
        "sets": 2, "reps": "12 reps légers", "rest": "45 sec", "rpe": "3-4", "cardio": "55-65 % FCmax",
        "desc": "Séances douces pour récupérer et protéger les articulations.",
    },
}
ZONE_ORDER = ["Bleu", "Vert", "Jaune", "Orange", "Rouge"]

# ---------------------------------------------------------------- exercises
EXERCISES = {
    ("salle", "team"): [
        "Squat goblet", "Fentes bulgares", "Soulevé de terre roumain", "Hip thrust",
        "Leg curl nordique", "Box jump", "Tirage horizontal", "Développé haltères",
        "Pallof press", "Mollets debout",
    ],
    ("salle", "padel"): [
        "Lancer médecine-ball rotatif", "Fentes latérales", "Squat goblet",
        "Développé épaule haltère", "Tirage poulie basse", "Rotation externe élastique",
        "Gainage latéral", "Sauts latéraux", "Face pull", "Mollets debout",
    ],
    ("salle", "fitness"): [
        "Squat barre", "Développé couché", "Rowing barre", "Soulevé de terre",
        "Développé militaire", "Hip thrust", "Tirage vertical", "Fentes marchées",
        "Crunch poulie", "Extension triceps poulie",
    ],
    ("exterieur", "team"): [
        "Sprints 20 m", "Navettes 5-10-5", "Montées de genoux", "Fentes sautées",
        "Sprints en côte", "Changements de direction", "Gainage planche", "Bondissements",
    ],
    ("exterieur", "padel"): [
        "Pas chassés", "Sprints 10 m", "Fentes avant-arrière", "Sauts latéraux",
        "Course arrière", "Gainage planche", "Squat sauté", "Déplacements en étoile",
    ],
    ("exterieur", "fitness"): [
        "Footing fractionné", "Fentes marchées", "Pompes", "Squat sauté",
        "Burpees", "Gainage planche", "Montées de genoux", "Dips sur banc",
    ],
    ("maison", "all"): [
        "Pompes", "Squats poids du corps", "Fentes alternées", "Pont fessier",
        "Gainage planche", "Mountain climbers", "Burpees", "Dips sur chaise",
        "Superman", "Jumping jacks",
    ],
}

# Used for every recovery (blue) session, whatever the training place
RECOVERY_EXERCISES = [
    "Marche rapide ou vélo léger", "Mobilité des hanches", "Étirements dynamiques",
    "Bird-dog", "Pont fessier lent", "Respiration et retour au calme",
]
RECOVERY_DETAILS = {
    "Marche rapide ou vélo léger": "15 min | Allure très facile",
    "Mobilité des hanches": "2 séries × 10 mouvements lents",
    "Étirements dynamiques": "8 min | Tout le corps",
    "Bird-dog": "2 séries × 8 par côté | Contrôle",
    "Pont fessier lent": "2 séries × 12 reps légers | Repos 45 sec",
    "Respiration et retour au calme": "5 min | Respiration lente",
}

CARDIO_PROTOCOLS = {
    "Rouge": ("Sprints courts", "10 × 20 sec à fond / 40 sec récup"),
    "Orange": ("Fractionné", "8 × 1 min rapide / 1 min lent"),
    "Jaune": ("Intervalles longs", "4 × 4 min soutenu / 2 min récup"),
    "Vert": ("Endurance continue", "35 min à allure confortable"),
    "Bleu": ("Récupération active", "20-25 min très facile"),
}

PREVENTION = {
    "genou": "Chaise contre le mur — 3 × 30 sec",
    "cheville": "Équilibre sur un pied — 3 × 30 sec",
    "cuisse": "Pont ischios une jambe — 3 × 10",
    "dos": "Bird-dog — 3 × 10 par côté",
    "epaule": "Rotation externe élastique — 3 × 15",
    "autre": "Mobilité générale — 8 min",
}

WARMUP = {"Rouge": "12 MIN", "Orange": "10 MIN", "Jaune": "8 MIN", "Vert": "8 MIN", "Bleu": "5 MIN"}

# ---------------------------------------------------------------- meals
MEALS = {
    "petit_dejeuner": {
        "label": "Petit-déjeuner",
        "standard": [
            "Flocons d'avoine, banane et yaourt grec",
            "Pain complet, 2 œufs et un fruit",
            "Fromage blanc, muesli et fruits rouges",
            "Smoothie lait, avoine, banane et beurre de cacahuète",
        ],
        "vegetarien": [
            "Flocons d'avoine, banane et yaourt grec",
            "Pain complet, 2 œufs et un fruit",
            "Fromage blanc, muesli et fruits rouges",
            "Tartines houmous, avocat et un fruit",
        ],
    },
    "dejeuner": {
        "label": "Déjeuner",
        "standard": [
            "Poulet grillé, riz basmati et brocolis",
            "Saumon, quinoa et haricots verts",
            "Bœuf haché 5 %, pâtes complètes et salade",
            "Dinde, patate douce et légumes rôtis",
        ],
        "vegetarien": [
            "Lentilles corail, riz et épinards",
            "Omelette 3 œufs, quinoa et légumes",
            "Pois chiches, semoule et légumes grillés",
            "Tofu sauté, nouilles et brocolis",
        ],
    },
    "collation": {
        "label": "Collation",
        "standard": [
            "Pomme et une poignée d'amandes",
            "Yaourt grec et miel",
            "Banane et beurre de cacahuète",
            "Fromage blanc et noix",
        ],
        "vegetarien": [
            "Pomme et une poignée d'amandes",
            "Yaourt grec et miel",
            "Banane et beurre de cacahuète",
            "Fromage blanc et noix",
        ],
    },
    "diner": {
        "label": "Dîner",
        "standard": [
            "Cabillaud, purée de patate douce et salade",
            "Omelette, légumes sautés et pain complet",
            "Thon, lentilles et crudités",
            "Poulet, soupe de légumes et quinoa",
        ],
        "vegetarien": [
            "Omelette, légumes sautés et pain complet",
            "Dahl de lentilles et riz",
            "Salade quinoa, feta et pois chiches",
            "Soupe de légumes, œufs durs et pain complet",
        ],
    },
}

MEAL_ORDER = {
    3: ["petit_dejeuner", "dejeuner", "diner"],
    4: ["petit_dejeuner", "dejeuner", "collation", "diner"],
    5: ["petit_dejeuner", "collation", "dejeuner", "collation", "diner"],
}
