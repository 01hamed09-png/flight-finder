# 📖 Guide d'installation — pour les non-programmeurs

Ce guide te fait passer de zéro à un robot qui surveille tes vols 24h/24, **sans avoir besoin de comprendre la programmation**. Suis-le dans l'ordre, ça prend environ **30-40 minutes la première fois**.

---

## 🎯 Ce que tu vas avoir à la fin

- ✅ Un robot qui scanne les prix de tes vols **toutes les 6 heures**, gratuitement, sans que ton PC soit allumé
- ✅ Des alertes Telegram sur ton téléphone **uniquement quand un bon plan est détecté**
- ✅ Une interface sur ton PC pour gérer tes voyages à surveiller (Bali maintenant, NYC plus tard, etc.)
- ✅ Un historique complet des prix pour ne jamais te dire "j'aurais dû acheter avant"

---

# Partie 1 : Installer Python sur Windows

Python est le langage qui fait tourner notre logiciel. **C'est gratuit et léger.**

### Étape 1.1 : Télécharger Python

1. Va sur **https://www.python.org/downloads/**
2. Clique sur le gros bouton jaune **"Download Python 3.x"** (3.11 ou plus récent)
3. Le fichier `.exe` se télécharge

### Étape 1.2 : Installer Python (⚠️ étape critique)

1. Double-clique sur le fichier téléchargé
2. **TRÈS IMPORTANT** : en bas de la première fenêtre, **coche la case "Add Python to PATH"** ⚠️
3. Clique sur **"Install Now"**
4. Attends que ça finisse, clique sur "Close"

### Étape 1.3 : Vérifier que ça marche

1. Tape **`cmd`** dans la barre de recherche Windows et ouvre l'**Invite de commandes**
2. Tape : `python --version` puis Entrée
3. Tu dois voir quelque chose comme `Python 3.11.5`. Si oui, ✅ c'est bon !

> 💡 **En cas d'erreur "python n'est pas reconnu"** : tu as oublié de cocher "Add Python to PATH". Désinstalle Python depuis Panneau de configuration et recommence l'étape 1.2 en cochant bien la case.

---

# Partie 2 : Récupérer le logiciel

### Étape 2.1 : Décompresser le zip

1. Décompresse le fichier `flight-finder.zip` quelque part de simple à retrouver, par exemple `C:\flight-finder\`
2. Tu dois voir une structure comme ça :
   ```
   flight-finder/
   ├── app.py
   ├── robot.py
   ├── requirements.txt
   ├── flight_finder/
   ├── .github/
   └── ...
   ```

### Étape 2.2 : Installer les bibliothèques nécessaires

1. Ouvre l'**Invite de commandes** (`cmd`)
2. Tape : `cd C:\flight-finder` (ou le chemin où tu as mis le dossier) puis Entrée
3. Tape : `pip install -r requirements.txt` puis Entrée
4. Attends que ça finisse (1-2 minutes). Tu verras passer beaucoup de texte, c'est normal.

> 💡 **Que viens-tu de faire ?** Tu as installé les "outils" dont notre logiciel a besoin (Streamlit pour l'interface, requests pour parler à internet, etc.). C'est comme installer les pièces détachées d'un meuble IKEA.

---

# Partie 3 : Obtenir ton token Apify (gratuit, 2 min) ⚡

Apify est la plateforme qui va aller chercher les prix sur Google Flights pour toi. **Gratuit, juste un email, pas de carte bancaire.**

### Étape 3.1 : Créer un compte

1. Va sur **https://console.apify.com/sign-up**
2. Choisis "Sign up with Email" (ou Google si tu préfères)
3. Entre ton email + mot de passe
4. Confirme par email

### Étape 3.2 : Récupérer ton token

1. Une fois connecté, clique sur **ton avatar en haut à droite**
2. Choisis **"Settings"** (ou directement va sur https://console.apify.com/settings/integrations)
3. Dans le menu de gauche, clique **"Integrations"**
4. Tu vois une section **"Personal API tokens"** avec un token déjà créé
5. Clique sur l'icône **👁️ (œil)** pour voir le token, puis **copie-le**
6. Le token ressemble à : `apify_api_xxxxxxxxxxxxxxxxxxxxx`
7. **Garde-le quelque part** (bloc-notes), tu en auras besoin

### Étape 3.3 : Vérifier ton crédit gratuit

1. En haut à droite, tu vois **"$5.00"** (ou similaire) à côté de ton avatar
2. C'est ton crédit gratuit mensuel — il se renouvelle automatiquement chaque mois
3. **Pas besoin de carte bancaire** pour utiliser ces 5$

> 💡 **Combien ça permet ?** Avec 5$ par mois, tu peux faire environ **21 700 résultats de vols**. Pour surveiller ton voyage Bali (1 mission, 4 scans/jour), ça consomme environ **1$/mois** : tu es très large.

---

# Partie 4 : Créer ton bot Telegram (5 min)

Telegram va t'envoyer les alertes sur ton téléphone. **C'est gratuit, instantané, et ça marche sans ton PC.**

### Étape 4.1 : Installer Telegram

Si tu ne l'as pas déjà : télécharge **Telegram** sur ton téléphone (Play Store ou App Store) et crée un compte (juste ton numéro de téléphone).

### Étape 4.2 : Créer un bot avec @BotFather

1. Dans Telegram, cherche le compte **`@BotFather`** (avec une coche bleue, c'est le bot officiel de Telegram)
2. Clique "Start" / "Démarrer"
3. Envoie le message : `/newbot`
4. Il va te demander un nom (ex: "Mon Flight Finder")
5. Puis un **username** qui doit finir par `bot` (ex: "monflightfinder_bot")
6. **BotFather te donne un token** qui ressemble à : `123456789:ABCdefGhIJklmnoPQrsTUVwxyz`
7. **COPIE CE TOKEN** quelque part. C'est ton `TELEGRAM_BOT_TOKEN`.

### Étape 4.3 : Récupérer ton "Chat ID"

C'est l'identifiant qui dit au bot **à qui envoyer les messages** (à toi).

1. Dans Telegram, cherche **ton bot** (avec le nom que tu lui as donné) et clique dessus
2. Clique "Start" / envoie un message quelconque (ex: "salut")
3. Sur ton ordinateur, ouvre cette URL (en remplaçant `XXX` par ton token) :
   ```
   https://api.telegram.org/botXXX/getUpdates
   ```
   Exemple : `https://api.telegram.org/bot123456789:ABCdef.../getUpdates`
4. Tu verras un texte JSON. Cherche la partie qui ressemble à :
   ```json
   "chat":{"id":987654321,"first_name":"Ton prénom"...
   ```
5. **Le nombre après `"id":` est ton Chat ID.** Copie-le.

> 💡 **Tu n'as rien vu apparaître ?** Tu n'as pas envoyé de message à ton bot. Retourne sur Telegram, envoie n'importe quoi à ton bot, puis recharge l'URL.

---

# Partie 5 : Tester en local sur ton PC

Maintenant on va lancer le logiciel sur ton PC pour vérifier que tout marche, puis on configurera la mission Bali.

### Étape 5.1 : Configurer les clés

1. Dans le dossier `flight-finder`, trouve le fichier `.env.example`
2. Fais un clic droit dessus → "Copier", puis "Coller" dans le même dossier
3. Renomme la copie en **`.env`** (sans le `.example`)

   > ⚠️ Sur Windows, il faut peut-être afficher les extensions de fichiers : ouvre l'Explorateur, onglet "Affichage", coche "Extensions des noms de fichiers".

4. Ouvre `.env` avec le **Bloc-notes** (clic droit → Ouvrir avec → Bloc-notes)
5. Remplace les valeurs avec **tes vraies clés** :
   ```
   APIFY_API_TOKEN=apify_api_ton_vrai_token
   TELEGRAM_BOT_TOKEN=123456789:ABCdef...
   TELEGRAM_CHAT_ID=987654321
   ```
6. Sauvegarde et ferme

### Étape 5.2 : Lancer l'interface

1. Ouvre l'Invite de commandes
2. Va dans le dossier : `cd C:\flight-finder`
3. Tape : `streamlit run app.py` puis Entrée
4. Une **fenêtre de navigateur s'ouvre automatiquement** sur `http://localhost:8501`

🎉 **Tu vois l'interface du logiciel !**

### Étape 5.3 : Créer ta mission Bali

1. Va dans l'onglet **"➕ Nouvelle mission"**
2. Remplis :
   - **Nom** : `Bali novembre 2026`
   - **Origine** : `PAR` (testera CDG, ORY et Beauvais)
   - **Destination** : `DPS` (Bali — code IATA de Denpasar)
   - **Début de période** : `2026-11-01`
   - **Fin de période** : `2026-11-30`
   - **Durée idéale** : `14`
   - **Flexibilité** : `2` (testera 12, 14, 16 jours)
   - **Voyageurs** : `2`
   - **Prix max acceptable** : ce que tu es prêt à payer (ex: `1500` = alerte si total < 1500€ pour 2 pers.)
   - **Vols directs uniquement** : ❌ décoché (Bali n'a pas de directs depuis Paris)
   - **Aéroports alternatifs** : ✅ coché
3. Clique **"Créer la mission"** ✨

### Étape 5.4 : Tester un scan manuellement

1. Va dans l'onglet **"🔍 Test manuel"**
2. Sélectionne ta mission Bali
3. Clique **"Lancer le scan maintenant"**
4. Attends **2 à 5 minutes** (Apify lance plusieurs scans en parallèle sur Google Flights)
5. Tu vois les meilleures offres trouvées 🎉

> ⚠️ **Premier scan = un peu lent**, c'est normal. Apify "réveille" le scraper la première fois. Les scans suivants sont plus rapides.

### Étape 5.5 : Tester Telegram

1. Dans la sidebar à gauche, déplie **"Telegram (alertes)"**
2. Vérifie que ton token et chat ID sont remplis
3. Clique **"📤 Tester Telegram"**
4. Tu dois recevoir un message sur ton téléphone ✅

---

# Partie 6 : Faire tourner le robot 24/7 avec GitHub Actions

C'est l'étape qui fait que le robot tournera **même PC éteint, même quand tu dors**. Suis bien.

### Étape 6.1 : Créer un compte GitHub

1. Va sur **https://github.com**
2. Clique "Sign up", crée un compte gratuit avec ton email
3. Confirme par email

### Étape 6.2 : Installer Git sur ton PC

Git est l'outil qui va envoyer ton code sur GitHub.

1. Va sur **https://git-scm.com/download/win**
2. Télécharge et installe (laisse les options par défaut, clique Next partout)

### Étape 6.3 : Créer un repository (dépôt) sur GitHub

1. Connecte-toi sur GitHub
2. En haut à droite, clique **"+"** → **"New repository"**
3. Remplis :
   - **Repository name** : `flight-finder` (ou ce que tu veux)
   - **Privacy** : ⚠️ Choisis **Private** ! (sinon tout le monde voit tes données)
   - Ne coche **AUCUNE** case "Add a README", etc.
4. Clique **"Create repository"**
5. GitHub te montre une page avec des instructions. **Garde-la ouverte**, on y revient.

### Étape 6.4 : Pousser le code sur GitHub

1. Dans l'Invite de commandes :
   ```
   cd C:\flight-finder
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   ```

2. Maintenant, sur la page GitHub que tu avais gardée ouverte, copie la ligne qui commence par `git remote add origin https://github.com/...`. Elle ressemble à :
   ```
   git remote add origin https://github.com/ton-pseudo/flight-finder.git
   ```

3. Colle-la dans l'Invite de commandes et fais Entrée

4. Tape : `git push -u origin main`

5. La première fois, GitHub va te demander de te connecter. Suis les instructions à l'écran.

6. Recharge la page GitHub : **tu vois ton code !** 🎉

### Étape 6.5 : Configurer les secrets GitHub

⚠️ **NE JAMAIS pousser le fichier `.env` sur GitHub** — il contient ton token. Le fichier `.gitignore` empêche déjà ça automatiquement, mais on stocke les clés ailleurs : dans **GitHub Secrets**.

1. Sur la page de ton repo GitHub, clique **"Settings"** (en haut)
2. Dans le menu de gauche : **"Secrets and variables"** → **"Actions"**
3. Clique **"New repository secret"**, et ajoute UN PAR UN ces 3 secrets :
   - Nom : `APIFY_API_TOKEN` — Valeur : ton token Apify
   - Nom : `TELEGRAM_BOT_TOKEN` — Valeur : ton token Telegram
   - Nom : `TELEGRAM_CHAT_ID` — Valeur : ton chat ID Telegram

### Étape 6.6 : Activer les permissions du robot

Le robot doit pouvoir **sauvegarder l'historique de prix** dans ton repo après chaque scan.

1. Toujours dans **Settings** → **Actions** → **General** (menu de gauche)
2. Descends jusqu'à **"Workflow permissions"**
3. Coche **"Read and write permissions"**
4. Clique **"Save"**

### Étape 6.7 : Lancer le robot manuellement la première fois

1. Sur ton repo GitHub, onglet **"Actions"** (en haut)
2. **Si une popup demande "I understand my workflows, go ahead and enable them"**, clique dessus
3. Clique sur **"Flight Price Monitor"** dans la liste à gauche
4. À droite, clique **"Run workflow"** → **"Run workflow"** (bouton vert)
5. Attends 5-10 minutes. Tu verras un point vert quand c'est fini.
6. **Tu devrais recevoir une alerte Telegram** s'il y a déjà un bon plan !

### Étape 6.8 : Récupérer l'historique sur ton PC

Le robot a sauvegardé des données sur GitHub. Pour les voir dans ton interface locale :

```
cd C:\flight-finder
git pull
```

Puis recharge l'interface Streamlit, onglet **"📊 Historique des prix"**.

---

# 🎉 C'est terminé !

À partir de maintenant :
- Le robot tourne **toutes les 6h sur GitHub** (4 fois par jour)
- Tu reçois des **alertes Telegram** quand un bon plan est détecté
- Tu peux **gérer tes missions** depuis l'interface en lançant `streamlit run app.py`
- **Pour ajouter un nouveau voyage** plus tard : crée une mission dans l'interface, puis fais `git add data/missions.json && git commit -m "Nouvelle mission" && git push`

---

## ❓ FAQ

**Q : Combien ça coûte au total ?**
R : 0€. Apify offre 5$ de crédit/mois renouvelables (sans carte bancaire). GitHub Actions = 2000 min/mois gratuites. Telegram = gratuit.

**Q : Combien de fois par jour le robot tourne ?**
R : Toutes les 6h (4 fois par jour) par défaut. Modifiable dans `.github/workflows/monitor.yml` (la ligne `cron`).

**Q : Et si je veux qu'il tourne plus souvent (toutes les heures) ?**
R : Modifie la ligne `cron` du workflow. Ex: `'0 * * * *'` = toutes les heures. Ça consomme ~4€ de crédit Apify/mois donc reste dans le quota gratuit. Mais 4×/jour suffit largement pour les error fares.

**Q : Combien de missions je peux avoir ?**
R : Une mission consomme ~$0.05 par scan (60 combos × 20 résultats × $0.0002/4 scans). Tu peux donc avoir **15-20 missions actives en parallèle** dans le quota gratuit.

**Q : Je veux modifier les seuils d'alertes (ex: alerter dès -10% au lieu de -15%) ?**
R : Édite `flight_finder/analyzer.py`, les constantes en haut du fichier (`DROP_24H_THRESHOLD_PCT`, etc.). Puis push : `git add . && git commit -m "Ajustement seuils" && git push`.

**Q : Comment je désactive temporairement une mission (ex: voyage acheté) ?**
R : Dans l'interface, onglet "Mes missions", clique le toggle. Ou dans `data/missions.json`, mets `"enabled": false`. Puis push.

**Q : Comment je vois les logs du robot quand ça plante ?**
R : Sur GitHub, onglet **Actions** → clique sur l'exécution qui a échoué → tu vois les logs détaillés.

**Q : Le robot a tourné mais je ne vois pas les nouvelles données dans mon interface locale ?**
R : Tu dois faire `git pull` dans le dossier sur ton PC pour récupérer les données sauvegardées sur GitHub.

**Q : Le scan local prend très longtemps, c'est normal ?**
R : Oui, Apify lance un vrai navigateur Chromium pour chaque combinaison. 30-60s par combo × 60 combos = jusqu'à 5 minutes. Sur GitHub Actions, c'est plus rapide grâce au parallélisme.

---

## 🆘 En cas de pépin

- **L'interface ne se lance pas** : ferme l'Invite de commandes, ouvre-en une nouvelle, refais `cd` puis `streamlit run app.py`
- **Erreur "Token Apify invalide"** : retourne sur https://console.apify.com/settings/integrations et vérifie que tu as bien copié le token complet (avec le préfixe `apify_api_`)
- **"Crédit Apify épuisé"** : c'est rare avec 5$/mois mais possible si tu as beaucoup de missions. Va sur https://console.apify.com/billing pour voir ta consommation. Tu peux soit attendre le 1er du mois (renouvellement), soit recharger 5$ manuellement.
- **Pas d'alertes Telegram** : vérifie les Secrets GitHub. Onglet Actions → un workflow → cherche "Telegram non configuré" dans les logs.
- **Aucun résultat sur Bali** : vérifie que la date n'est pas trop éloignée (Google Flights ne montre que ~330 jours d'avance) et que tu utilises bien le code IATA `DPS` (Denpasar).

Bon voyage à Bali ! 🌴
