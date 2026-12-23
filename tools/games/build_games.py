"""Rubrique Jeux du site : /games/ (anglais) et /fr/jeux/ (français), une page par jeu, games/sitemap.xml.

python tools/games/build_games.py   (depuis la racine du dépôt ; aucune connexion réseau)
Les jeux eux-mêmes ne sont pas hébergés ici : chaque page renvoie vers les portails où le jeu est en ligne.
Ajouter un portail : compléter PLAY[jeu] (le premier lien est le bouton principal).
Images : assets/img/games/ (couverture 1280×720 et captures 960×540, en JPEG).
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "site"))
from chrome import MAIL, SITE, esc, footer, header, hreflang_links  # noqa: E402

LANGS = ("en", "fr")
BASE = {"en": "/games/", "fr": "/fr/jeux/"}
GAMES = ("sleigh-race", "monster-exit", "monster-steps", "counterpoise", "equipoise")
SHOTS = {"sleigh-race": 3, "monster-exit": 3, "monster-steps": 3, "counterpoise": 4, "equipoise": 3}
NAMES = {"sleigh-race": "Sleigh Race", "monster-exit": "Monster Exit", "monster-steps": "Monster Steps", "counterpoise": "Counterpoise", "equipoise": "Equipoise"}
PLAY = {
    "sleigh-race": [("Playgama", "https://playgama.ai/play/aeac22u25xmn4o")],
    "monster-exit": [("Playgama", "https://playgama.ai/play/yzkues5ww64kpr"), ("itch.io", "https://jovianlabs.itch.io/monster-exit")],
    "monster-steps": [("Playgama", "https://playgama.ai/play/vky5ziuu5m3eor"), ("itch.io", "https://jovianlabs.itch.io/monster-steps")],
    "counterpoise": [("Playgama", "https://playgama.ai/play/ve3y5vovpfap7n"), ("itch.io", "https://jovianlabs.itch.io/counterpoise")],
    "equipoise": [("Playgama", "https://playgama.ai/play/phiyufgxws5ylk"), ("itch.io", "https://jovianlabs.itch.io/equipoise"), ("Y8", "https://y8.com/games/equipoise_balance_puzzle")],
}

T = {
    "en": dict(
        title="Games · Jovian Labs", desc="Free browser games by Jovian Labs: Sleigh Race, Monster Exit, Monster Steps, Counterpoise and Equipoise. Mouse, touch or keyboard, no sign-in.",
        h1="Games", lede="Racing and puzzle games for the browser. Free to play with a mouse, a finger or a keyboard, nothing to install, no sign-in.",
        facts=["Free to play, no sign-in", "Mouse, touch or keyboard", "Plays in up to 14 languages"],
        play="Play on {p}", more="About the game", how_h="How to play", feat_h="Features", shots_h="Screenshots",
        where_h="Where to play", fair="Fair by design: the pieces and puzzles never change to push you toward an ad.",
        back="All games", contact="Questions or a bug? Write to {mail}.",
        games={
            "sleigh-race": dict(
                k="3D racing", tag="A festive 3D downhill sleigh race: grab gifts, boost and beat three rivals to the bottom.",
                desc="Pick your pilot and your reindeer, line up under the start arch and race three rival sleighs all the way down. "
                     "Grab gifts to charge your boost, ride a rival's draft, thread the flag gates to keep your speed and dodge the snowballs, "
                     "coal and ice the snow goblin leaves on the track. Three descents make up the Christmas Cup: Lantern Street at sunset, "
                     "Ember Pass in the mountains and Midnight Lake under the northern lights.",
                how=[("Steer", "Arrow keys or A / D on a computer; drag, or touch the left or right of the screen, on a phone."),
                     ("Boost", "Gifts fill the boost gauge. Press Space or tap Boost to overtake."),
                     ("Finish", "Pass between the flags, avoid the traps and finish on the podium to earn stars.")],
                feat=["Three descents in the Christmas Cup, from a lantern-lit street to a frozen lake under the aurora",
                      "Assisted, Sport and Expert classes: young players finish every run, experts chase gold",
                      "Time medals, your own ghost and a Daily descent",
                      "Five pilots and four reindeer, with a pilot and shiny runner finishes to unlock with stars"],
                alt="Sleigh Race: reindeer sleighs racing down a snowy track under the northern lights"),
            "monster-exit": dict(
                k="Puzzle", tag="Clear the haunted board: tap each monster to send it running out, in the right order.",
                desc="Mummies, werewolves, ghosts, vampires and gargoyles stand on a haunted chess board lit by candles. Tap a monster and it runs straight ahead "
                     "until it leaves the board, unless a tomb or another monster stands in its way. Find the right order, pick up bombs to "
                     "blast tombs open, wait for the bats to clear the path and follow the arrow tiles that turn every monster crossing them.",
                how=[("Look", "Each monster runs the way it faces. Its dotted path shows where it would go."),
                     ("Tap", "Tap a monster whose path is clear to send it out. One that bumps into something costs a heart."),
                     ("Blast", "Monsters pick up the bombs on their way: tap the bomb button, then a tomb, to open the path.")],
                feat=["120 levels in six haunted places, from the graveyard to the manor",
                      "New monsters, bombs, bats and arrow tiles, introduced one at a time",
                      "A Daily challenge from level 21, the same board for everyone",
                      "Lucky levels every 7 levels, with charms to collect"],
                alt="Monster Exit: a haunted chess board by candlelight, with a mummy, a vampire and a ghost, and a bronze werewolf running off it"),
            "monster-steps": dict(
                k="Halloween puzzle", tag="A turn-based Halloween escape: every step you take, the monsters take theirs.",
                desc="Lead a little witch to the glowing door, one tile at a time, while a mummy, a werewolf, a vampire and a stone gargoyle close in. "
                     "After each of your steps, every monster takes its own: red claw marks show the tiles where you would be caught, "
                     "and footprints show where each monster is about to go. Think ahead, wait at the right moment, "
                     "and lure two monsters into each other to knock them out.",
                how=[("Step", "Tap a tile next to you, swipe or use the arrow keys. Tap yourself to wait a turn."),
                     ("Watch", "Red claws mark the deadly tiles. The mummy and the vampire take one step, the werewolf two; the gargoyle charges along its line."),
                     ("Escape", "Reach the door. Never caught, no hint and within par: three stars.")],
                feat=["33 levels over four haunted nights: graveyard, dark woods, castle and a haunted tomb",
                      "Four monsters with their own rules, introduced one at a time",
                      "Undo any step, even after being gobbled",
                      "Every level checked by a solver; par is the shortest way out"],
                alt="Monster Steps: a little witch with a pumpkin lantern surrounded by a mummy, a werewolf, a vampire and a stone gargoyle under a full moon"),
            "counterpoise": dict(
                k="Block puzzle", tag="A block puzzle on a balancing board: fill rows and columns, but don't tip it over.",
                desc="Drag gem blocks onto an 8×8 grid and fill a row or a column to clear it. The board rests on a golden pivot: "
                     "the farther a block sits from the centre, the more it weighs, and a move that would tip the board too far is refused. "
                     "Hold a piece over the board and it leans before you let go.",
                how=[("Place", "Drag a piece from the tray onto the board. Three pieces per hand, no rotation."),
                     ("Clear", "Fill a whole row or column to clear it. Lucky charms trapped in crystal blocks fly free."),
                     ("Balance", "Blocks far from the centre weigh more. Clear the heavy side to bring the board back to level.")],
                feat=["40 Journey levels around the moons of Jupiter, with a short playable tutorial",
                      "Classic endless mode and a Daily challenge with the same pieces for everyone",
                      "The board leans under the piece you hold, and weight marks show how heavy each column is",
                      "Fair draw: the pieces never depend on your board"],
                alt="Counterpoise: a tilted puzzle board full of gem blocks resting on a golden pivot"),
            "equipoise": dict(
                k="Logic puzzle", tag="A relaxing logic puzzle: hang the weights until every mobile balances.",
                desc="Drag numbered gem weights onto golden hooks until every bar hangs level. A bar balances when weight × distance "
                     "is the same on both sides: the numbers above each bar do the maths for you and turn green when they match.",
                how=[("Hang", "Drag a weight from the tray onto an empty hook, or tap a weight then a hook."),
                     ("Read", "Each bar shows weight × distance on both sides; green means it balances."),
                     ("Solve", "Level every bar. Solve within par and without a hint for three stars.")],
                feat=["40 levels in 4 chapters, from a single bar to deep nested mobiles with spare weights",
                      "A new Daily puzzle every day, the same for everyone",
                      "Undo, restart and hints whenever you are stuck",
                      "Calm ambient music and effects, each can be switched off"],
                alt="Equipoise: a golden hanging mobile with numbered gem weights in front of Jupiter"),
        }),
    "fr": dict(
        title="Jeux · Jovian Labs", desc="Jeux gratuits dans le navigateur, par Jovian Labs : Sleigh Race, Monster Exit, Monster Steps, Counterpoise et Equipoise. À la souris, au doigt ou au clavier, sans inscription.",
        h1="Jeux", lede="Des jeux de course et de réflexion dans le navigateur. Gratuits, à la souris, au doigt ou au clavier, rien à installer, sans inscription.",
        facts=["Gratuit, sans inscription", "Souris, doigt ou clavier", "Jouable dans jusqu'à 14 langues"],
        play="Jouer sur {p}", more="Le jeu en détail", how_h="Comment jouer", feat_h="Ce qu'il propose", shots_h="Captures",
        where_h="Où jouer", fair="Loyal par principe : les pièces et les énigmes ne changent jamais pour vous pousser vers une pub.",
        back="Tous les jeux", contact="Une question ou un bug ? Écrivez à {mail}.",
        games={
            "sleigh-race": dict(
                k="Course 3D", tag="Une course de traîneaux en 3D pour Noël : attrapez les cadeaux, prenez le turbo et battez trois rivaux jusqu'en bas.",
                desc="Choisissez votre pilote et votre renne, alignez-vous sous l'arche de départ et dévalez la pente face à trois traîneaux rivaux. "
                     "Les cadeaux chargent le turbo, l'aspiration derrière un rival fait gagner de la vitesse, les portes à fanions la gardent, "
                     "et il faut éviter les boules de neige, le charbon et la glace que le gobelin des neiges laisse sur la piste. Trois descentes "
                     "forment la Coupe de Noël : la Rue des Lanternes au coucher du soleil, le Col Vermeil en montagne et le Lac de Minuit sous l'aurore boréale.",
                how=[("Diriger", "Flèches ou A / D sur ordinateur ; sur téléphone, glissez ou touchez la gauche ou la droite de l'écran."),
                     ("Turbo", "Les cadeaux remplissent la jauge. Espace ou le bouton Turbo pour doubler."),
                     ("Arriver", "Passez entre les fanions, évitez les pièges et montez sur le podium pour gagner des étoiles.")],
                feat=["Trois descentes dans la Coupe de Noël, d'une rue illuminée à un lac gelé sous l'aurore",
                      "Classes Assisté, Sport et Expert : les plus jeunes finissent chaque descente, les experts visent l'or",
                      "Médailles de temps, votre propre fantôme et une descente du jour",
                      "Cinq pilotes et quatre rennes, avec un pilote et des finitions brillantes à débloquer avec les étoiles"],
                alt="Sleigh Race : des traîneaux tirés par des rennes dévalent une piste enneigée sous l'aurore boréale"),
            "monster-exit": dict(
                k="Puzzle", tag="Videz le plateau hanté : touchez chaque monstre pour le faire sortir, dans le bon ordre.",
                desc="Momies, loups-garous, fantômes, vampires et gargouilles se dressent sur un échiquier hanté, à la lueur des bougies. Touchez un monstre : il file tout droit "
                     "jusqu'à sortir du plateau, sauf si une tombe ou un autre monstre lui barre la route. Trouvez le bon ordre, ramassez des bombes "
                     "pour faire sauter les tombes, attendez que les chauves-souris libèrent le passage et suivez les dalles fléchées qui font tourner les monstres.",
                how=[("Observer", "Chaque monstre file dans la direction où il regarde. Son trajet en pointillés montre où il irait."),
                     ("Toucher", "Touchez un monstre dont la route est libre pour le faire sortir. S'il se cogne, vous perdez un cœur."),
                     ("Faire sauter", "Les monstres ramassent les bombes sur leur passage : bouton bombe, puis une tombe, pour ouvrir la route.")],
                feat=["120 niveaux dans six lieux hantés, du cimetière au manoir",
                      "Nouveaux monstres, bombes, chauves-souris et dalles fléchées, présentés un par un",
                      "Un défi du jour dès le niveau 21, le même plateau pour tout le monde",
                      "Un niveau porte-bonheur tous les 7 niveaux, avec des porte-bonheur à collectionner"],
                alt="Monster Exit : un échiquier hanté à la lueur des bougies, avec une momie, un vampire et un fantôme, et un loup-garou de bronze qui s'enfuit"),
            "monster-steps": dict(
                k="Puzzle d'Halloween", tag="Une évasion au tour par tour pour Halloween : à chaque pas que vous faites, les monstres font le leur.",
                desc="Guidez une petite sorcière jusqu'à la porte lumineuse, case par case, pendant qu'une momie, un loup-garou, un vampire "
                     "et une gargouille de pierre se rapprochent. Après chacun de vos pas, chaque monstre fait le sien : des griffes rouges montrent les cases "
                     "où l'on vous attraperait, et des empreintes montrent où chaque monstre va aller. Anticipez, attendez au bon moment, "
                     "et faites se percuter deux monstres pour les assommer.",
                how=[("Avancer", "Touchez une case voisine, glissez ou utilisez les flèches. Touchez-vous pour attendre un tour."),
                     ("Observer", "Les griffes rouges marquent les cases mortelles. La momie et le vampire font un pas, le loup-garou deux ; la gargouille fonce dans sa ligne."),
                     ("S'évader", "Atteignez la porte. Jamais attrapé, sans indice et dans le par : trois étoiles.")],
                feat=["33 niveaux sur quatre nuits hantées : cimetière, bois sombre, château et tombeau hanté",
                      "Quatre monstres aux règles différentes, présentés un par un",
                      "Annuler n'importe quel pas, même après s'être fait croquer",
                      "Chaque niveau vérifié par un solveur ; le par est le plus court chemin"],
                alt="Monster Steps : une petite sorcière avec une lanterne citrouille, entourée d'une momie, d'un loup-garou, d'un vampire et d'une gargouille de pierre sous la pleine lune"),
            "counterpoise": dict(
                k="Puzzle de blocs", tag="Un puzzle de blocs sur un plateau en équilibre : remplissez lignes et colonnes sans le faire basculer.",
                desc="Glissez des blocs « gemmes » sur une grille de 8 × 8 et remplissez une ligne ou une colonne pour l'effacer. "
                     "Le plateau repose sur un pivot doré : plus un bloc est loin du centre, plus il pèse, et une pose qui ferait trop "
                     "pencher le plateau est refusée. Tenez une pièce au-dessus du plateau : il penche avant même que vous la lâchiez.",
                how=[("Poser", "Glissez une pièce du plateau de réserve vers la grille. Trois pièces par main, sans rotation."),
                     ("Effacer", "Une ligne ou une colonne pleine s'efface. Les porte-bonheur pris dans le cristal s'envolent."),
                     ("Équilibrer", "Loin du centre, les blocs pèsent plus. Effacez le côté lourd pour remettre le plateau à niveau.")],
                feat=["40 niveaux de Voyage autour des lunes de Jupiter, avec un court tutoriel joué",
                      "Mode Classique sans fin et Défi du jour, avec les mêmes pièces pour tout le monde",
                      "Le plateau penche sous la pièce tenue, et des repères montrent le poids de chaque colonne",
                      "Tirage loyal : les pièces ne dépendent jamais de votre plateau"],
                alt="Counterpoise : un plateau de puzzle penché, rempli de blocs « gemmes », posé sur un pivot doré"),
            "equipoise": dict(
                k="Énigme de logique", tag="Une énigme de logique apaisante : accrochez les poids jusqu'à ce que chaque mobile soit à l'équilibre.",
                desc="Glissez des poids numérotés sur les crochets dorés jusqu'à ce que chaque barre soit horizontale. Une barre est à "
                     "l'équilibre quand poids × distance est le même des deux côtés : les nombres au-dessus de chaque barre font le calcul "
                     "pour vous et passent au vert quand c'est égal.",
                how=[("Accrocher", "Glissez un poids sur un crochet libre, ou touchez un poids puis un crochet."),
                     ("Lire", "Chaque barre affiche poids × distance de chaque côté ; le vert veut dire équilibre."),
                     ("Résoudre", "Mettez toutes les barres à niveau. Sans indice et dans le par : trois étoiles.")],
                feat=["40 niveaux en 4 chapitres, d'une seule barre à des mobiles profonds avec des poids en trop",
                      "Un nouveau défi chaque jour, le même pour tout le monde",
                      "Annuler, recommencer et indices quand vous bloquez",
                      "Musique d'ambiance et effets apaisants, chacun désactivable"],
                alt="Equipoise : un mobile doré suspendu avec des poids numérotés devant Jupiter"),
        }),
}


GAME_LANGS = ["en", "fr", "de", "es", "pt", "it", "nl", "pl", "tr", "ru", "id"]
LANGS_OF = {"sleigh-race": ["en", "fr"], "monster-exit": GAME_LANGS + ["ja", "ko", "zh"]}
GENRE = {"sleigh-race": ["Racing", "Driving"]}
RELEASED = {"sleigh-race": "2026-11-29", "monster-exit": "2026-11-16", "monster-steps": "2026-10-25", "counterpoise": "2026-10-24", "equipoise": "2026-10-24"}
PRESS_PATH = {"en": "/games/press/", "fr": "/fr/jeux/presse/"}
PRIVACY_PATH = {"en": "/games/privacy/", "fr": "/fr/jeux/confidentialite/"}
PRIVACY_PUBLISHED = False   # brouillon tant que le propriétaire n'a pas validé le texte (noindex, aucun lien)

PRESS = {
    "en": dict(
        title="Press kit · Jovian Labs games", desc="Press kit for Jovian Labs games: studio facts, logos, covers, screenshots and descriptions of Sleigh Race, Monster Exit, Monster Steps, Counterpoise and Equipoise.",
        h1="Press kit", lede="Everything you need to write about our games: studio facts, logos, covers and screenshots. You are free to use these texts and images in articles, videos and game listings.",
        studio_h="About the studio",
        studio="Jovian Labs is an independent studio that makes honest racing and puzzle games for the browser. Puzzle levels are checked by a solver before release, the games run on any phone or computer without installing anything, and the difficulty never changes to push players toward an ad.",
        facts_h="Facts", facts=[("Studio", "Jovian Labs"), ("Games", "Sleigh Race, Monster Exit, Monster Steps, Counterpoise, Equipoise"), ("Platforms", "Web browser, desktop and mobile"),
                                ("Languages", "Up to 14 depending on the game: English, French, German, Spanish, Portuguese, Italian, Dutch, Polish, Turkish, Russian, Indonesian, Japanese, Korean, Chinese"),
                                ("Price", "Free to play"), ("Contact", "{mail}")],
        logos_h="Logos", logo_alt="Jovian Labs logo", logos=[("PNG 512 px", "jovian-labs-logo-512.png"), ("PNG 1024 px", "jovian-labs-logo-1024.png"), ("PNG 512 px, transparent", "jovian-labs-logo-transparent-512.png")],
        games_h="Games", released="Released", genre="Genre", cover="Cover (1280 × 720)", page="Game page",
        contact="For interviews, review questions or anything else, write to {mail}. We answer in English or French.",
        privacy="Privacy policy"),
    "fr": dict(
        title="Kit presse · jeux Jovian Labs", desc="Kit presse des jeux Jovian Labs : informations sur le studio, logos, couvertures, captures et descriptions de Sleigh Race, Monster Exit, Monster Steps, Counterpoise et Equipoise.",
        h1="Kit presse", lede="Tout ce qu'il faut pour parler de nos jeux : informations sur le studio, logos, couvertures et captures. Vous pouvez utiliser librement ces textes et ces images dans vos articles, vidéos et fiches de jeux.",
        studio_h="Le studio",
        studio="Jovian Labs est un studio indépendant qui crée des jeux de course et de réflexion honnêtes pour le navigateur. Les niveaux des puzzles sont vérifiés par un solveur avant la sortie, les jeux tournent sur n'importe quel téléphone ou ordinateur sans rien installer, et la difficulté ne change jamais pour pousser vers une pub.",
        facts_h="En bref", facts=[("Studio", "Jovian Labs"), ("Jeux", "Sleigh Race, Monster Exit, Monster Steps, Counterpoise, Equipoise"), ("Plateformes", "Navigateur web, ordinateur et mobile"),
                                  ("Langues", "jusqu'à 14 selon le jeu : anglais, français, allemand, espagnol, portugais, italien, néerlandais, polonais, turc, russe, indonésien, japonais, coréen, chinois"),
                                  ("Prix", "Gratuit"), ("Contact", "{mail}")],
        logos_h="Logos", logo_alt="Logo Jovian Labs", logos=[("PNG 512 px", "jovian-labs-logo-512.png"), ("PNG 1024 px", "jovian-labs-logo-1024.png"), ("PNG 512 px, fond transparent", "jovian-labs-logo-transparent-512.png")],
        games_h="Les jeux", released="Sortie", genre="Genre", cover="Couverture (1280 × 720)", page="Page du jeu",
        contact="Pour une interview, une question de test ou autre chose, écrivez à {mail}. Nous répondons en français ou en anglais.",
        privacy="Politique de confidentialité"),
}

PRIVACY = {
    "en": dict(
        title="Privacy policy · Jovian Labs games", h1="Privacy policy for our games", updated="Last updated: 26 October 2026",
        draft="DRAFT, not yet in force: to be checked by the owner before publication.",
        rows=[
            ("Who we are", "Jovian Labs publishes the browser games Sleigh Race, Monster Exit, Monster Steps, Counterpoise and Equipoise. For any question about this policy, write to {mail}."),
            ("No account, no personal details", "Our games never ask for your name, email address or any account. You can play everything without signing in."),
            ("Your progress", "The levels you have finished, your stars, best scores and settings (sound, music) are saved on your device, in your browser's storage, or in the save system of the platform where you play. They are not sent to us."),
            ("Gameplay statistics", "On Playgama, the games send anonymous gameplay events through Playgama's analytics service: for example a level started or finished, the length of a session or the game's frame rate. They contain no name or contact details. We only see totals, which help us make levels fairer and fix problems."),
            ("Ads and gaming platforms", "The games are free. On gaming platforms (Playgama, GamePix, GameMonetize, Y8, GameDistribution, CrazyGames), ads are shown by the platform and its advertising partners, who may use cookies or similar technologies and process data such as your IP address or device identifiers. This happens under each platform's own privacy policy and consent settings; we do not receive this data. The versions on itch.io and on our website show no ads."),
            ("Our website", "Our website uses no advertising or analytics trackers. It remembers the language you choose in your browser. Like any website, the services that deliver it (GitHub Pages for hosting, Cloudflare for the domain name) may record technical data such as your IP address in their server logs."),
            ("Children", "Our games are suitable for all ages and do not knowingly collect personal data from anyone, including children. Ad settings for younger players are managed by each platform."),
            ("Your rights", "Because we do not hold personal data about players, we usually cannot identify you. For data held by a gaming platform, please contact that platform. For anything else, write to {mail} and we will answer."),
            ("Changes", "If this policy changes, the new version will be published on this page with its date."),
        ]),
    "fr": dict(
        title="Politique de confidentialité · jeux Jovian Labs", h1="Politique de confidentialité de nos jeux", updated="Dernière mise à jour : 26 octobre 2026",
        draft="BROUILLON, pas encore en vigueur : à valider par le propriétaire avant publication.",
        rows=[
            ("Qui sommes-nous", "Jovian Labs publie les jeux pour navigateur Sleigh Race, Monster Exit, Monster Steps, Counterpoise et Equipoise. Pour toute question sur cette politique, écrivez à {mail}."),
            ("Pas de compte, pas de données personnelles", "Nos jeux ne demandent jamais votre nom, votre adresse e-mail ni de compte. Tout se joue sans connexion."),
            ("Votre progression", "Les niveaux réussis, vos étoiles, vos records et vos réglages (son, musique) sont enregistrés sur votre appareil, dans le stockage de votre navigateur, ou dans le système de sauvegarde de la plateforme où vous jouez. Ils ne nous sont pas envoyés."),
            ("Statistiques de jeu", "Sur Playgama, les jeux envoient des événements de jeu anonymes par le service de statistiques de Playgama : par exemple un niveau commencé ou réussi, la durée d'une partie ou la fluidité du jeu. Ils ne contiennent ni nom ni coordonnées. Nous ne voyons que des totaux, qui nous aident à rendre les niveaux plus justes et à corriger les problèmes."),
            ("Publicités et plateformes de jeux", "Les jeux sont gratuits. Sur les plateformes de jeux (Playgama, GamePix, GameMonetize, Y8, GameDistribution, CrazyGames), les publicités sont affichées par la plateforme et ses partenaires publicitaires, qui peuvent utiliser des cookies ou des technologies similaires et traiter des données comme votre adresse IP ou des identifiants d'appareil. Cela se fait selon la politique de confidentialité et les réglages de consentement de chaque plateforme ; nous ne recevons pas ces données. Les versions sur itch.io et sur notre site n'affichent aucune publicité."),
            ("Notre site", "Notre site n'utilise aucun traceur publicitaire ni de mesure d'audience. Il retient dans votre navigateur la langue que vous choisissez. Comme tout site, les services qui le diffusent (GitHub Pages pour l'hébergement, Cloudflare pour le nom de domaine) peuvent enregistrer des données techniques comme votre adresse IP dans leurs journaux."),
            ("Enfants", "Nos jeux conviennent à tous les âges et ne collectent sciemment aucune donnée personnelle, y compris auprès des enfants. Les réglages publicitaires pour les jeunes joueurs sont gérés par chaque plateforme."),
            ("Vos droits", "Comme nous ne détenons pas de données personnelles sur les joueurs, nous ne pouvons généralement pas vous identifier. Pour les données détenues par une plateforme de jeux, adressez-vous à cette plateforme. Pour tout le reste, écrivez à {mail} et nous vous répondrons."),
            ("Modifications", "Si cette politique change, la nouvelle version sera publiée sur cette page avec sa date."),
        ]),
}


def press(lang):
    t, tg = PRESS[lang], T[lang]
    mail = f'<a href="mailto:{MAIL}">{MAIL}</a>'
    facts = "".join(f"<li><b>{esc(a)}</b>\u00a0: {esc(b).replace('{mail}', mail)}</li>" if lang == "fr" else
                    f"<li><b>{esc(a)}:</b> {esc(b).replace('{mail}', mail)}</li>" for a, b in t["facts"])
    logos = "".join(f'<li><a href="/assets/press/{f}" download>{esc(lbl)}</a></li>' for lbl, f in t["logos"])
    games = ""
    colon = "\u00a0: " if lang == "fr" else ": "
    for game in GAMES:
        g = tg["games"][game]
        shots = "".join(f'<a href="/assets/img/games/{game}-{i}.jpg" download><img src="/assets/img/games/{game}-{i}.jpg" width="960" height="540" '
                        f'alt="{NAMES[game]} {i}" loading="lazy"></a>' for i in range(1, SHOTS[game] + 1))
        games += (f'<section><h3>{NAMES[game]}</h3><p class="small">{esc(t["genre"])}{colon}{esc(g["k"])} · {esc(t["released"])}{colon}{RELEASED[game]}</p>'
                  f'<p>{esc(g["tag"])}</p><p>{esc(g["desc"])}</p><ul>{"".join(f"<li>{esc(x)}</li>" for x in g["feat"])}</ul>'
                  f'<p><a class="btn ghost" href="/assets/img/games/{game}-cover.jpg" download>{esc(t["cover"])}</a>'
                  f'<a class="btn ghost" href="{page_path(lang, game)}">{esc(t["page"])}</a></p><div class="shots">{shots}</div></section>')
    body = (f'<p class="small"><a href="{page_path(lang)}">← {esc(tg["back"])}</a></p>'
            f'<section class="hero"><h1>{esc(t["h1"])}</h1><p class="lede">{esc(t["lede"])}</p></section>'
            f'<h2>{esc(t["studio_h"])}</h2><p>{esc(t["studio"])}</p>'
            f'<h2>{esc(t["facts_h"])}</h2><ul>{facts}</ul>'
            f'<h2>{esc(t["logos_h"])}</h2><p><img src="/assets/press/jovian-labs-logo-512.png" width="128" height="128" alt="{esc(t["logo_alt"])}"></p><ul>{logos}</ul>'
            f'<h2>{esc(t["games_h"])}</h2>{games}'
            f'<p class="small">{esc(t["contact"]).replace("{mail}", mail)}</p>')
    write(PRESS_PATH[lang], shell(lang, PRESS_PATH[lang], t["title"], t["desc"], body, PRESS_PATH, "/assets/img/games/monster-steps-cover.jpg"))


def privacy(lang):
    t = PRIVACY[lang]
    mail = f'<a href="mailto:{MAIL}">{MAIL}</a>'
    rows = "".join(f"<h2>{esc(a)}</h2><p>{esc(b).replace('{mail}', mail)}</p>" for a, b in t["rows"])
    draft = "" if PRIVACY_PUBLISHED else f'<p style="background:#fff3c4;color:#5a4300;padding:10px 14px;border-radius:10px"><b>{esc(t["draft"])}</b></p>'
    body = f'{draft}<section class="hero"><h1>{esc(t["h1"])}</h1><p class="small">{esc(t["updated"])}</p></section>{rows}'
    html = shell(lang, PRIVACY_PATH[lang], t["title"], t["h1"], body, PRIVACY_PATH, "/assets/img/games/monster-steps-cover.jpg")
    if not PRIVACY_PUBLISHED:
        html = html.replace('<link rel="canonical"', '<meta name="robots" content="noindex"><link rel="canonical"', 1)
    write(PRIVACY_PATH[lang], html)


def page_path(lang, game=None):
    return BASE[lang] + (f"{game}/" if game else "")


def shell(lang, path, title, desc, body, alternates, image, jsonld=None):
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{SITE}{path}">'
            f'{hreflang_links(alternates)}<link rel="icon" href="/assets/favicon.png"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}">'
            f'<meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="{SITE}{image}">'
            f'<meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="/assets/style.css">'
            f'<style>.shots{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin:12px 0}}'
            f'.shots img{{width:100%;height:auto;border-radius:10px;border:1px solid var(--line);display:block}}'
            f'.gamehero{{border-radius:16px;overflow:hidden;border:1px solid var(--line);margin:16px 0}}.gamehero img{{display:block;width:100%;height:auto}}</style>'
            f'{ld}</head><body>{header(lang, "games", alternates)}<main>{body}</main>{footer(lang)}</body></html>')


def write(path, text):
    out = ROOT / path.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


def buttons(lang, game, more=False):
    t = T[lang]
    b = "".join(f'<a class="btn{" pro" if i == 0 else " ghost"}" href="{u}" rel="noopener">{esc(t["play"].format(p=p))}</a>'
                for i, (p, u) in enumerate(PLAY[game]))
    if more:
        b += f'<a class="btn ghost" href="{page_path(lang, game)}">{esc(t["more"])}</a>'
    return f"<p>{b}</p>"


def videogame_ld(lang, game):
    g = T["en"]["games"][game]
    return {"@context": "https://schema.org", "@type": "VideoGame", "name": NAMES[game], "url": f"{SITE}{page_path(lang, game)}",
            "description": T[lang]["games"][game]["tag"], "image": f"{SITE}/assets/img/games/{game}-cover.jpg",
            "genre": GENRE.get(game, ["Puzzle", g["k"]]), "gamePlatform": "Web browser", "operatingSystem": "Any", "applicationCategory": "Game",
            "playMode": "SinglePlayer", "inLanguage": LANGS_OF.get(game, GAME_LANGS), "isAccessibleForFree": True,
            "author": {"@type": "Organization", "name": "Jovian Labs", "url": f"{SITE}/"},
            "publisher": {"@type": "Organization", "name": "Jovian Labs", "url": f"{SITE}/"},
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR", "url": PLAY[game][0][1]}}


def index(lang):
    t = T[lang]
    sections = ""
    for i, game in enumerate(GAMES):
        g = t["games"][game]
        sections += (f'<section class="prod{" flip" if i % 2 else ""}"><div><div class="k">{esc(g["k"])}</div>'
                     f'<h2>{NAMES[game]}</h2><p>{esc(g["tag"])}</p><ul>{"".join(f"<li>{esc(x)}</li>" for x in g["feat"][:3])}</ul>'
                     f'{buttons(lang, game, more=True)}</div><div class="media"><a href="{page_path(lang, game)}">'
                     f'<img src="/assets/img/games/{game}-cover.jpg" width="1280" height="720" alt="{esc(g["alt"])}" loading="lazy"></a></div></section>')
    mail = f'<a href="mailto:{MAIL}">{MAIL}</a>'
    body = (f'<section class="hero"><h1>{esc(t["h1"])}</h1><p class="lede">{esc(t["lede"])}</p>'
            f'<ul class="facts">{"".join(f"<li>{esc(x)}</li>" for x in t["facts"])}</ul></section>{sections}'
            f'<p class="small">{esc(t["fair"])} {esc(t["contact"]).replace("{mail}", mail)}</p>'
            f'<p class="small"><a href="{PRESS_PATH[lang]}">{esc(PRESS[lang]["h1"])}</a>'
            + (f' · <a href="{PRIVACY_PATH[lang]}">{esc(PRESS[lang]["privacy"])}</a>' if PRIVACY_PUBLISHED else "") + '</p>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": t["h1"],
          "itemListElement": [{"@type": "ListItem", "position": k + 1, "url": f"{SITE}{page_path(lang, g)}"} for k, g in enumerate(GAMES)]}
    write(page_path(lang), shell(lang, page_path(lang), t["title"], t["desc"], body, {l: page_path(l) for l in LANGS},
                                 "/assets/img/games/sleigh-race-cover.jpg", ld))


def game_page(lang, game):
    t, g = T[lang], T[lang]["games"][game]
    name = NAMES[game]
    how = "".join(f"<div><b>{esc(a)}</b><p>{esc(b)}</p></div>" for a, b in g["how"])
    shots = "".join(f'<img src="/assets/img/games/{game}-{i}.jpg" width="960" height="540" alt="{name} – {esc(t["shots_h"])} {i}" loading="lazy">'
                    for i in range(1, SHOTS[game] + 1))
    where = "".join(f'<li><a href="{u}" rel="noopener">{esc(p)}</a></li>' for p, u in PLAY[game])
    mail = f'<a href="mailto:{MAIL}">{MAIL}</a>'
    body = (f'<p class="small"><a href="{page_path(lang)}">← {esc(t["back"])}</a></p>'
            f'<section class="hero"><div class="k">{esc(g["k"])}</div><h1>{name}</h1><p class="lede">{esc(g["tag"])}</p>'
            f'{buttons(lang, game)}</section>'
            f'<div class="gamehero"><img src="/assets/img/games/{game}-cover.jpg" width="1280" height="720" alt="{esc(g["alt"])}"></div>'
            f'<p class="lede">{esc(g["desc"])}</p>'
            f'<h2>{esc(t["how_h"])}</h2><div class="how">{how}</div>'
            f'<h2>{esc(t["feat_h"])}</h2><ul>{"".join(f"<li>{esc(x)}</li>" for x in g["feat"])}</ul>'
            f'<h2>{esc(t["shots_h"])}</h2><div class="shots">{shots}</div>'
            f'<h2>{esc(t["where_h"])}</h2><ul>{where}</ul>'
            f'<p class="small">{esc(t["fair"])} {esc(t["contact"]).replace("{mail}", mail)}</p>')
    title = f"{name} · {g['k']} · Jovian Labs"
    write(page_path(lang, game), shell(lang, page_path(lang, game), title, g["tag"], body,
                                       {l: page_path(l, game) for l in LANGS}, f"/assets/img/games/{game}-cover.jpg",
                                       videogame_ld(lang, game)))


def sitemap(today):
    urls = [page_path(l, g) for l in LANGS for g in (None,) + GAMES] + list(PRESS_PATH.values()) + (list(PRIVACY_PATH.values()) if PRIVACY_PUBLISHED else [])
    sm = "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    (ROOT / "games" / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    idx = ROOT / "sitemap.xml"
    s = idx.read_text()
    if "games/sitemap.xml" not in s:
        s = s.replace("</sitemapindex>", f"<sitemap><loc>{SITE}/games/sitemap.xml</loc><lastmod>{today}</lastmod></sitemap></sitemapindex>")
        idx.write_text(s)


def main():
    for _ in range(2):   # 2 passes : les liens de langue ne visent que des pages qui existent
        for lang in LANGS:
            index(lang)
            for game in GAMES:
                game_page(lang, game)
            press(lang)
            privacy(lang)
    sitemap(dt.date.today().isoformat())
    print("games pages:", ", ".join(page_path(l, g) for l in LANGS for g in (None,) + GAMES))


if __name__ == "__main__":
    main()
