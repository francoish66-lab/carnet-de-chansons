# Carnet de chansons

Interface pour rechercher et afficher des tablatures de guitare : paroles avec les accords au-dessus
(notation anglaise), transposition par demi-ton et défilement automatique à vitesse réglable.

## Utiliser l'interface

- `index.html` : la page.
- `songs.json` : toutes les chansons (912 titres), chargées par la page.
- Doigtés : toucher un accord affiche son doigté à la guitare (en tenant compte de la transposition) ; le bouton « Doigtés » montre tous ceux de la chanson. Les accords rares sont ramenés à l'accord de base le plus proche (« simplifié »).
- Sur téléphone, l'en-tête est compact et les boutons défilent horizontalement ; il se replie encore quand on fait défiler la chanson.

La page charge `songs.json` avec `fetch`, elle ne marche donc pas en double-cliquant le fichier.
Il faut la servir par HTTP :

```sh
python3 -m http.server 8000
# puis ouvrir http://localhost:8000
```

Elle peut aussi être publiée avec GitHub Pages (Settings → Pages → branche `main`, dossier racine).

Raccourcis clavier : `+` et `-` pour transposer, espace pour lancer ou arrêter le défilement,
`↑` et `↓` pour la vitesse, `/` pour la recherche.

## Corrections

Le bouton **✎ Corriger** d'une chanson ouvre un éditeur (titre, artiste, capo, paroles et accords en texte,
avec aperçu). Une correction est d'abord enregistrée dans le navigateur (« Corrigée sur cet appareil »).
Le bouton **Mes corrections** permet de l'exporter ; une fois ajoutée à `corrections.json`, elle s'applique
pour tout le monde.

`corrections.json` : `{"corrections": {"<artiste>|<titre>|<fichier source>": {"t", "a", "capo", "text"}}}`.
La clé utilise l'artiste et le titre d'origine (normalisés : minuscules, sans accents) et le premier
fichier source de la version. Les corrections sont appliquées par la page par-dessus `songs.json`,
elles restent donc valables après une nouvelle extraction (tant que le titre et l'artiste d'origine ne changent pas).

## Régénérer `songs.json`

Les scripts du dossier `scripts/` transforment les fichiers de tablatures en `songs.json`.
Ils lisent un dossier de travail (variable `CARNET_WORK`, par défaut le dossier courant) qui contient :

- `conv/<id>.txt` : chaque fichier converti en texte UTF-8
  (`soffice --headless --convert-to "txt:Text (encoded):UTF8"` pour .doc/.docx,
  `pdftotext -layout` pour les PDF, export texte pour les Google Docs) ;
- `txt/compil.txt` et `txt/compil_ambiance_gdoc.txt` : les deux recueils ;
- `map.json` : `{ "<id>": { "path": ..., "title": ..., "mime": ... } }`.

```sh
cd dossier-de-travail
python3 /chemin/vers/scripts/build.py      # découpe en chansons → songs_raw.json
python3 /chemin/vers/scripts/finalize.py   # nettoie, dédoublonne → songs.json
cp songs.json /chemin/vers/carnet-de-chansons/
```

- `chords.py` : reconnaissance des accords (anglais et français) et conversion en notation anglaise.
- `split.py`, `build.py` : lecture des fichiers et découpage en chansons.
- `overrides.py` : corrections manuelles des titres et des artistes.
- `embed.py` : accords glissés dans les paroles (« par Am ti » → accord au-dessus de « parti »), notations rares (Em(7), Ab add9, C(BG)…).
- `propfix.py` : recalage des accords décalés par une police à largeur variable.
- `finalize.py` : nettoyage, détection du capo, regroupement des doublons.
